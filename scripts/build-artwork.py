"""Builds the static artwork (script-lettered header, three pipeline cards) and README.md.

Everything is typography: text and equations are converted to outline paths, so the SVGs
do not depend on the visitor's fonts. There are no illustrations.

Needs Python `fonttools`, the macOS fonts Georgia, Georgia Italic, Arial and Snell Roundhand
(set FONT_DIR to a folder holding them on another machine), and, only when an equation is
new or edited, a TeX installation with `latex`, `dvisvgm` and the newpx fonts. Typeset
equations are cached in scripts/math/, so a plain rebuild does not need TeX.
"""
from pathlib import Path
import base64
import hashlib
import html
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
MATH_DIR = Path(__file__).resolve().parent / 'math'
FONT_DIR = Path(os.environ.get('FONT_DIR', '/System/Library/Fonts/Supplemental'))
FONTS = {
    'serif': TTFont(FONT_DIR / 'Georgia.ttf'),
    'italic': TTFont(FONT_DIR / 'Georgia Italic.ttf'),
    'sans': TTFont(FONT_DIR / 'Arial.ttf'),
    'script': TTFont(FONT_DIR / 'SnellRoundhand.ttc', fontNumber=1),  # Snell Roundhand Bold
}
PALETTES = {
    'light': dict(bg='#f8f5ec', panel='#f1efe4', ink='#273d35', muted='#6e7568', line='#dedbcf', green='#386653', gold='#a67a46', grain='#386653', grain_opacity=.4),
    'dark': dict(bg='#18241f', panel='#1e2c25', ink='#e9e6d8', muted='#a5b0a1', line='#36473d', green='#91b49b', gold='#c6a273', grain='#e9e6d8', grain_opacity=.5),
}
USER = 'FelixJiashengFu'


# ---------------------------------------------------------------- text as outlines

def measure(s, size, font='serif', spacing=0):
    f = FONTS[font]
    glyphs, cmap, scale = f.getGlyphSet(), f.getBestCmap(), size / f['head'].unitsPerEm
    names = [cmap.get(ord(ch), '.notdef') for ch in str(s)]
    return sum(glyphs[g].width * scale for g in names) + spacing * max(0, len(names) - 1)


_GLYPHS = {}  # (font, glyph name) -> id; emitted once per document as <defs>, then referenced


def text(s, x, y, size=20, fill='#273d35', font='serif', spacing=0, anchor='start', opacity=None, halo=None):
    f = FONTS[font]
    glyphs, cmap, scale = f.getGlyphSet(), f.getBestCmap(), size / f['head'].unitsPerEm
    names = [cmap.get(ord(ch), '.notdef') for ch in str(s)]
    width = measure(s, size, font, spacing)
    x -= width if anchor == 'end' else width / 2 if anchor == 'middle' else 0
    uses, pos = '', 0
    for name in names:
        if name != 'space':
            gid = _GLYPHS.setdefault((font, name), f'{font[:2]}{len(_GLYPHS)}')
            uses += f'<use href="#{gid}" x="{pos:.0f}"/>' if pos else f'<use href="#{gid}"/>'
        pos += glyphs[name].width + spacing / scale
    op = f' opacity="{opacity}"' if opacity is not None else ''
    tf = f'transform="translate({x:.2f} {y:.2f}) scale({scale:.5f} {-scale:.5f})"'
    out = f'<g fill="{fill}"{op} {tf}>{uses}</g>'
    if halo:  # (colour, width in px): the line is first painted wider in the ground colour, to lift it off a texture
        out = (f'<g fill="{halo[0]}" stroke="{halo[0]}" stroke-width="{halo[1] / scale:.0f}" stroke-linejoin="round" {tf}>{uses}</g>' + out)
    return out


def glyph_defs():
    out = ''
    for (font, name), gid in _GLYPHS.items():
        glyphs = FONTS[font].getGlyphSet()
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        d = re.sub(r'-?\d+\.\d+', lambda m: f'{float(m.group()):.1f}'.rstrip('0').rstrip('.'), pen.getCommands())
        out += f'<path id="{gid}" d="{d}"/>'
    _GLYPHS.clear()
    return f'<defs>{out}</defs>'


