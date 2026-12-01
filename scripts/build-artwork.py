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
import math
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
    'sno-folding': r'\lambda_{\mathrm{hi}}=P^{\top}(W_{L-1}\cdots W_0)\,P,\qquad \acc{\lambda_m}=\operatorname{Re}\Bigl(P^{\top}\bigl(W_{L-1}+R_{L-1}(m)\bigr)\cdots\bigl(W_0+R_0(m)\bigr)P\Bigr)',
    # foundations figure
    'qm-schrodinger': r'i\hbar\,\frac{\partial\psi}{\partial t}=\hat H\,\psi',
    'qm-packet': r'\operatorname{Re}\psi(x)=e^{-x^{2}/2\sigma^{2}}\cos kx',
    'cm-hamilton': r'\dot q=\frac{\partial H}{\partial p},\qquad \dot p=-\frac{\partial H}{\partial q}',
    'cm-pendulum': r'H=\tfrac{1}{2}\,p^{2}-\cos q',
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


def equation(name, cx, cy, c, scale=2.0, max_width=None, max_height=None, anchor='middle', fill=None):
    """Draws the equation centred on (cx, cy), or with its left or right edge at cx. One TeX point becomes `scale` pixels."""
    x, y, w, h, body = typeset(name)
    cx += w * scale / 2 if anchor == 'start' else -w * scale / 2 if anchor == 'end' else 0
    if max_width:
        scale = min(scale, max_width / w)
    if max_height:
        scale = min(scale, max_height / h)
    tx, ty = cx - (x + w / 2) * scale, cy - (y + h / 2) * scale
    body = body.replace('ACCENT', c['gold'])
    return f'<g transform="translate({tx:.2f} {ty:.2f}) scale({scale:.3f})" fill="{fill or c["ink"]}">{body}</g>'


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
    kicker = 'STATISTICAL MECHANICS   ·   DIFFERENTIAL EQUATIONS   ·   NEURAL MODELS'
    kw = measure(kicker, 11, 'sans', 2.4)
    p += text(kicker, 600, 52, 11, c['muted'], 'sans', 2.4, 'middle', halo=(c['bg'], 5))
    p += f'<path d="M150 48H{600 - kw / 2 - 26:.1f}M{600 + kw / 2 + 26:.1f} 48H1050" stroke="{c["line"]}"/>'
    p += lozenge(600 - kw / 2 - 16, 48, 2.6, c['gold']) + lozenge(600 + kw / 2 + 16, 48, 2.6, c['gold'])
    p += text('Jiasheng Fu', 600, 170, 124, c['ink'], 'script', 0, 'middle')
    p += text('Curious about what statistical mechanics, differential equations and neural models can teach one another.',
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
        slug='zao', number='01', category='STATISTICAL MECHANICS   ·   4D MOLECULAR REPRESENTATION', meta='Python  ·  FastAPI  ·  MIT',
        title='zao-workbench', url=f'https://github.com/{USER}/zao-workbench',
        subtitle='A molecule is an ensemble of shapes, and this model is built to be told so.',
        credit='Model and weights: SyntheticGestalt ZAO, 222.7M parameters, used frozen.  The repository is a workbench for exploring it.',
        stages=[('SMILES', 'standardise · desalt', '100 < MW < 1000 Da'),
                ('10 conformers', 'ETKDGv3 + MMFF94', 'nvMolKit GPU · RDKit CPU'),
                ('3D EGNN + 2D GIN', 'E(3)-equivariant, k = 16', '(B·K, 100, 256)'),
                ('64-query pooling', 'substructure cross-attention', '64 × 64 distances'),
                ('RBF Transformer', '3 layers, d = 1024', '(B, 10, 1024)'),
                ('Boltzmann weights', 'MMFF94 energies, T = 1', 'Eq. 1'),
                ('Ensemble Transformer', '6 layers, d = 2048', '(B, 2048)'),
                ('SVM + LightGBM', 'Optuna · scaffold-grouped CV', 'QSAR · screening')],
        rows=[(150, [('zao-boltzmann', 'BOLTZMANN CONFORMER WEIGHTS', 'Ten conformers per molecule, weighted by relative MMFF94 energy; low-energy conformers dominate.', 1.2),
                     ('zao-cosine', 'EMBEDDING SIMILARITY', 'Cosine similarity between 2,048-d embeddings, drawn as the heatmap in the workbench.', 1)])],
        stack=['PyTorch', 'CUDA / MPS', 'nvMolKit', 'RDKit', 'WSL2', 'FastAPI', 'Optuna', 'LightGBM'],
        alt='zao-workbench: SMILES, ten conformers, 3D EGNN and 2D GIN, 64-query pooling, RBF Transformer, Boltzmann weights, ensemble Transformer, SVM and LightGBM. Equations: Boltzmann conformer weights and cosine similarity of embeddings.',
    ),
    dict(
        slug='egmof', number='02', category='DIFFUSION   ·   INVERSE DESIGN OF MOFS', meta='Rust  ·  Python  ·  MIT',
        title='EGMOF + egmof-rs', url=f'https://github.com/{USER}/EGMOF',
        subtitle='Generation as a physical process run backwards: noise in, a material out, steered by the property one wants.',
        credit='Method: Han, Kang et al., Nature Communications 2026 (Yeonghun1675/EGMOF).  The fork adds egmof-rs, the same inference in Rust.',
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
        slug='sno', number='03', category='HAMILTONIAN PDES   ·   SYMPLECTIC NEURAL OPERATORS', meta='Rust  ·  PyO3  ·  PyTorch',
        title='sno-rs', url=f'https://github.com/{USER}/sno-rs',
        subtitle='A network that cannot break the geometry of the equation it learns, whatever its weights.',
        credit='Idea: Makara, Tanaka, Matsubara, Yaguchi, arXiv:2605.15881 (Yeangmakara/SNO).  The repository revisits its mathematics and moves the rollout into Rust.',
        stages=[('Hamiltonian PDE', 'wave · Klein-Gordon', 'Schrödinger · Maxwell'),
                ('Rust dataset engine', 'RK45 · RK4 · Verlet · Yoshida4', 'parallel across cores'),
                ('SymplecticFNO1d', 'DST-I Dirichlet · FFT periodic', 'alternating shears · Eq. 1'),
                ('Verification', 'self-adjoint and symplectic', 'to rounding error · Eq. 2'),
                ('Spectral folding', 'L layers to K + 1 scalars', 'exact · Eq. 3'),
                ('Rust rollout', 'thousands of autoregressive steps', 'one multiply per mode')],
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


# ---------------------------------------------------------------- foundations figure

# What each model actually takes from the two mechanics. Every line is checked against the repository
# named on its card (or, for MMFF94, against the force field's own literature).
FOUNDATIONS = [
    ('ZAO',
     ('MMFF94, the force field behind every conformer', 'energy, was fitted to ab initio calculations.'),
     ('Each conformer is relaxed on a classical energy', 'surface; that energy filters and weights it.')),
    ('EGMOF',
     ('New linkers are relaxed with GFN2-xTB; the', 'band-gap targets come from DFT (QMOF).'),
     ('Hydrogen-uptake labels come from classical', 'grand-canonical Monte Carlo (RASPA).')),
    ('SNO',
     ('The Schrödinger equation is one of its PDEs:', 'Re ψ and Im ψ take the roles of q and p.'),
     ('Hamilton’s equations and the symplectic form;', 'Verlet and Yoshida integrators make the data.')),
]


def foundations(c):
    """Quantum mechanics above (Gaussian wave packets), classical mechanics below (the phase portrait of a
    pendulum), the three models between. Both drawings are computed from their equations; the carrier wave
    and three phase points move."""
    w, h, x0, x1 = 1200, 668, 40, 1160
    pitch = (x1 - x0) / 3
    cols = [x0 + (i + .5) * pitch for i in range(3)]
    p = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{c["bg"]}" stroke="{c["line"]}"/>'
    p += f'<rect x="7.5" y="7.5" width="{w - 15}" height="{h - 15}" rx="5" fill="none" stroke="{c["line"]}" stroke-width=".8" opacity=".75"/>'
    p += lozenge(x0 + 4, 44, 3.4, c['gold'])
    p += text('FOUNDATIONS   ·   QUANTUM AND CLASSICAL MECHANICS', x0 + 20, 47, 10, c['muted'], 'sans', 1.5)
    p += text('what each model borrows', x1, 47, 11, c['green'], 'sans', .3, 'end')
    p += text('Two mechanics underneath', x0 - 1, 100, 38, c['ink'])
    p += text('What each of the three takes from quantum mechanics, and what it takes from classical mechanics.', x0, 131, 16.5, c['muted'], 'italic')

    # ---- quantum band: Re psi of three Gaussian wave packets, carrier moving under a fixed envelope
    qy, amp, sigma = 252, 40, 60
    p += text('QUANTUM MECHANICS', x0, 178, 10, c['gold'], 'sans', 1.8)
    p += text('drawn:', x0, 197, 11.5, c['muted'], 'italic')
    p += equation('qm-packet', x0 + 42, 193, c, 1.12, anchor='start', fill=c['muted'])
    p += equation('qm-schrodinger', x1, 184, c, 1.75, anchor='end')
    p += f'<path d="M{x0} {qy}H{x1}" stroke="{c["line"]}"/>'
    frames = 8
    for i, cx in enumerate(cols):
        lam = (27, 20, 15)[i]                      # shorter wavelength, higher momentum, left to right
        xs = [cx - 171 + 3 * n for n in range(115)]
        env = [amp * math.exp(-(x - cx) ** 2 / (2 * sigma ** 2)) for x in xs]
        for sign in (1, -1):
            d = 'M' + 'L'.join(f'{x:.1f} {qy - sign * e:.1f}' for x, e in zip(xs, env))
            p += f'<path d="{d}" fill="none" stroke="{c["gold"]}" stroke-width=".8" stroke-dasharray="2 3" opacity=".55"/>'
        def wave(phase):
            return 'M' + 'L'.join(f'{x:.1f} {qy - e * math.cos(2 * math.pi * (x - cx) / lam - phase):.1f}' for x, e in zip(xs, env))
        values = ';'.join(wave(2 * math.pi * k / frames) for k in range(frames + 1))
        p += (f'<path d="{wave(0)}" fill="none" stroke="{c["gold"]}" stroke-width="1.5" stroke-linejoin="round">'
              f'<animate attributeName="d" dur="{2.6 + .5 * i:.1f}s" repeatCount="indefinite" values="{values}"/></path>')

    # ---- the three models, with what flows down from above and up from below
    ny = 398
    for i, (name, qm, cm) in enumerate(FOUNDATIONS):
        cx = cols[i]
        p += f'<path d="M{cx - 4} 304L{cx} 309L{cx + 4} 304" stroke="{c["gold"]}" stroke-width="1.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
        for n, line in enumerate(qm):
            p += text(line, cx, 331 + 17 * n, 12.5, c['ink'], 'sans', .1, 'middle', .88)
        nw = measure(name, 25)
        p += text(name, cx, ny + 8, 25, c['ink'], 'serif', 0, 'middle')
        p += lozenge(round(cx - nw / 2 - 16, 1), ny, 3.2, c['gold']) + lozenge(round(cx + nw / 2 + 16, 1), ny, 3.2, c['gold'])
        left = x0 if i == 0 else cols[i - 1] + measure(FOUNDATIONS[i - 1][0], 25) / 2 + 30
        p += f'<path d="M{left:.1f} {ny}H{cx - nw / 2 - 30:.1f}" stroke="{c["line"]}"/>'
        if i == 2:
            p += f'<path d="M{cx + nw / 2 + 30:.1f} {ny}H{x1}" stroke="{c["line"]}"/>'
        for n, line in enumerate(cm):
            p += text(line, cx, 440 + 17 * n, 12.5, c['ink'], 'sans', .1, 'middle', .88)
        p += f'<path d="M{cx - 4} 477L{cx} 472L{cx + 4} 477" stroke="{c["green"]}" stroke-width="1.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

    # ---- classical band: phase portrait of a pendulum, H = p^2/2 - cos q, one well under each model
    cy, ps, qs = 540, 19, 2 * math.pi / pitch       # pixels per unit of p; radians of q per pixel
    def mom(E, q):
        return math.sqrt(max(0.0, 2 * (E + math.cos(q))))
    xs = [x0 + 2.0 * n for n in range(int((x1 - x0) / 2) + 1)]
    sep = [2 * abs(math.cos((x - cols[0]) * qs / 2)) * ps for x in xs]
    lobe = 'M' + 'L'.join(f'{x:.1f} {cy - v:.1f}' for x, v in zip(xs, sep)) + 'L' + 'L'.join(f'{x:.1f} {cy + v:.1f}' for x, v in zip(reversed(xs), reversed(sep))) + 'Z'
    p += f'<path d="{lobe}" fill="{c["green"]}" opacity=".07"/>'
    for sign in (1, -1):                               # separatrix
        d = 'M' + 'L'.join(f'{x:.1f} {cy - sign * v:.1f}' for x, v in zip(xs, sep))
        p += f'<path d="{d}" fill="none" stroke="{c["green"]}" stroke-width="1.3" opacity=".95"/>'
    rot = {}
    for E, op in ((1.45, .6), (2.1, .45), (2.9, .32)):  # rotations: the pendulum goes over the top
        for sign in (1, -1):
            pts = [(x, cy - sign * mom(E, (x - cols[0]) * qs) * ps) for x in xs]
            rot[(E, sign)] = pts
            p += f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}" fill="none" stroke="{c["green"]}" stroke-width="1" opacity="{op}"/>'
    orbit = {}
    for cx in cols:                                    # librations: closed orbits around each well
        for E, op in ((-.8, .9), (-.35, .8), (.2, .7), (.68, .6)):
            qmax = math.acos(-E)
            qv = [-qmax + 2 * qmax * n / 60 for n in range(61)]
            top = [(cx + q / qs, cy - mom(E, q) * ps) for q in qv]
            bottom = [(cx + q / qs, cy + mom(E, q) * ps) for q in reversed(qv)]
            d = 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in top + bottom) + 'Z'
            orbit[(cx, E)] = d
            p += f'<path d="{d}" fill="none" stroke="{c["green"]}" stroke-width="1" opacity="{op}"/>'
        p += f'<circle cx="{cx:.1f}" cy="{cy}" r="1.8" fill="{c["green"]}"/>'
    for i, cx in enumerate(cols):                      # one phase point per well, moving clockwise as q-dot = p requires
        p += (f'<circle r="3.4" fill="{c["gold"]}"><animateMotion dur="{7 + 1.5 * i:.1f}s" begin="-{1.3 * i:.1f}s" repeatCount="indefinite" '
              f'path="{orbit[(cx, .2)]}"/></circle>')
    over = 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in rot[(2.1, 1)])
    back = 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in reversed(rot[(2.1, -1)]))
    p += f'<circle r="2.6" fill="{c["gold"]}" opacity=".85"><animateMotion dur="15s" repeatCount="indefinite" path="{over}"/></circle>'
    p += f'<circle r="2.6" fill="{c["gold"]}" opacity=".85"><animateMotion dur="15s" begin="-6s" repeatCount="indefinite" path="{back}"/></circle>'
    p += text('CLASSICAL MECHANICS', x0, 622, 10, c['gold'], 'sans', 1.8)
    p += text('drawn:', x0, 641, 11.5, c['muted'], 'italic')
    p += equation('cm-pendulum', x0 + 42, 637, c, 1.12, anchor='start', fill=c['muted'])
    p += equation('cm-hamilton', x1, 628, c, 1.75, anchor='end')
    return w, h, p


