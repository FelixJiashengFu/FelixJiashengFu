"""Render the profile directory link with the Python standard library.

The artwork builder exports all the title pieces as outlines in one SVG.
Routine updates only need their advance widths, not the original fonts.
"""
from pathlib import Path
from xml.etree import ElementTree as ET


TEMPLATE = Path(__file__).resolve().parents[1] / 'assets' / 'projects-template.svg'
THEMES = {'light': ('#244c3e', '#406858'), 'dark': ('#1f382f', '#476353')}
SVG = '{http://www.w3.org/2000/svg}'
ET.register_namespace('', SVG[1:-1])


def title(count: int) -> str:
    if type(count) is not int or count < 0:
        raise ValueError('Project count must be a non-negative integer')
    return f'Explore {count} project' + ('' if count == 1 else 's')


def alt_text(count: int) -> str:
    return f'{title(count)}. Search the directory by topic and star a project you like on GitHub.'


def render(count: int, theme: str) -> str:
    """Return the complete SVG, scaling long counts before they reach the button."""
    if theme not in THEMES:
        raise ValueError(f'Unknown theme: {theme}')
    source = TEMPLATE.read_text(encoding='utf-8')
    for original, target in zip(THEMES['light'], THEMES[theme]):
        source = source.replace(original, target)
    root = ET.fromstring(source)
    root.find(SVG + 'title').text = title(count)
    root.find(SVG + 'desc').text = alt_text(count)
    heading = root.find(f"{SVG}g[@id='project-heading']")
    widths = {g.attrib['id']: float(g.attrib['data-width']) for g in root.iter(SVG + 'g')
              if 'data-width' in g.attrib}
    ids = ['explore', *(f'digit-{d}' for d in str(count)), 'project']
    if count != 1:
        ids.append('plural')
    width = sum(widths[key] for key in ids)
    available = float(heading.attrib['data-max-width'])
    line = ET.SubElement(heading, SVG + 'g', id='project-count')
    if width > available:
        line.set('transform', f'scale({available / width:.6f})')
    x = 0.0
    for key in ids:
        ET.SubElement(line, SVG + 'use', href=f'#{key}', x=f'{x:.3f}')
        x += widths[key]
    return ET.tostring(root, encoding='unicode')