def fit(s, size, limit, font='serif', spacing=0):
    """Largest size not above `size` at which `s` is no wider than `limit`."""
    w = measure(s, size, font, spacing)
    return size if w <= limit else size * limit / w


def svg(width, height, title, content, desc=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">'
            f'<title id="title">{html.escape(title)}</title><desc id="desc">{html.escape(desc or title)}</desc>{glyph_defs()}{content}</svg>')


def lozenge(cx, cy, r, color, opacity=1):
    return f'<path d="M{cx} {cy - r}L{cx + r} {cy}L{cx} {cy + r}L{cx - r} {cy}Z" fill="{color}" opacity="{opacity}"/>'


def leader(x1, x2, y, color, opacity=.55):
    return f'<path d="M{x1:.1f} {y}H{x2:.1f}" stroke="{color}" stroke-width="1.1" stroke-dasharray=".1 4.2" stroke-linecap="round" opacity="{opacity}"/>'


def turn_arrow(x, y, color):
    return f'<path d="M{x} {y}H{x + 19}M{x + 14} {y - 4.5}L{x + 19} {y}L{x + 14} {y + 4.5}" stroke="{color}" stroke-width="1.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'


def chevron(x, y, color, size=4):
    return f'<path d="M{x - size * .6:.1f} {y - size}L{x + size * .6:.1f} {y}L{x - size * .6:.1f} {y + size}" stroke="{color}" stroke-width="1.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'


# ---------------------------------------------------------------- equations as outlines

TEX = r'''\documentclass[10pt]{article}
\usepackage{amsmath,amssymb,xcolor}
\usepackage{newpxtext,newpxmath}
\pagestyle{empty}
\newcommand\acc[1]{{\color[HTML]{FF0000}#1}}
\begin{document}
$\displaystyle %s$
\end{document}
'''

# Each equation is taken from the repository it is shown with (README, source or architecture notes).
EQUATIONS = {
    # zao-workbench · docs/architecture: "w = softmax(-(E - E_min) / T)", T = 1.0, 10 conformers
    'zao-softmax': r'w=\operatorname{softmax}\bigl(-(E-E_{\min})/T\bigr)',
    'zao-boltzmann': r'\acc{w_k}=\frac{\exp\!\bigl[-(E_k-E_{\min})/T\,\bigr]}{\sum_{j=1}^{10}\exp\!\bigl[-(E_j-E_{\min})/T\,\bigr]}',
    'zao-cosine': r'S_{ij}=\frac{\langle z_i,\,z_j\rangle}{\lVert z_i\rVert\,\lVert z_j\rVert},\qquad \acc{z_i}\in\mathbb{R}^{2048}',
    # EGMOF · README section 4.1 (Prop2Desc), 3.1 (RAC), 4.3 (WMSE)
    'egmof-forward-short': r'x_t=\sqrt{\bar\alpha_t}\,x_0+\sqrt{1-\bar\alpha_t}\;\epsilon',
    'egmof-forward': r'x_t=\sqrt{\bar\alpha_t}\,x_0+\sqrt{1-\bar\alpha_t}\;\epsilon,\qquad \bar\alpha_t=\prod_{s=1}^{t}(1-\beta_s)',
    'egmof-reverse': r'x_{t-1}=\frac{1}{\sqrt{\alpha_t}}\Bigl(x_t-\frac{1-\alpha_t}{\sqrt{1-\bar\alpha_t}}\,\acc{\epsilon_\theta}(x_t,t,c)\Bigr)+\sigma_t z',
    'egmof-rac': r'\begin{aligned}P_d(\mathcal S,p)&=\sum_{i\in\mathcal S}\sum_{j\in\mathcal G}p_i\,p_j\,\delta(d_{ij},d)\\[2pt] D_d(\mathcal S,p)&=\sum_{i\in\mathcal S}\sum_{j\in\mathcal G}(p_i-p_j)\,\delta(d_{ij},d)\end{aligned}',
    'egmof-wmse': r'\mathrm{WMSE}(x,\hat x)=\frac{\sum_{d=1}^{183}\acc{w_d}\,(\hat x_d-x_d)^2}{\sum_{d=1}^{183}\acc{w_d}}',
    # sno-rs · python/sno_rs/models/sno.py (forward), verify.py (check_symplecticity), README (spectral folding)
    'sno-symplectic-short': r'(D\Phi)^{\!\top}J\,(D\Phi)=J',
    'sno-shear': r'q\;\leftarrow\;q+\Delta t\,\bigl[\,\acc{\mathcal G_k}\,\varphi_k(\acc{\mathcal G_k}\,p)+\mathcal A_k\,p\,\bigr]',
    'sno-symplectic': r'(D\Phi)^{\!\top}J\,(D\Phi)=J,\qquad J=\begin{pmatrix}0&I\\-I&0\end{pmatrix}',
    'sno-folding': r'\lambda_{\mathrm{hi}}=P^{\top}(W_{L-1}\cdots W_0)\,P,\qquad \acc{\lambda_m}=\operatorname{Re}\Bigl(P^{\top}\prod_{k=0}^{L-1}\bigl(W_k+R_k(m)\bigr)P\Bigr)',
}
_parsed = {}


