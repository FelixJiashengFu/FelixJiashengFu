"""Build the profile artwork and README.md from chapter notes and computed H2 data.

Everything is typography: text and equations are converted to outline paths, so the SVGs
do not depend on the visitor's fonts. The one-electron plots are computed in atomic units.

Needs Python `fonttools`, the macOS fonts Georgia, Georgia Italic, Arial and Snell Roundhand
(set FONT_DIR to a folder holding them on another machine), and, only when an equation is
new or edited, a TeX installation with `latex`, `dvisvgm` and the newpx fonts. Typeset
equations are cached in scripts/math/, so a plain rebuild does not need TeX.
"""
from pathlib import Path
import base64
import csv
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

import project_banner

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
    if '.notdef' in names:
        raise ValueError(f'Unsupported character in {font}: {s!r}')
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

# Atomic units throughout. References and conventions are in MAINTENANCE.md.
EQUATIONS = {
    'rung-rho': r'\rho(\mathbf r)',
    'rung-grad': r'\nabla\rho(\mathbf r)',
    'rung-tau': r'\tau=\tfrac12\!\sum_{i\in\mathrm{occ}} |\nabla\phi_i|^2',
    'rung-exchange': r'E_x^{\rm Fock}[\{\phi_i\}_{\rm occ}]',
    'rung-virtual': r'\{\phi_a,\,\varepsilon_a\}_{a\in\mathrm{virt}}',
    'ks-split': r'E_{xc}[\rho]=F[\rho]-T_s[\rho]-E_H[\rho]',
    'ks-orbitals': r'\rho(\mathbf r)=\sum_{i\in\mathrm{occ}}|\phi_i(\mathbf r)|^2',
    'ks-energy': r'F[\rho]=T_s[\rho]+E_H[\rho]+\acc{E_{xc}[\rho]}',
    'pbe-zero': r'F_x(s)=1+\mu s^2+O(s^4)',
    'pbe-gradient': r's=\frac{|\nabla\rho|}{2k_F\rho},\qquad k_F=(3\pi^2\rho)^{1/3}',
    'pbe-energy': r'E_x^{\rm PBE}=-C_x\!\int\!\rho^{4/3}\,\acc{F_x(s)}\,d^3r',
    'pbe-factor': r'F_x(s)=1+\kappa-\frac{\kappa}{1+\acc{\mu}\,s^2/\kappa},\qquad \kappa=0.804',
    'pbe-curvature': r'\begin{aligned}F_x^{\prime\prime}(0)&=2\mu\\[5pt]\mu_{\rm PBE}&\simeq 0.21951,\qquad\acc{\mu_{\rm PBEsol}}=\frac{10}{81}\end{aligned}',
    'h-charge': r'E(q,0)=-q/2,\quad 0\le q\le 1',
    'h-linear': r'E(q,0)=(1-q)E(0,0)+qE(1,0)=\acc{-q/2}',
    'h-spin': r'E(1-t,t)=E(1,0)=\acc{-1/2}',
    'h-plane': r'E(n_{\uparrow},n_{\downarrow})=-\tfrac12\acc{(n_{\uparrow}+n_{\downarrow})},\qquad n_{\uparrow},n_{\downarrow}\geq 0,\quad n_{\uparrow}+n_{\downarrow}\leq 1',
    'atom-radial': r'P_Z(r)=4Z^3 r^2 e^{-2Zr}',
    'atom-exact': r'E_H=-E_x^{\rm exact}=\frac{5Z}{16}',
    'atom-error': r'\Delta_x=E_H+E_x^{\rm LSDA}',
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


def grain(c, w, h, name_y):
    """The grain disc behind the name. The bitmap is used as a mask, so each theme tints it with its own
    ink. Keep the 1500 × 699 texture at its original aspect ratio as the banner grows."""
    data = base64.b64encode(GRAIN.read_bytes()).decode()
    top = name_y - 170
    return (f'<defs><mask id="grain" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
            f'<image href="data:image/png;base64,{data}" x="100" y="{top}" width="1000" height="466"/></mask>'
            f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="0" y1="{top}" x2="0" y2="{top + 466}">'
            f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".21" stop-color="#fff"/>'
            f'<stop offset=".52" stop-color="#fff"/><stop offset=".7" stop-color="#fff" stop-opacity=".28"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="fademask" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#fade)"/></mask></defs>'
            f'<g mask="url(#fademask)"><rect x="8" y="8" width="{w - 16}" height="{h - 16}" rx="5" fill="{c["grain"]}" opacity="{c["grain_opacity"]}" mask="url(#grain)"/></g>')


def header(c):
    w, h = 1200, 568
    kicker_y, name_y, tagline_y = 74, 232, 330
    divider_y, label_y = 368, 412
    p = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{c["bg"]}" stroke="{c["line"]}"/>'
    p += grain(c, w, h, name_y)
    p += f'<rect x="7.5" y="7.5" width="{w - 15}" height="{h - 15}" rx="5" fill="none" stroke="{c["line"]}" stroke-width=".8" opacity=".75"/>'
    kicker = 'DENSITY FUNCTIONAL THEORY   ·   EXCHANGE AND CORRELATION   ·   1927–2026'
    kw = measure(kicker, 11, 'sans', 2.4)
    p += text(kicker, 600, kicker_y + 4, 11, c['muted'], 'sans', 2.4, 'middle', halo=(c['bg'], 5))
    p += f'<path d="M150 {kicker_y}H{600 - kw / 2 - 26:.1f}M{600 + kw / 2 + 26:.1f} {kicker_y}H1050" stroke="{c["line"]}"/>'
    p += lozenge(600 - kw / 2 - 16, kicker_y, 2.6, c['gold']) + lozenge(600 + kw / 2 + 16, kicker_y, 2.6, c['gold'])
    p += text('Jiasheng Fu', 600, name_y, 124, c['ink'], 'script', 0, 'middle')
    p += text(TAGLINE, 600, tagline_y, 19.5, c['muted'], 'italic', 0, 'middle', halo=(c['bg'], 6))
    p += f'<path d="M380 {divider_y}H588M612 {divider_y}H820" stroke="{c["line"]}"/>' + lozenge(600, divider_y, 3.4, c['gold'])
    cols = [('ks-split', '1965', 'KOHN–SHAM'),
            ('pbe-zero', '1996', 'PBE EXCHANGE'),
            ('h-charge', '2021', 'DM21  ·  HYDROGEN TARGET')]
    for i, (eq, who, what) in enumerate(cols):
        cx = 40 + (i + .5) * 1120 / 3
        if i:
            p += f'<path d="M{cx - 1120 / 6:.1f} {label_y - 14}v94" stroke="{c["line"]}"/>'
        ww, gap = measure(who, 10, 'sans', 1.8), 12
        total = ww + gap + 5 + gap + measure(what, 10, 'sans', 1.8)
        x0 = cx - total / 2
        p += text(who, x0, label_y, 10, c['gold'], 'sans', 1.8)
        p += lozenge(x0 + ww + gap + 2.5, label_y - 3.5, 2, c['gold'], .8)
        p += text(what, x0 + ww + gap + 5 + gap, label_y, 10, c['muted'], 'sans', 1.8)
        p += equation(eq, cx, label_y + 46, c, 2.05, 320)
    stack = 'THOMAS–FERMI   ·   DIRAC   ·   KOHN–SHAM   ·   PBE   ·   DM21   ·   SKALA'
    p += text(stack, 600, h - 44, 10, c['green'], 'sans', 2, 'middle')
    return w, h, p


# ---------------------------------------------------------------- pipeline cards

ATLAS = 'https://felixjiashengfu.github.io/exc-functional-history/?lang=en'
REPO = f'https://github.com/{USER}/exc-functional-history'
PROFILE = f'https://github.com/{USER}/{USER}/blob/main'
TAGLINE = 'How much can we learn about interacting electrons from their density alone?'
HEADER_ALT = f'Jiasheng Fu. {TAGLINE} A history of exchange and correlation in density functional theory, 1927–2026.'

PIPELINES = [
    dict(
        slug='ks', number='01', category='1927–1965   ·   THE FOUNDATIONS OF DENSITY FUNCTIONAL THEORY', meta='01 / 03  ·  Kohn–Sham theory',
        title='What the orbitals leave out', url=ATLAS + '#ks',
        subtitle='Imagine switching off the repulsion between electrons while keeping their ground-state density exactly the same.',
        credit='Walter Kohn and Lu Jeu Sham, Self-Consistent Equations Including Exchange and Correlation Effects, Physical Review (1965).',
        stages=[('Thomas–Fermi', 'Kinetic energy from density', '1927–28'),
                ('Dirac', 'Local exchange', '1930'),
                ('Hohenberg–Kohn', 'The density fixes the potential', '1964 · up to a constant'),
                ('Kohn–Sham', 'Orbitals give the same density', '1965'),
                ('Exchange and correlation', 'What remains after subtraction', 'the functional to approximate')],
        rows=[(150, [('ks-orbitals', 'THE SAME DENSITY', 'Sum over occupied spin orbitals of the auxiliary system.', 1),
                     ('ks-energy', 'THE UNIVERSAL FUNCTIONAL', 'Subtract the orbital kinetic energy and classical repulsion. The remainder includes a kinetic correction.', 1.22)])],
        topics=['Electron density', 'Noninteracting orbitals', 'Hartree energy', 'Exchange and correlation'],
        alt='Kohn and Sham (1965). Occupied auxiliary orbitals reproduce the ground-state density. Subtract their kinetic energy and the classical Hartree term from the universal functional to define the exchange–correlation energy.',
    ),
    dict(
        slug='pbe', number='02', category='1996–2008   ·   GENERALIZED GRADIENT APPROXIMATIONS', meta='02 / 03  ·  PBE and PBEsol',
        title='When the density changes from point to point', url=ATLAS + '#pbe',
        subtitle='Two points can have the same density. What if one lies in a nearly uniform region and the other at the edge of a molecule?',
        credit='John P. Perdew, Kieron Burke and Matthias Ernzerhof (1996). John P. Perdew and colleagues revisited the gradient expansion for solids in 2008.',
        stages=[('Local density', 'Start with a uniform gas', 'Dirac exchange'),
                ('Density gradient', 'Measure spatial variation', 'magnitude'),
                ('Reduced gradient', 'Use the local Fermi wave vector', 'dimensionless'),
                ('Enhancement', 'Modify local exchange', 'PBE or PBEsol'),
                ('Integration', 'Add all volume elements', 'exchange energy')],
        rows=[(140, [('pbe-gradient', 'REDUCED GRADIENT', 'The local Fermi wave vector sets the length scale.', 1),
                     ('pbe-energy', 'EXCHANGE ENERGY', 'For an unpolarized density, a factor of one recovers local exchange.', 1)]),
              (226, [('pbe-factor', 'THE PBE ENHANCEMENT FACTOR', 'Both versions start at one and approach 1.804 as the gradient grows.', 1.22),
                     ('pbe-curvature', 'NEAR A UNIFORM DENSITY', 'The smaller coefficient in PBEsol makes the curve bend more gently.', 1)])],
        topics=['Uniform electron gas', 'Gradient expansion', 'Linear response', 'Solids and surfaces'],
        alt='PBE (1996) and PBEsol (2008). The reduced gradient measures how rapidly the density varies. Both exchange factors start at one and approach 1.804, but PBEsol rises more slowly near zero.',
    ),
    dict(
        slug='dm21', number='03', category='2021   ·   MACHINE LEARNING AND EXACT CONDITIONS', meta='03 / 03  ·  DM21',
        title='Can a neural functional learn a straight line?', url=ATLAS + '#ml-dm21',
        subtitle='Consider an ensemble with equal chances of finding a proton or a neutral hydrogen atom. Its mean energy is −0.25 hartree.',
        credit='James Kirkpatrick and colleagues trained DM21 on molecular data and fractional charges and spins (Science, 2021). The equations below give exact targets.',
        stages=[('Proton', 'No electrons', 'zero energy'),
                ('Fractional charge', 'Vary the weight of neutral H', 'linear in occupation'),
                ('Hydrogen', 'One electron', 'two degenerate spin states'),
                ('Fractional spin', 'Redistribute the spin weights', 'constant energy'),
                ('Neural functional', 'Test both conditions', 'compare with the plane')],
        rows=[(140, [('h-linear', 'FRACTIONAL CHARGE', 'Here q is the average spin-up occupation, from zero to one.', 1.22),
                     ('h-spin', 'FRACTIONAL SPIN', 'Mix the two spin states with weights 1 − t and t.', 1)]),
              (148, [('h-plane', 'THE HYDROGEN FLAT PLANE', 'Exact total energy in hartree for a fixed proton. The two arguments are the spin-up and spin-down occupations.', 1)])],
        topics=['Ensembles', 'Piecewise linearity', 'Spin degeneracy', 'Neural exchange and correlation'],
        alt='DM21 (2021) used fractional charge and spin examples in training. For hydrogen with up to one electron, the exact total energy in hartree is minus half the sum of the two spin occupations. These are targets, not DM21 predictions.',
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
    # Each chapter follows the same horizontal sequence.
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
    # Topic list and chapter link
    fy = h - 30
    p += text('TOPICS', x0, fy + 3.5, 10, c['gold'], 'sans', 1.6)
    x = x0 + measure('TOPICS', 10, 'sans', 1.6) + 18
    for i, item in enumerate(spec['topics']):
        if i:
            p += lozenge(round(x + 9, 1), fy, 1.8, c['gold'], .7)
            x += 18
        p += text(item, x, fy + 3.8, 11, c['green'], 'sans', .2)
        x += measure(item, 11, 'sans', .2)
    cta = 'READ THE CHAPTER'
    cw = measure(cta, 10, 'sans', 1.6)
    p += leader(x + 20, x1 - 32 - cw - 14, fy, c['gold'])
    p += text(cta, x1 - 32 - cw, fy + 3.5, 10, c['gold'], 'sans', 1.6)
    p += turn_arrow(x1 - 20, fy, c['gold'])
    return w, h, p


# ---------------------------------------------------------------- foundations figure

FOUNDATIONS_TITLE = 'One electron, three nuclear charges'
FOUNDATIONS_ALT = (
    'Hydrogen, helium ion and doubly ionized lithium each have one electron. '
    'The radial probability peaks at 1/Z bohr. Exact exchange cancels the entire Hartree energy, 5Z/16 hartree. '
    'Local spin-density exchange on the exact density leaves about 0.0445 Z hartree. '
    'The lower curves accumulate Hartree energy and the magnitude of local exchange from the nucleus outwards.'
)


def atom_curves(z):
    """Radial probability, cumulative Hartree and unsigned spin-polarized LSDA exchange, in atomic units."""
    cx = .75 * (6 / math.pi) ** (1/3)
    def shell(r):
        u = z * r
        rho = z**3 / math.pi * math.exp(-2*u)
        radial = 4 * math.pi * r*r * rho
        # Count each electron pair at its larger radius. Q is the charge enclosed by that shell.
        q = 1 - (1 + 2*u + 2*u*u) * math.exp(-2*u)
        return radial, radial * q / r if r else 0, cx * radial * rho**(1/3)

    # Composite Simpson integration. Sample all three ions on the same radial axis.
    dr = .005
    hartree = exchange = 0.
    a = shell(0)
    yield a
    for i in range(1, 601):
        r = 2*i*dr
        b, d = shell(r-dr), shell(r)
        hartree += dr / 3 * (a[1] + 4*b[1] + d[1])
        exchange += dr / 3 * (a[2] + 4*b[2] + d[2])
        if i % 3 == 0:
            yield d[0], hartree, exchange
        a = d


def foundations(c):
    """Three aligned 1s comparisons. Moving markers sample equal radii across all six plots."""
    w, h, x0, x1 = 1200, 668, 40, 1160
    pitch = (x1 - x0) / 3
    cols = [x0 + (i + .5) * pitch for i in range(3)]
    p = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{c["bg"]}" stroke="{c["line"]}"/>'
    p += f'<rect x="7.5" y="7.5" width="{w - 15}" height="{h - 15}" rx="5" fill="none" stroke="{c["line"]}" stroke-width=".8" opacity=".75"/>'
    p += lozenge(x0 + 4, 44, 3.4, c['gold'])
    p += text('ONE-ELECTRON LIMIT   ·   SELF-INTERACTION', x0 + 20, 47, 10, c['muted'], 'sans', 1.5)
    p += text('Exact 1s densities  ·  Atomic units', x1, 47, 11, c['green'], 'sans', .3, 'end')
    p += text(FOUNDATIONS_TITLE, x0 - 1, 100, 38, c['ink'])
    p += text('As the electron cloud contracts, the classical self-repulsion grows. Exact exchange cancels it at every nuclear charge.', x0, 131, 16.5, c['muted'], 'italic')
    p += text('RADIAL PROBABILITY DENSITY', x0, 178, 10, c['gold'], 'sans', 1.8)
    p += text('Radius from 0 to 6 bohr on every plot', x0, 197, 11.5, c['muted'], 'italic')
    p += equation('atom-radial', x1, 181, c, 1.8, anchor='end')

    def curve(cx, baseline, values, scale, color, shade=False):
        points = [(cx-156+312*i/(len(values)-1), baseline-scale*v) for i, v in enumerate(values)]
        d = 'M' + 'L'.join(f'{x:.2f} {y:.2f}' for x,y in points)
        out = ''
        if shade:
            out += f'<path d="{d}V{baseline}H{cx-156:.2f}Z" fill="{color}" opacity=".09"/>'
        out += f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.7" stroke-linejoin="round"/>'
        # Linear interpolation in radius, then retrace the curve.
        coords = points + points[-2::-1]
        out += f'<circle cx="{points[25][0]:.2f}" cy="{points[25][1]:.2f}" r="3.4" fill="{color}">'
        for k, name in enumerate(('cx', 'cy')):
            seq = ';'.join(f'{pt[k]:.2f}' for pt in coords)
            out += f'<animate attributeName="{name}" values="{seq}" dur="18s" begin="-1.125s" repeatCount="indefinite"/>'
        return out + '</circle>'

    ny = 398
    names = ['Hydrogen', 'Helium ion', 'Lithium ion']
    for i, name in enumerate(names):
        cx, z = cols[i], i+1
        prob, hartree, exchange = zip(*atom_curves(z))
        eh = 5*z/16
        ex = .75 * (6/math.pi)**(1/3) * 27*z / (64*math.pi**(1/3))
        for y in (288, 579):
            p += f'<path d="M{cx-156:.2f} {y}h312" stroke="{c["line"]}"/>'
            for j in range(7):
                p += f'<path d="M{cx-156+52*j:.2f} {y}v4" stroke="{c["muted"]}" opacity=".7"/>'
        p += curve(cx, 288, prob, 75/1.65, c['gold'], True)
        p += curve(cx, 579, hartree, 88, c['gold'])
        p += curve(cx, 579, exchange, 88, c['green'])
        radius = ['1 bohr', '1/2 bohr', '1/3 bohr'][i]
        lower = (f'Hartree energy   +{eh:.4f}    ·    LSDA exchange   −{ex:.4f}',
              f'Residual   +{eh-ex:.4f} hartree')
        p += f'<path d="M{cx - 4} 304L{cx} 309L{cx + 4} 304" stroke="{c["gold"]}" stroke-width="1.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
        # Arial on macOS lacks U+207A. Position the ionic charges as separate raised text.
        ion, charge = [('H', ''), ('He', '+'), ('Li', '2+')][i]
        label = f'   ·   Z = {z}'
        iw = measure(ion, 12.5, 'sans')
        sw = measure(charge, 9, 'sans')
        left = cx - (iw + sw + measure(label, 12.5, 'sans')) / 2
        p += text(ion, left, 331, 12.5, c['ink'], 'sans')
        p += text(charge, left+iw, 326, 9, c['ink'], 'sans')
        p += text(label, left+iw+sw, 331, 12.5, c['ink'], 'sans')
        p += text('Most probable radius   ·   ' + radius, cx, 348, 12.5, c['ink'], 'sans', .1, 'middle', .88)
        nw = measure(name, 25)
        p += text(name, cx, ny + 8, 25, c['ink'], 'serif', 0, 'middle')
        p += lozenge(round(cx - nw / 2 - 16, 1), ny, 3.2, c['gold']) + lozenge(round(cx + nw / 2 + 16, 1), ny, 3.2, c['gold'])
        left = x0 if i == 0 else cols[i - 1] + measure(names[i - 1], 25) / 2 + 30
        p += f'<path d="M{left:.1f} {ny}H{cx - nw / 2 - 30:.1f}" stroke="{c["line"]}"/>'
        if i == 2:
            p += f'<path d="M{cx + nw / 2 + 30:.1f} {ny}H{x1}" stroke="{c["line"]}"/>'
        for n, line in enumerate(lower):
            p += text(line, cx, 440 + 17 * n, 12.5, c['ink'], 'sans', .1, 'middle', .88)
        p += f'<path d="M{cx - 4} 477L{cx} 472L{cx + 4} 477" stroke="{c["green"]}" stroke-width="1.1" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

    p += text('CUMULATIVE ENERGY', x0, 617, 10, c['gold'], 'sans', 1.8)
    for x, color, label in [(40, 'gold', 'Hartree'), (116, 'green', 'Magnitude of LSDA exchange')]:
        p += f'<path d="M{x} 636h17" stroke="{c[color]}" stroke-width="1.8"/>'
        p += text(label, x+24, 640, 11.5, c['muted'], 'italic')
    p += equation('atom-exact', 720, 623, c, 1.65)
    p += equation('atom-error', x1, 623, c, 1.65, anchor='end')
    return w, h, p


# ---------------------------------------------------------------- history and Jacob’s ladder

def plate(c, height, category, meta, title, subtitle):
    """Shared double rule and masthead at the same scale as the chapter cards."""
    p = f'<rect x=".5" y=".5" width="1199" height="{height - 1}" rx="10" fill="{c["bg"]}" stroke="{c["line"]}"/>'
    p += f'<rect x="7.5" y="7.5" width="1185" height="{height - 15}" rx="5" fill="none" stroke="{c["line"]}" stroke-width=".8" opacity=".75"/>'
    p += lozenge(44, 44, 3.4, c['gold'])
    p += text(category, 60, 47, 11, c['muted'], 'sans', 1.5)
    p += text(meta, 1160, 47, 12, c['green'], 'sans', .3, 'end')
    p += text(title, 39, 100, 38, c['ink'])
    p += text(subtitle, 40, 132, 17, c['muted'], 'italic')
    return p


# Papers, dates and scope for each entry are listed in data/milestones.md.
MILESTONES = [
    ('1927', 'Thomas–Fermi', 'Kinetic energy from density'),
    ('1930', 'Dirac', 'Local exchange'),
    ('1964', 'Hohenberg–Kohn', 'The ground-state density'),
    ('1965', 'Kohn–Sham', 'An auxiliary orbital system'),
    ('1980', 'Ceperley & Alder', 'Monte Carlo for the electron gas'),
    ('1988', 'B88 & LYP', 'Exchange and correlation models'),
    ('1993–94', 'B3LYP', 'A three-parameter hybrid with LYP'),
    ('1996', 'PBE', 'A GGA built from constraints'),
    ('1999', 'PBE0', 'One quarter exact exchange'),
    ('2001', 'Jacob’s ladder', 'Five levels of information'),
    ('2006', 'B2PLYP', 'A perturbative correlation term'),
    ('2006', 'HSE06', 'Screening the exchange interaction'),
    ('2015', 'SCAN', 'A constrained meta-GGA'),
    ('2020', 'r²SCAN', 'Regularization for numerical stability'),
    ('2021', 'DM21', 'Learning from fractional electrons'),
    ('2025–26', 'Skala', 'Learned nonlocality · preprint'),
]
TIMELINE_ALT = 'Selected milestones in density functional theory. ' + ' '.join(
    f'{year} · {name}. {idea}.' for year, name, idea in MILESTONES)


def timeline(c):
    h = 724
    p = plate(c, h, 'CHRONOLOGY   ·   1927–2026', '16 milestones  ·  read each row from left to right',
              'From the electron gas to learned functionals',
              'How did a theory of the density grow to include orbitals, exact exchange and neural networks?')
    for i, (year, name, idea) in enumerate(MILESTONES):
        row, col = divmod(i, 4)
        y, x = 208 + row * 127, 180 + col * 280
        if not col:
            p += f'<path d="M40 {y}H1160" stroke="{c["line"]}" stroke-width="1.3"/>'
        else:
            p += chevron(x - 140, y, c['gold'], 4.5)
        p += f'<circle cx="{x}" cy="{y}" r="10" fill="{c["bg"]}"/>'
        p += lozenge(x, y, 4.8, c['gold'])
        p += text(year, x, y - 18, 17, c['gold'], 'serif', .9, 'middle')
        p += text(name, x, y + 34, 22, c['ink'], 'serif', 0, 'middle')
        p += text(idea, x, y + 58, fit(idea, 14, 260, 'sans'), c['muted'], 'sans', 0, 'middle')
    p += leader(40, 925, 692, c['gold'])
    p += text('PAPERS AND DATES', 1125, 696, 11, c['gold'], 'sans', 1.6, 'end')
    p += turn_arrow(1140, 692, c['gold'])
    return 1200, h, p


# The examples on each rung use these ingredients. Higher rungs need not use
# all the ingredients below them (PBE0, for example, does not require tau).
RUNGS = [
    ('Local density', 'LDA · PW92 correlation', 'Density at a point', 'rung-rho'),
    ('GGA', 'PBE  ·  PBEsol', 'How rapidly the density varies', 'rung-grad'),
    ('Meta-GGA', 'SCAN  ·  r²SCAN', 'Orbital kinetic energy density', 'rung-tau'),
    ('Hybrid', 'B3LYP  ·  PBE0  ·  HSE06', 'Exact exchange from occupied orbitals', 'rung-exchange'),
    ('Double hybrid or RPA', 'B2PLYP  ·  RPA', 'Virtual orbitals in the correlation energy', 'rung-virtual'),
]
LADDER_ALT = 'Jacob’s ladder groups approximations by the information they use. ' + ' '.join(
    f'{i}. {family}. {ingredient}. {examples}.' for i, (family, examples, ingredient, _) in enumerate(RUNGS, 1))


def ladder(c):
    h = 680
    p = plate(c, h, 'CLASSIFICATION   ·   JACOB’S LADDER', 'John P. Perdew & Karla Schmidt  ·  2001',
              'What information can a functional use?',
              'Start with the density at a point. Each step opens up another way to describe the electrons around it.')
    # A rising left edge, with the ingredient and formula aligned across all five rungs.
    for i, (family, examples, ingredient, eq) in enumerate(RUNGS):
        x, y = 40 + 38*i, 567 - 92*i
        p += (f'<rect x="{x}" y="{y-40}" width="{1160-x}" height="80" rx="5" '
              f'fill="{c["panel"]}" stroke="{c["line"]}"/>')
        p += text(f'0{i+1}', x+27, y+6, 19, c['gold'])
        p += text(family, x+83, y-3, 22, c['ink'])
        p += text(examples, x+83, y+21, 14, c['green'], 'sans', .2)
        p += f'<path d="M510 {y-22}v44M888 {y-22}v44" stroke="{c["line"]}"/>'
        p += text(ingredient, 538, y+5, 16, c['ink'], 'sans')
        p += equation(eq, 1024, y, c, 1.95, 240, 55)
        if i:
            p += f'<path d="M{x-13} {y+52}V{y}h8" stroke="{c["gold"]}" fill="none" opacity=".65"/>'
            p += lozenge(x-13, y, 3.5, c['gold'])
    p += lozenge(45, 643, 3.1, c['gold'])
    p += text('A higher rung gives access to more information. Accuracy still depends on the system and the property.',
              62, 648, 15, c['muted'], 'italic')
    p += text('READ THE CHAPTER', 1125, 647, 11, c['gold'], 'sans', 1.6, 'end')
    p += turn_arrow(1140, 643, c['gold'])
    return 1200, h, p


# ---------------------------------------------------------------- H2 scan

H2_ALT = (
    'Spin-restricted molecular hydrogen in cc-pVTZ at 94 geometries. Energy is measured from two '
    'isolated, spin-polarized H atoms for each method. At 5 angstrom the differences in millihartree '
    'are +81.124 for PBE, +116.343 for PBE0 and −0.006 for singlet full CI. The other panel shows '
    'the full CI electron density on the bond axis, with the two protons marked. Open the figure for data.'
)


def h2_data():
    """Read the committed scan. The artwork build itself needs no quantum chemistry packages."""
    with (ROOT / 'data/h2-energies.csv').open() as f:
        records = list(csv.DictReader(f))
    with (ROOT / 'data/h2-density.csv').open() as f:
        density = csv.reader(f)
        header = next(density)
        if header != ['R_angstrom'] + [f'z_{i/40:.3f}_angstrom' for i in range(129)]:
            raise ValueError('Unexpected axial grid')
        zrows = [list(map(float, row)) for row in density]
    radii = [float(row['R_angstrom']) for row in records]
    if radii != sorted([i/100 for i in range(40, 501, 5)] + [.74]) or radii != [row[0] for row in zrows]:
        raise ValueError('Bond lengths do not match the scan')
    if any(len(row) != 130 or not all(0 <= v <= .8 for v in row[1:]) for row in zrows):
        raise ValueError('Missing or out-of-range density')
    energies = {key: [1000 * float(row[f'{key}_relative_Eh']) for row in records]
                for key in ('FCI', 'PBE', 'PBE0')}
    if not all(-200 <= v <= 150 for series in energies.values() for v in series):
        raise ValueError('Relative energy outside the plotting range')
    return radii, energies, [row[1:] for row in zrows]


def dissociation(c):
    radii, energies, rho = h2_data()
    h = 716
    p = plate(c, h, 'MOLECULAR HYDROGEN   ·   SINGLET', 'PySCF  ·  cc-pVTZ  ·  94 geometries',
              'As the H₂ bond stretches',
              'As the two density peaks move apart, do the energies approach the value for two isolated hydrogen atoms?')
    # Every frame uses a single row of both CSVs, with holds at the ends and near equilibrium.
    forward = [i for i, r in enumerate(radii) for _ in range(13 if r == .74 else 1)]
    order = forward + [forward[-1]] * 16 + forward[-2:0:-1] + [0] * 6
    still = radii.index(2.50)
    duration = len(order) * .095

    def animate(attr, values):
        seq = ';'.join(str(values[i]) for i in order)
        transform = attr == 'transform'
        tag = 'animateTransform type="translate"' if transform else 'animate'
        return (f'<{tag} attributeName="{attr}" calcMode="discrete" values="{seq}" '
                f'dur="{duration:.3f}s" repeatCount="indefinite"/>')

    def series_path(points):
        return 'M' + 'L'.join(f'{x:.2f},{y:.2f}' for x, y in points)

    def guide(x1, x2, y, strong=False):
        return (f'<path d="M{x1} {y:.2f}H{x2}" stroke="{c["muted" if strong else "line"]}" '
                f'stroke-width="1" opacity="{.85 if strong else .72}"/>')

    def tick(label, x, y, anchor='middle'):
        return text(label, x, y, 13.5, c['muted'], 'sans', 0, anchor)

    def signed(v):
        return f'{v:+.3f}'.replace('-', '−')

    # Display only the row of outlined numerals associated with the current geometry.
    def readout(key, x, labels, color, moving):
        if not moving:
            return text(labels[still], x, 630, 23, color, 'serif', .25, 'middle')
        clip = f'clip-{key}'
        out = f'<clipPath id="{clip}"><rect x="{x-110}" y="601" width="220" height="38"/></clipPath>'
        out += f'<g clip-path="url(#{clip})"><g transform="translate(0 {-still*42})">'
        out += animate('transform', [f'0 {-i*42}' for i in range(len(radii))])
        out += ''.join(text(s, x, 630+i*42, 23, color, 'serif', .25, 'middle') for i, s in enumerate(labels))
        return out + '</g></g>'

    # Two fixed axes. The left-hand zero is method-specific. Right: density at (0,0,z).
    left, right, top, bottom = 97, 643, 226, 506
    mid, half = 958, 192
    def energy_x(r):
        return left + (right-left)*(r-.4)/4.6

    def energy_y(e):
        return bottom - (e+200)*.8

    colors = {'FCI': c['ink'], 'PBE': c['green'], 'PBE0': c['gold']}
    dashes = {'FCI': 'none', 'PBE': '7 4', 'PBE0': '2 4'}
    p += text('RELATIVE ENERGY   /   mEh', 40, 183, 12, c['muted'], 'sans', 1.6)
    p += text('FCI DENSITY ON THE BOND AXIS   /   electrons per bohr³', 736, 183, 12, c['muted'], 'sans', .95)
    p += f'<path d="M690 166V548" stroke="{c["line"]}"/>'
    for x, key in zip([340, 433, 535], energies):
        p += f'<path d="M{x} 178h32" stroke="{colors[key]}" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="{dashes[key]}"/>'
        p += text(key, x+43, 183, 14, colors[key], 'sans')
    for e in range(-200, 151, 50):
        y = energy_y(e)
        p += guide(left, right, y, e == 0)
        p += tick(str(e).replace('-', '−'), left-12, y+5, 'end')
    for r in [.4, 1, 2, 3, 4, 5]:
        p += tick(str(r), energy_x(r), bottom+22)
    p += tick('Bond length R  (Å)', (left+right)/2, bottom+46)
    for j in range(5):
        y = bottom - j*70
        p += guide(mid-half, mid+half, y, j == 0)
        p += tick(f'{j/5:.1f}', mid-half-11, y+5, 'end')
    for z in range(-3, 4):
        p += tick(str(z).replace('-', '−'), mid+60*z, bottom+22)
    p += tick('Position z from the midpoint  (Å)', mid, bottom+46)
    p += f'<path d="M{mid} {top}V{bottom}" stroke="{c["line"]}" stroke-dasharray="3 5"/>'
    xs = [f'{energy_x(r):.2f}' for r in radii]
    for key, es in energies.items():
        path = series_path((energy_x(r), energy_y(e)) for r,e in zip(radii, es))
        p += (f'<path d="{path}" fill="none" stroke="{colors[key]}" stroke-width="2.6" '
              f'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{dashes[key]}"/>')

    # One quantitative readout per column. Distinct stroke patterns also separate overlapping curves.
    p += f'<rect x="40" y="575" width="1120" height="76" rx="5" fill="{c["panel"]}" stroke="{c["line"]}"/>'
    values = [('R', 'BOND LENGTH   /   Å', [f'{r:.2f}' for r in radii], c['ink'])]
    values += [(k, f'{k}   /   mEh', [signed(e) for e in es], colors[k]) for k,es in energies.items()]
    for i, (_, label, _, _) in enumerate(values):
        if i:
            p += f'<path d="M{40+i*280} 586v54" stroke="{c["line"]}"/>'
        p += text(label, 180+i*280, 598, 11, c['muted'], 'sans', 1.5, 'middle')
    p += lozenge(46, 679, 4, c['gold'])
    p += text('Proton positions', 60, 684, 14, c['muted'], 'italic')
    p += text('Each method uses its own zero at twice the isolated H energy.', 258, 684, 14, c['muted'], 'italic')
    p += text('DATA AND METHODS', 1125, 684, 11, c['gold'], 'sans', 1.6, 'end')
    p += turn_arrow(1140, 680, c['gold'])

    # Reflection about the midpoint is checked numerically in compute-h2.py.
    halves = ['M' + 'L'.join(f'{i*1.5:g},{bottom-350*v:.2f}' for i,v in enumerate(row)) for row in rho]
    p += '<style>.still{display:none}@media (prefers-reduced-motion:reduce){.moving{display:none}.still{display:inline}}</style>'
    for moving in (False, True):
        def motion(attr, vals):
            return animate(attr, vals) if moving else ''
        kind = 'moving' if moving else 'still'
        p += f'<g class="{kind}">'
        p += (f'<g transform="translate({xs[still]} 0)">' + motion('transform', [x+' 0' for x in xs])
              + f'<path d="M0 {top}V{bottom}" stroke="{c["muted"]}" stroke-dasharray="3 4"/>')
        for key, es in energies.items():
            ys = [f'{energy_y(e):.2f}' for e in es]
            p += (f'<circle cy="{ys[still]}" r="4.8" fill="{colors[key]}" stroke="{c["bg"]}" stroke-width="1.4">'
                  + motion('cy', ys) + '</circle>')
        p += '</g>'
        p += (f'<g transform="translate({mid} 0)"><path id="density-{kind}" d="{halves[still]}" '
              f'stroke="{c["ink"]}" stroke-width="2.3" stroke-linejoin="round" fill="none">'
              + motion('d', halves) + f'</path><use href="#density-{kind}" transform="scale(-1 1)"/></g>')
        for sign in (-1, 1):
            positions = [f'{mid + sign*30*r:.2f} 0' for r in radii]
            p += f'<g transform="translate({positions[still]})">' + motion('transform', positions)
            p += f'<path d="M0 {top}V{bottom}" stroke="{c["gold"]}" stroke-dasharray="2 5" opacity=".8"/>'
            p += lozenge(0, bottom, 5.4, c['gold']) + '</g>'
        for i, (key, _, labels, color) in enumerate(values):
            p += readout(key, 180+i*280, labels, color, moving)
        p += '</g>'
    return 1200, h, p


# ---------------------------------------------------------------- public project directory

DIRECTORY = f'https://{USER.lower()}.github.io/{USER}/'
PROJECT_COUNT = (ROOT / 'docs' / 'index.html').read_text(encoding='utf-8').count('<article ')
PROJECTS_ALT = project_banner.alt_text(PROJECT_COUNT)


def projects_template():
    """The header plate struck in gold: same double rule, grain and lettering, with the green kept for the ink.
    Word and digit outlines are stored once so scheduled updates need no fonts."""
    w, h = 1200, 236
    kicker_y, title_y, mid_y = 50, 140, 133
    high, mid, low, edge, ink, muted, leaf, dust = project_banner.THEMES['light']
    data = base64.b64encode(GRAIN.read_bytes()).decode()
    parts = [
        f'<defs><linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{mid}"/>'
        f'<stop offset=".36" stop-color="{high}"/><stop offset="1" stop-color="{low}"/></linearGradient>'
        f'<radialGradient id="fade"><stop offset=".3" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="grain" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
        f'<image href="data:image/png;base64,{data}" x="40" y="-134" width="1120" height="522"/></mask>'
        f'<mask id="fademask" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
        f'<ellipse cx="600" cy="{mid_y}" rx="590" ry="165" fill="url(#fade)"/></mask></defs>',
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="url(#gold)" stroke="{edge}"/>',
        f'<g mask="url(#fademask)"><rect x="8" y="8" width="{w - 16}" height="{h - 16}" rx="5" fill="{dust}" opacity=".62" mask="url(#grain)"/></g>',
        f'<rect x="7.5" y="7.5" width="{w - 15}" height="{h - 15}" rx="5" fill="none" stroke="{ink}" stroke-width=".8" opacity=".42"/>',
    ]
    kicker = 'PROJECT DIRECTORY   ·   CHEMISTRY   ·   TOOLS   ·   SCIENCE   ·   CAMPUS'
    kw = measure(kicker, 11, 'sans', 2.4)
    parts.append(text(kicker, 600, kicker_y + 4, 11, muted, 'sans', 2.4, 'middle'))
    parts.append(f'<path d="M150 {kicker_y}H{600 - kw / 2 - 26:.1f}M{600 + kw / 2 + 26:.1f} {kicker_y}H1050" stroke="{ink}" opacity=".34"/>')
    parts.extend(lozenge(600 + side * (kw / 2 + 16), kicker_y, 2.6, ink) for side in (-1, 1))

    # Three orbitals around a star, in the hairline weight of the plate.
    parts.append(f'<g transform="translate(186 {mid_y + 5})">')
    for angle in (-35, 35, 90):
        parts.append(f'<ellipse rx="58" ry="20" transform="rotate({angle})" stroke="{ink}" stroke-opacity=".62" stroke-width="1.1" fill="none"/>')
    for angle, phase in ((-35, 0), (35, 175), (90, 20)):
        x, y = 58 * math.cos(math.radians(phase)), 20 * math.sin(math.radians(phase))
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{ink}" transform="rotate({angle})"/>')
    parts.append(f'<path d="M0 -14.5 4.3 -5 14.5 -4 6.7 2.8 9 12.8 0 7.5 -9 12.8 -6.7 2.8 -14.5 -4 -4.3 -5Z" fill="{ink}"/></g>')

    words = [('explore', 'Explore '), ('project', ' project'), ('plural', 's')]
    words.extend((f'digit-{d}', str(d)) for d in range(10))
    pieces = ''.join(
        f'<g id="{key}" data-width="{measure(word, 60):.4f}">{text(word, 0, 0, 60, ink)}</g>'
        for key, word in words
    )
    parts.extend([
        f'<defs>{pieces}</defs>',
        f'<g id="project-heading" transform="translate(600 {title_y})" data-max-width="600"/>',
        text('Find a project you like and give it a star.', 600, 184, 23, muted, 'italic', 0, 'middle'),
    ])

    label = 'BROWSE ALL'
    lw = measure(label, 14, 'sans', 2.2)
    bw, bh, cx, cy = 212, 52, 1014, mid_y + 5
    x0 = cx - (lw + 16 + 19) / 2
    parts.extend([
        f'<rect x="{cx - bw / 2}" y="{cy - bh / 2}" width="{bw}" height="{bh}" rx="{bh / 2}" fill="{ink}"/>',
        f'<rect x="{cx - bw / 2 + 4}" y="{cy - bh / 2 + 4}" width="{bw - 8}" height="{bh - 8}" rx="{bh / 2 - 4}" fill="none" stroke="{leaf}" stroke-width=".8" opacity=".6"/>',
        text(label, x0, cy + 5, 14, leaf, 'sans', 2.2),
        turn_arrow(round(x0 + lw + 16, 1), cy, leaf),
    ])
    return svg(w, h, 'Project directory', ''.join(parts))


# ---------------------------------------------------------------- write files

project_banner.TEMPLATE.write_text(projects_template(), encoding='utf-8')
for theme, c in PALETTES.items():
    (ASSETS / f'projects-{theme}.svg').write_text(project_banner.render(PROJECT_COUNT, theme), encoding='utf-8')
    for slug, draw, title, alt in [
        ('timeline', timeline, 'A history of density functional theory', TIMELINE_ALT),
        ('ladder', ladder, 'Jacob’s ladder', LADDER_ALT),
        ('h2', dissociation, 'The dissociation of H₂', H2_ALT),
    ]:
        w, h, p = draw(c)
        (ASSETS / f'{slug}-{theme}.svg').write_text(svg(w, h, title, p, alt))
    w, h, p = header(c)
    (ASSETS / f'header-{theme}.svg').write_text(svg(w, h, 'Jiasheng Fu', p,
        HEADER_ALT))
    w, h, p = foundations(c)
    (ASSETS / f'foundations-{theme}.svg').write_text(svg(w, h, FOUNDATIONS_TITLE, p, FOUNDATIONS_ALT))
    for spec in PIPELINES:
        w, h, p = pipeline_card(c, spec)
        (ASSETS / f'pipeline-{spec["slug"]}-{theme}.svg').write_text(svg(w, h, spec['title'], p, spec['alt']))


def picture(slug, alt, width='100%'):
    return f'''<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/{slug}-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/{slug}-light.svg">
  <img alt="{html.escape(alt, quote=True)}" src="./assets/{slug}-light.svg" width="{width}">
</picture>'''


README_PATH = ROOT / 'README.md'
_old = README_PATH.read_text() if README_PATH.exists() else ''
_m = re.search(r'<!-- focus:start -->.*?<!-- focus:end -->', _old, re.S)
FOCUS = _m.group(0) if _m else '<!-- focus:start -->\n<!-- focus:end -->'  # kept as-is; refreshed by update-focus.py

# Each card sits in a <p> so that Markdown treats it as one HTML block; a line that begins with <a> is
# parsed as a paragraph, which empties the <picture> and breaks both the link and the dark variant.
cards = '\n\n'.join(f'<p><a href="{s["url"]}">{picture("pipeline-" + s["slug"], s["alt"])}</a></p>' for s in PIPELINES)

readme = f'''<!-- Static artwork is kept in this repository. Contribution artwork is refreshed every two hours by GitHub Actions. -->
<p align="center"><a href="{ATLAS}">{picture('header', HEADER_ALT)}</a></p>

<p align="center"><a href="{DIRECTORY}">{picture('projects', PROJECTS_ALT)}</a></p>

<p align="center">
  <a href="{DIRECTORY}?topic=chemistry">Chemistry &amp; materials</a> &nbsp;·&nbsp;
  <a href="{DIRECTORY}?topic=tools">Developer tools</a> &nbsp;·&nbsp;
  <a href="{DIRECTORY}?topic=science">Math &amp; science</a> &nbsp;·&nbsp;
  <a href="{DIRECTORY}?topic=campus">Campus &amp; play</a>
</p>

## The history of the exchange–correlation functional

<sub>Explore the <a href="{ATLAS}">E<sub>xc</sub> Atlas</a> (1927–2026) in six languages. Open the timeline for the papers or choose one of the three chapters below. · <a href="{REPO}">GitHub ↗</a></sub>

<p><a href="{PROFILE}/data/milestones.md">{picture('timeline', TIMELINE_ALT)}</a></p>

{cards}

## Jacob’s ladder

<sub>Read from the bottom up. The five rungs group approximations by their ingredients. Machine learning can enter at several levels. · <a href="https://doi.org/10.1063/1.1390175">Perdew &amp; Schmidt (2001)</a></sub>

<p><a href="{ATLAS}#ladder">{picture('ladder', LADDER_ALT)}</a></p>

## Why does a single electron repel itself?

<sub>Hydrogen has no electron pair. Yet its density appears twice in the Hartree integral. The gap between the two plateaus in each lower plot shows how much self-interaction remains with exchange in the local spin-density approximation (LSDA).</sub>

<p><a href="{ATLAS}&amp;view=lab&amp;lab=atom&amp;p=1#hydrogen">{picture('foundations', FOUNDATIONS_ALT)}</a></p>

## What happens when H₂ comes apart?

At each bond length, the left panel compares the energy of H₂ with two isolated hydrogen atoms. The right panel shows the electron density along the bond. Full configuration interaction (FCI) gives a reference within the cc-pVTZ basis used throughout.

<p><a href="{PROFILE}/data/README.md">{picture('h2', H2_ALT)}</a></p>

At 5 Å, the FCI curve is close to zero. The spin-restricted PBE and PBE0 curves remain above it. The [fractional-spin condition]({ATLAS}#frac) explains why this matters. A separated atom can have one electron on average and still have the wrong energy.

<sub>94 calculated geometries · <a href="{PROFILE}/data/README.md">Methods and checks</a> · <a href="{PROFILE}/data/h2-energies.csv">Energies</a> · <a href="{PROFILE}/data/h2-density.csv">Density profiles</a> · <a href="{PROFILE}/scripts/compute-h2.py">Reproduce the scan</a></sub>

## Three experiments to try

What draws me to density functional theory is how much a simple example can tell us about an approximation. These are three places where a small change in the input makes the physics visible.

- **[Turn up the nuclear charge]({ATLAS}&view=lab&lab=atom&p=1#hydrogen).** Go from hydrogen to He⁺. The most probable radius halves and the exchange error doubles. Both calculations use the exact 1s density, so the difference comes from the exchange approximation alone.
- **[Flatten the density]({ATLAS}&view=lab&lab=enhance&p=1.5#pbe).** Move the reduced gradient to zero. PBE and PBEsol agree there. Move it slightly to the right and watch how the choice of a single coefficient changes the curvature.
- **[Compare two hybrids]({ATLAS}&view=compare&pair=pbe0,hse#hse).** PBE0 and HSE06 both quote 25% exact exchange. Follow two electrons farther apart and the distinction becomes clear. HSE06 limits that fraction to the short-range part of the interaction.

<sub><a href="{ATLAS}&amp;view=library">Original papers</a> · <a href="{ATLAS}&amp;view=index">All topics</a> · <a href="{ATLAS}&amp;view=lab">Interactive labs</a> · <a href="{REPO}">exc-functional-history</a></sub>

## What I hope to see

The two points on the PBE card have the same density but different surroundings. [Skala]({ATLAS}#ml-skala) takes this question further. In their [2025 preprint, revised in 2026](https://arxiv.org/abs/2506.14665), Luise and colleagues let a neural network learn which information from farther away matters for exchange and correlation.

I’d like to follow both the [energy and the electron density]({ATLAS}#ml-diff) as a hydrogen molecule comes apart. Can a learned functional recover the energy of two isolated atoms and put one electron on each, even when the calculation treats both spins equally?

## Ledger

{picture('ledger', 'Contributions over the past year, projects in the directory, and monthly activity. Refreshed every two hours.')}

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

<p align="center"><a href="https://github.com/{USER}/{USER}#start-of-content" title="Open the repository and select Star at the top right"><img src=".github/star.svg" width="234" height="36" alt="Star this profile repo · {USER}"></a></p>

{picture('snake', 'Animated snake moving through the cells of a year of GitHub contributions.')}

<p align="center"><sub><a href="https://github.com/{USER}?tab=repositories">All repositories ↗</a> &nbsp; · &nbsp; Contribution animation by <a href="https://github.com/Platane/snk">Platane/snk</a></sub></p>
'''
README_PATH.write_text(readme)
print('Built the header, timeline, three chapters, ladder, one-electron and H2 figures, and profile README.')