# ---------------------------------------------------------------- write files

FOUNDATIONS_ALT = ('Quantum mechanics above, drawn as three Gaussian wave packets with the Schrödinger equation; classical mechanics below, '
                   'drawn as the phase portrait of a pendulum with Hamilton’s equations; the three models between. '
                   + ' '.join(f'{name}: from quantum mechanics, {" ".join(qm)} From classical mechanics, {" ".join(cm)}' for name, qm, cm in FOUNDATIONS))


for theme, c in PALETTES.items():
    w, h, p = header(c)
    (ASSETS / f'header-{theme}.svg').write_text(svg(w, h, 'Jiasheng Fu', p,
        'Jiasheng Fu, set in a script hand. Statistical mechanics, differential equations, neural models. Three equations: Boltzmann conformer weights (ZAO), forward diffusion (EGMOF), and the symplectic flow-map condition (SNO).'))
    w, h, p = foundations(c)
    (ASSETS / f'foundations-{theme}.svg').write_text(svg(w, h, 'Two mechanics underneath', p, FOUNDATIONS_ALT))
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

readme = f'''<!-- Static artwork is kept in this repository. Contribution artwork is refreshed every two hours by GitHub Actions. -->
<p align="center">{picture('header', 'Jiasheng Fu. Curious about what statistical mechanics, differential equations and neural models can teach one another.')}</p>

## Three ideas I keep returning to

<sub>Each card follows one model from input to output, with its equations at the centre. The models belong to their authors, who are named on each card.</sub>

{cards}

## Two mechanics underneath

<sub>Quantum mechanics above, classical mechanics below, the three models between. Each line names something the model really borrows.</sub>

<p>{picture('foundations', FOUNDATIONS_ALT)}</p>

## What could come next

One current line of world-model research, from Yann LeCun and collaborators, rests on a single idea: predict the representation, not the pixels. [V-JEPA 2](https://arxiv.org/abs/2506.09985) learns from video and plans robot actions in that latent space. [LeJEPA](https://arxiv.org/abs/2511.08544) argues that the embeddings should follow an isotropic Gaussian, [LeWorldModel](https://arxiv.org/abs/2603.19312) trains such a model end to end from pixels with two loss terms, and a [later paper](https://arxiv.org/abs/2605.26379) gives conditions under which the representation provably recovers the latent variables of the world.

Each of the three ideas above has a place in that picture, and some of the joining has already begun:

- **A predictor that keeps the symplectic form.** [LeHami](https://arxiv.org/abs/2610.15267) replaces the JEPA predictor with a Hamiltonian flow and a leapfrog step, tested on pendulums, a two-body system and a cart pole. SNO builds the same guarantee into an operator for PDEs. A latent world model for fields, with a structure-preserving operator as its predictor, is the combination I would most like to try.
- **Molecules as an ensemble, predicted in latent space.** [Mol-JEPA](https://arxiv.org/abs/2608.22642) and [Atom-JEPA](https://arxiv.org/abs/2610.08400) bring latent prediction to molecules and crystals; their abstracts speak of structures, not of conformer ensembles or of motion. A model that predicts, in representation space, how a Boltzmann-weighted ensemble shifts is something I would like to see.
- **Design as planning.** EGMOF diffuses toward a target property in descriptor space; a world model plans toward a goal in latent space. Both search an abstract space instead of atom positions, and I would like to know how far one can do the other's job.
- **Gaussian latents on both sides.** A diffusion model ends in Gaussian noise, and LeJEPA asks for Gaussian embeddings. Whether that is coincidence or a shared reason is something I would like to understand.

<sub>Papers as cited on arXiv in December 2026.</sub>

## What I hope to see

These ideas were developed apart, and I think they belong together. The forward process of a diffusion model is, in its continuous limit, a stochastic differential equation; its density follows a Fokker–Planck equation, and that is the same mathematics statistical mechanics uses for relaxation toward equilibrium. A map that preserves symplectic structure is what molecular dynamics has relied on for decades to stay stable over long runs.

I expect models that draw on all of this at once to do things none of them does alone, in ways that are hard to predict from here. Molecules and materials are where I would most like to see it tried, and I would like to help find out what happens.

## Ledger

{picture('ledger', 'Contributions over the past year, public repositories, and monthly activity. Refreshed every two hours.')}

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