def typeset(name):
    """Returns (min_x, min_y, width, height, body) for an equation; body uses fill 'INK' and 'ACCENT'."""
    if name in _parsed:
        return _parsed[name]
    source = TEX % EQUATIONS[name]
    stamp = hashlib.sha256(source.encode()).hexdigest()[:16]
    cache = MATH_DIR / f'{name}.svg'
    if not cache.exists() or f'<!-- {stamp} -->' not in cache.read_text():
        MATH_DIR.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'eq.tex').write_text(source)
            subprocess.run(['latex', '-interaction=batchmode', '-halt-on-error', 'eq.tex'], cwd=tmp, check=True, capture_output=True)
            subprocess.run(['dvisvgm', '--no-fonts', '-o', 'eq.svg', 'eq.dvi'], cwd=tmp, check=True, capture_output=True)
            cache.write_text((Path(tmp) / 'eq.svg').read_text() + f'\n<!-- {stamp} -->\n')
    root = ET.fromstring(cache.read_text())
    ns, xl = '{http://www.w3.org/2000/svg}', '{http://www.w3.org/1999/xlink}href'
    glyphs = {}
    for el in root.find(ns + 'defs'):
        if el.tag == ns + 'path':
            glyphs[el.get('id')] = (el.get('d'), '')
    for el in root.find(ns + 'defs'):          # scaled aliases of the paths above
        if el.tag == ns + 'use':
            glyphs[el.get('id')] = (glyphs[el.get(xl)[1:]][0], el.get('transform', ''))

    def num(v):
        return f'{float(v):.3f}'.rstrip('0').rstrip('.')

    def walk(el):
        out = ''
        for child in el:
            tag = child.tag[len(ns):]
            if tag == 'use':
                d, tf = glyphs[child.get(xl)[1:]]
                d = re.sub(r'-?\d*\.\d+', lambda m: num(m.group()), d)
                out += f'<path transform="translate({num(child.get("x"))} {num(child.get("y"))}){tf}" d="{d}"/>'
            elif tag == 'rect':
                out += f'<rect x="{num(child.get("x"))}" y="{num(child.get("y"))}" width="{num(child.get("width"))}" height="{num(child.get("height"))}"/>'
            elif tag == 'g':
                inner = walk(child)
                out += f'<g fill="ACCENT">{inner}</g>' if child.get('fill') else inner
            elif tag == 'path':
                out += f'<path d="{child.get("d")}"/>'
        return out

    x, y, w, h = (float(v) for v in root.get('viewBox').split())
    _parsed[name] = (x, y, w, h, walk(root))
    return _parsed[name]


def equation(name, cx, cy, c, scale=2.0, max_width=None, max_height=None):
    """Draws the equation centred on (cx, cy). One TeX point becomes `scale` pixels."""
    x, y, w, h, body = typeset(name)
    if max_width:
        scale = min(scale, max_width / w)
    if max_height:
        scale = min(scale, max_height / h)
    tx, ty = cx - (x + w / 2) * scale, cy - (y + h / 2) * scale
    body = body.replace('ACCENT', c['gold'])
    return f'<g transform="translate({tx:.2f} {ty:.2f}) scale({scale:.3f})" fill="{c["ink"]}">{body}</g>'


# ---------------------------------------------------------------- header

GRAIN = Path(__file__).resolve().parent / 'grain.png'  # 1-bit crop of the grain photograph, 1500 px wide


def grain(c, w, h):
    """The grain disc behind the name. The bitmap is used as a mask, so each theme tints it with its own
    ink; it fades out below the name so that the equations stay on a clean ground."""
    data = base64.b64encode(GRAIN.read_bytes()).decode()
    return (f'<defs><mask id="grain" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
            f'<image href="data:image/png;base64,{data}" x="100" y="0" width="1000" height="{h}" preserveAspectRatio="none"/></mask>'
            f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{h}">'
            f'<stop offset="0" stop-color="#fff"/><stop offset=".52" stop-color="#fff"/>'
            f'<stop offset=".7" stop-color="#fff" stop-opacity=".28"/><stop offset="1" stop-color="#fff" stop-opacity=".12"/></linearGradient>'
            f'<mask id="fademask" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#fade)"/></mask></defs>'
            f'<g mask="url(#fademask)"><rect x="8" y="8" width="{w - 16}" height="{h - 16}" rx="5" fill="{c["grain"]}" opacity="{c["grain_opacity"]}" mask="url(#grain)"/></g>')


def header(c):
    w, h = 1200, 466
    p = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{c["bg"]}" stroke="{c["line"]}"/>'
    p += grain(c, w, h)
    p += f'<rect x="7.5" y="7.5" width="{w - 15}" height="{h - 15}" rx="5" fill="none" stroke="{c["line"]}" stroke-width=".8" opacity=".75"/>'
    kicker = 'MOLECULAR ML   ·   GENERATIVE MATERIALS   ·   NEURAL OPERATORS'
    kw = measure(kicker, 11, 'sans', 2.4)
    p += text(kicker, 600, 52, 11, c['muted'], 'sans', 2.4, 'middle', halo=(c['bg'], 5))
    p += f'<path d="M150 48H{600 - kw / 2 - 26:.1f}M{600 + kw / 2 + 26:.1f} 48H1050" stroke="{c["line"]}"/>'
    p += lozenge(600 - kw / 2 - 16, 48, 2.6, c['gold']) + lozenge(600 + kw / 2 + 16, 48, 2.6, c['gold'])
    p += text('Jiasheng Fu', 600, 170, 124, c['ink'], 'script', 0, 'middle')
    p += text('Pipelines that carry a molecule from a line of SMILES to an embedding, a crystal, or a trajectory.',
              600, 252, 19.5, c['muted'], 'italic', 0, 'middle', halo=(c['bg'], 6))
    p += f'<path d="M380 286H588M612 286H820" stroke="{c["line"]}"/>' + lozenge(600, 286, 3.4, c['gold'])
    cols = [('zao-softmax', 'ZAO', 'BOLTZMANN CONFORMER WEIGHTS'),
            ('egmof-forward-short', 'EGMOF', 'FORWARD DIFFUSION'),
            ('sno-symplectic-short', 'SNO', 'SYMPLECTIC FLOW MAP')]
    for i, (eq, who, what) in enumerate(cols):
        cx = 40 + (i + .5) * 1120 / 3
        if i:
            p += f'<path d="M{cx - 1120 / 6:.1f} 316V410" stroke="{c["line"]}"/>'
        ww, gap = measure(who, 10, 'sans', 1.8), 12
        total = ww + gap + 5 + gap + measure(what, 10, 'sans', 1.8)
        x0 = cx - total / 2
        p += text(who, x0, 330, 10, c['gold'], 'sans', 1.8)
        p += lozenge(x0 + ww + gap + 2.5, 326.5, 2, c['gold'], .8)
        p += text(what, x0 + ww + gap + 5 + gap, 330, 10, c['muted'], 'sans', 1.8)
        p += equation(eq, cx, 376, c, 2.05, 320)
    stack = 'PYTORCH   ·   RUST   ·   ONNX RUNTIME   ·   CUDA / MPS   ·   RDKIT   ·   PYO3'
    p += text(stack, 600, 440, 10, c['green'], 'sans', 2, 'middle')
    return w, h, p


# ---------------------------------------------------------------- pipeline cards

PIPELINES = [
    dict(
        slug='zao', number='01', category='PIPELINE   ·   4D MOLECULAR REPRESENTATION', meta='Python  ·  FastAPI  ·  MIT',
        title='zao-workbench', url=f'https://github.com/{USER}/zao-workbench',
        subtitle='A desktop workbench that drives the ZAO 4D conformer foundation model from SMILES to property models.',
        credit='Model and weights: SyntheticGestalt ZAO (222.7M parameters, frozen).  Workbench, engines and guides: mine.',
        stages=[('SMILES', 'standardise · desalt', '100 < MW < 1000 Da'),
                ('10 conformers', 'ETKDGv3 + MMFF94', 'nvMolKit GPU · RDKit CPU'),
                ('3D EGNN + 2D GIN', 'E(3)-equivariant, k = 16', '(B·K, 100, 256)'),
                ('64-query pooling', 'substructure cross-attention', '64 × 64 distances'),
                ('RBF Transformer', '3 layers, d = 1024', '(B, 10, 1024)'),
                ('Boltzmann weights', 'MMFF94 energies, T = 1', 'Eq. 1'),
                ('Ensemble Transformer', '6 layers, d = 2048', '(B, 2048)'),
                ('SVM + LightGBM', 'Optuna · scaffold-grouped CV', 'QSAR · screening')],
        rows=[(150, [('zao-boltzmann', 'BOLTZMANN CONFORMER WEIGHTS', 'Ten conformers per molecule, weighted by relative MMFF94 energy; low-energy conformers dominate.', 1.2),
                     ('zao-cosine', 'EMBEDDING SIMILARITY', 'Cosine similarity of 2,048-d embeddings, drawn as the heatmap and PCA map.', 1)])],
        stack=['PyTorch', 'CUDA / MPS', 'nvMolKit', 'RDKit', 'WSL2', 'FastAPI', 'Optuna', 'LightGBM'],
        alt='zao-workbench: SMILES, ten conformers, 3D EGNN and 2D GIN, 64-query pooling, RBF Transformer, Boltzmann weights, ensemble Transformer, SVM and LightGBM. Equations: Boltzmann conformer weights and cosine similarity of embeddings.',
    ),
    dict(
        slug='egmof', number='02', category='PIPELINE   ·   INVERSE DESIGN OF MOFS', meta='Rust  ·  Python  ·  MIT',
        title='EGMOF + egmof-rs', url=f'https://github.com/{USER}/EGMOF',
        subtitle='From a target property to an assembled metal-organic framework, with inference moved into Rust.',
        credit='Fork of Yeonghun1675/EGMOF (Han, Kang et al., Nature Communications 2026).  My addition: egmof-rs, a standalone Rust ONNX engine.',
        stages=[('Target property', 'e.g. hydrogen uptake', 'scalar condition c'),
                ('Prop2Desc', '1D conditional DDPM', '1,000 reverse steps'),
                ('183-d descriptor', '176 RAC + 7 Zeo++', 'Eq. 3'),
                ('Desc2MOF', 'seq2seq Transformer', 'beam search, width 5'),
                ('MOF2Desc', 'reverse validator', 'WMSE filter · Eq. 4'),
                ('SELFIES linkers', 'RDKit + xTB conformers', 'known and novel'),
                ('PORMAKE', 'topology assembly', '.cif crystal'),
                ('ZAO screening', 'linkers into pipeline 01', '4D embeddings')],
        rows=[(140, [('egmof-forward', 'FORWARD DIFFUSION', 'Descriptors are noised in closed form; the model learns to predict the noise.', 1),
                     ('egmof-reverse', 'REVERSE STEP, CONDITIONED ON THE PROPERTY', 'Iterated from t = 1000 down to 1 with z drawn from a standard normal.', 1.22)]),
              (226, [('egmof-rac', 'REVISED AUTOCORRELATIONS', 'Product and difference RACs over the crystal graph at bond depth d = 0 to 3.', 1.22),
                     ('egmof-wmse', 'WEIGHTED MSE GUIDANCE', 'Weights are random-forest feature importances over the 183 descriptors.', 1)])],
        stack=['PyTorch Lightning', 'ONNX Runtime', 'Rust', 'rayon', 'DirectML', 'SELFIES', 'xTB', 'PORMAKE'],
        alt='EGMOF and egmof-rs: target property, Prop2Desc diffusion, 183-d descriptor, Desc2MOF Transformer, MOF2Desc validator, SELFIES linkers, PORMAKE assembly, ZAO screening. Equations: forward diffusion, reverse step, revised autocorrelations, weighted MSE.',
    ),
    dict(
        slug='sno', number='03', category='PIPELINE   ·   SYMPLECTIC NEURAL OPERATORS', meta='Rust  ·  PyO3  ·  PyTorch',
        title='sno-rs', url=f'https://github.com/{USER}/sno-rs',
        subtitle='Symplectic neural operators for Hamiltonian PDEs, mathematically hardened and compiled to Rust.',
        credit='Built on Yeangmakara/SNO and Makara, Tanaka, Matsubara, Yaguchi (arXiv:2605.15881).  Speed-ups measured on Apple Silicon, 8 cores.',
        stages=[('Hamiltonian PDE', 'wave · Klein-Gordon', 'Schrödinger · Maxwell'),
                ('Rust dataset engine', 'RK45 · RK4 · Verlet · Yoshida4', '72-148× vs SciPy'),
                ('SymplecticFNO1d', 'DST-I Dirichlet · FFT periodic', 'alternating shears · Eq. 1'),
                ('Verification', 'self-adjoint < 1e-13', 'symplectic < 1e-12 · Eq. 2'),
                ('Spectral folding', 'L layers to K + 1 scalars', 'exact · Eq. 3'),
                ('Rust rollout', '3,000 autoregressive steps', '23-47× vs Torch CPU')],
        rows=[(140, [('sno-shear', 'ONE SHEAR BLOCK', 'A self-adjoint FNO wraps a pointwise MLP, plus a linear self-adjoint branch; q and p alternate.', 1.22),
                     ('sno-symplectic', 'SYMPLECTICITY, CHECKED BY AUTOGRAD', 'The exact Jacobian of the learned flow map preserves the canonical form.', 1)]),
              (148, [('sno-folding', 'EXACT SPECTRAL FOLDING', 'Each linear mixing matrix commutes with the spectral transform, so the operator collapses to scalar eigenvalues, computed once.', 1)])],
        stack=['Rust', 'PyO3', 'rayon', 'rustfft', 'maturin', 'PyTorch', 'NumPy'],
        alt='sno-rs: Hamiltonian PDE, Rust dataset engine, SymplecticFNO1d, verification, spectral folding, Rust rollout. Equations: shear block update, symplecticity condition, exact spectral folding.',
    ),
]


def pipeline_card(c, spec):
    w, x0, x1 = 1200, 40, 1160
    rail, top = 200, 292
    h = top + sum(rh for rh, _ in spec['rows']) + 16 * (len(spec['rows']) - 1) + 62
    p = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{c["bg"]}" stroke="{c["line"]}"/>'
    p += f'<rect x="7.5" y="7.5" width="{w - 15}" height="{h - 15}" rx="5" fill="none" stroke="{c["line"]}" stroke-width=".8" opacity=".75"/>'
    # masthead
    p += text(spec['number'], x0, 48, 14, c['gold'], 'serif')
    p += text(spec['category'], x0 + measure(spec['number'], 14) + 16, 47, 10, c['muted'], 'sans', 1.5)
    p += text(spec['meta'], x1, 47, 11, c['green'], 'sans', .3, 'end')
    p += text(spec['title'], x0 - 1, 100, 38, c['ink'])
    p += text(spec['subtitle'], x0, 131, 16.5, c['muted'], 'italic')
    p += text(spec['credit'], x0, 154, 10.5, c['muted'], 'sans', .15, opacity=.9)
    # the pipeline, set as a rail of stages
    stages, n = spec['stages'], len(spec['stages'])
    slot = (x1 - x0) / n
    p += f'<path d="M{x0} {rail}H{x1}" stroke="{c["line"]}" stroke-width="1.2"/>'
    for i, (name, how, note) in enumerate(stages):
        cx = x0 + (i + .5) * slot
        if i:
            p += chevron(cx - slot / 2, rail, c['gold'])
        p += f'<circle cx="{cx:.1f}" cy="{rail}" r="9" fill="{c["bg"]}"/>' + lozenge(round(cx, 1), rail, 4.2, c['gold'])
        p += text(str(i + 1), cx, rail - 16, 10.5, c['gold'], 'serif', 0, 'middle')
        p += text(name, cx, rail + 30, fit(name, 15, slot - 14), c['ink'], 'serif', 0, 'middle')
        p += text(how, cx, rail + 49, fit(how, 10.5, slot - 10, 'sans'), c['muted'], 'sans', 0, 'middle')
        p += text(note, cx, rail + 66, fit(note, 11, slot - 10, 'italic'), c['green'], 'italic', 0, 'middle')
    # the equations
    y, k = top, 0
    for rh, cells in spec['rows']:
        gap, total = 16, sum(wt for *_, wt in cells)
        unit = (x1 - x0 - gap * (len(cells) - 1)) / total
        x = x0
        for eq, caption, note, wt in cells:
            k += 1
            cw = unit * wt
            p += f'<rect x="{x + .5:.1f}" y="{y + .5}" width="{cw - 1:.1f}" height="{rh - 1}" rx="5" fill="{c["panel"]}" stroke="{c["line"]}"/>'
            label = f'EQ. {k}'
            p += text(label, x + 20, y + 28, 10, c['gold'], 'sans', 1.6)
            p += text(caption, x + 20 + measure(label, 10, 'sans', 1.6) + 14, y + 28, 10, c['muted'], 'sans', 1.6)
            p += equation(eq, x + cw / 2, y + (44 + rh - 36) / 2, c, 2.0, cw - 64, rh - 80)
            p += text(note, x + cw / 2, y + rh - 16, fit(note, 11.5, cw - 40, 'italic'), c['muted'], 'italic', 0, 'middle', .95)
            x += cw + gap
        y += rh + 16
    # colophon: the stack, then the way in
    fy = h - 30
    p += text('STACK', x0, fy + 3.5, 10, c['gold'], 'sans', 1.6)
    x = x0 + measure('STACK', 10, 'sans', 1.6) + 18
    for i, item in enumerate(spec['stack']):
        if i:
            p += lozenge(round(x + 9, 1), fy, 1.8, c['gold'], .7)
            x += 18
        p += text(item, x, fy + 3.8, 11, c['green'], 'sans', .2)
        x += measure(item, 11, 'sans', .2)
    cta = 'OPEN THE REPOSITORY'
    cw = measure(cta, 10, 'sans', 1.6)
    p += leader(x + 20, x1 - 32 - cw - 14, fy, c['gold'])
    p += text(cta, x1 - 32 - cw, fy + 3.5, 10, c['gold'], 'sans', 1.6)
    p += turn_arrow(x1 - 20, fy, c['gold'])
    return w, h, p


# ---------------------------------------------------------------- write files

for theme, c in PALETTES.items():
    w, h, p = header(c)
    (ASSETS / f'header-{theme}.svg').write_text(svg(w, h, 'Jiasheng Fu', p,
        'Jiasheng Fu, set in a script hand. Molecular ML, generative materials, neural operators. Three equations: Boltzmann conformer weights (ZAO), forward diffusion (EGMOF), and the symplectic flow-map condition (SNO).'))
    for spec in PIPELINES:
        w, h, p = pipeline_card(c, spec)
        (ASSETS / f'pipeline-{spec["slug"]}-{theme}.svg').write_text(svg(w, h, spec['title'], p, spec['alt']))


def picture(slug, alt, width='100%'):
    return f'''<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/{slug}-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/{slug}-light.svg">
  <img alt="{alt}" src="./assets/{slug}-light.svg" width="{width}">
</picture>'''


README_PATH = ROOT / 'README.md'
_old = README_PATH.read_text() if README_PATH.exists() else ''
_m = re.search(r'<!-- focus:start -->.*?<!-- focus:end -->', _old, re.S)
FOCUS = _m.group(0) if _m else '<!-- focus:start -->\n<!-- focus:end -->'  # kept as-is; refreshed by update-focus.py

# Each card sits in a <p> so that Markdown treats it as one HTML block; a line that begins with <a> is
# parsed as a paragraph, which empties the <picture> and breaks both the link and the dark variant.
cards = '\n\n'.join(f'<p><a href="{s["url"]}">{picture("pipeline-" + s["slug"], s["alt"])}</a></p>' for s in PIPELINES)

readme = f'''<!-- Static artwork is kept in this repository. Daily contribution artwork is refreshed by GitHub Actions. -->
<p align="center">{picture('header', 'Jiasheng Fu. Molecular ML, generative materials, neural operators.')}</p>

<p align="center">
  <b>I build the pipelines around scientific models.</b><br>
  Conformers on the GPU, diffusion over descriptors, operators that keep their symplectic form,<br>
  and the Rust that makes each of them fast enough to use.
</p>

## Pipelines

<sub>Each card reads left to right as the pipeline runs. The equations are the ones the code implements.</sub>

{cards}

<p align="center"><sub>The pipelines connect: linkers generated by <a href="https://github.com/{USER}/EGMOF">EGMOF</a> are capped and passed to <a href="https://github.com/{USER}/zao-workbench">zao-workbench</a> for 4D screening, and the Rust engines in <a href="https://github.com/{USER}/EGMOF/tree/main/egmof-rs">egmof-rs</a> and <a href="https://github.com/{USER}/sno-rs">sno-rs</a> share one idea: train in PyTorch, run in Rust.</sub></p>

## Ledger

{picture('ledger', 'Contributions over the past year, public repositories, and monthly activity. Updated daily.')}

## Recently pushed

<table>
{FOCUS}
</table>

## Elsewhere

<p align="center">
  <a href="https://github.com/{USER}/chem-rs">chem-rs</a> ·
  <a href="https://github.com/{USER}/NMR-READ">NMR-READ</a> ·
  <a href="https://github.com/{USER}/decoupled-gtl">decoupled-gtl</a> ·
  <a href="https://github.com/{USER}/dwsim2idaes">dwsim2idaes</a> ·
  <a href="https://github.com/{USER}/open-chem-index">open-chem-index</a> ·
  <a href="https://molastria.com/">MolAstria</a>
</p>

{picture('snake', 'Animated snake moving through the cells of a year of GitHub contributions.')}

<p align="center"><sub><a href="https://github.com/{USER}?tab=repositories">All repositories ↗</a> &nbsp; · &nbsp; Contribution animation by <a href="https://github.com/Platane/snk">Platane/snk</a></sub></p>
'''
README_PATH.write_text(readme)
print('Built the header, three pipeline cards and the profile README.')
