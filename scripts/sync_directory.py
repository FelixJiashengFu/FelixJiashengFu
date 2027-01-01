"""Regenerate all directory surfaces from a single verified public inventory."""
import json
import re
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

import project_banner
from project_source import OWNER, eligible, public_inventory
from project_topics import classify, summary

ROOT = Path(__file__).resolve().parents[1]
# Background, accent, corner radius, symbol in scripts/directory.html.
STYLES = {
    'chemistry': [('#1c3a2f', '#e5c082', 7, 1), ('#173c58', '#80fff8', 9, 7), ('#17585c', '#b0f4cf', 9, 10)],
    'tools': [('#2948c3', '#b9dcff', 10, 2), ('#302a63', '#d8c9ff', 9, 15), ('#16365b', '#a8d6ff', 10, 8)],
    'science': [('#204dc5', '#d1e5ff', 18, 4), ('#284781', '#e4dbac', 8, 9), ('#153849', '#8debdf', 18, 12)],
    'campus': [('#132e53', '#9cd5ff', 9, 5), ('#124840', '#9ddacf', 10, 5), ('#302d53', '#ffb586', 8, 24)],
}


def website(repo, custom):
    name = repo['name']
    if not repo.get('has_pages') or name.lower() == OWNER.lower():
        return ''
    domain = f'https://{OWNER.lower()}.github.io/'
    default = domain if name.lower() == OWNER.lower() + '.github.io' else domain + name + '/'
    url = custom.get('site', default)
    if urlsplit(url).scheme != 'https' or not urlsplit(url).hostname:
        raise ValueError('Expected a secure site URL')
    return url


def labels(zh, en):
    return f'<span lang="zh-CN">{escape(zh)}</span><span lang="en">{escape(en)}</span>'


def card(repo, custom, category, url):
    name = escape(repo['name'])
    fork = repo['fork']
    palettes = STYLES[category]
    bg, accent, radius, icon = custom.get('style', palettes[repo['id'] % len(palettes)])
    if (not all(re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in (bg, accent))
            or not isinstance(radius, (int, float)) or not 0 <= radius <= 30
            or type(icon) is not int or not 1 <= icon <= 28):
        raise ValueError('Invalid card style')
    zh, en = summary(repo, category)
    description = labels(custom.get('zh') or zh, custom.get('en') or en)
    badge = '<em>Fork</em>' if fork else ''
    star = labels('给这个 Fork 点星', 'Star this fork') if fork else labels('在 GitHub 点星', 'Star on GitHub')
    suffix = f'<span class="sr"> · {name}</span>'
    link = ''
    if url:
        link = (f'\n      <a class="web" href="{escape(url)}" target="_blank" rel="noopener noreferrer">'
                f'{labels("打开网站", "Website")} <span aria-hidden="true">↗</span>{suffix}</a>')
    return f'''  <article data-cat="{category}" data-fork="{int(fork)}" id="repo-{repo['id']}">
    <h2>{name}{badge}</h2>
    <p>{description}</p>
    <div class="actions">
      <a class="cta" href="https://github.com/{OWNER}/{name}#start-of-content" target="_blank" rel="noopener noreferrer" style="--base:{bg};--highlight:{accent};--radius:{radius}px">
        <svg width="20" height="20" aria-hidden="true"><use href="#star"/></svg>
        {star}{suffix}
        <svg class="detail" width="20" height="20" aria-hidden="true"><use href="#mark{icon}"/></svg>
      </a>{link}
    </div>
  </article>'''


def build_index(repos, overrides, template):
    """List new projects newest first, keeping the original curated order intact."""
    by_id = {str(r['id']): r for r in repos if eligible(r)}
    if not by_id:
        raise ValueError('Refusing to replace the directory with an empty list')
    new = sorted(by_id.keys() - overrides.keys(),
                 key=lambda k: (by_id[k].get('created_at') or '', int(k)), reverse=True)
    order = new + [key for key in overrides if key in by_id]
    categories = Counter()
    cards, websites = [], 0
    for key in order:
        repo, custom = by_id[key], overrides.get(key, {})
        category = custom.get('category') or classify(repo)
        url = website(repo, custom)
        categories[category] += 1
        websites += bool(url)
        cards.append(card(repo, custom, category, url))
    count = len(cards)
    rendered = (template.replace('{{COUNT}}', str(count)).replace('{{WEBSITES}}', str(websites))
                .replace('{{CARDS}}', '\n'.join(cards)))
    if rendered.count('<article ') != count or rendered.count('class="cta"') != count:
        raise ValueError('Directory template did not render all cards')
    return rendered, count, websites, categories


def replace_one(text, pattern, replacement):
    result, changes = re.subn(pattern, lambda _: replacement, text)
    if changes != 1:
        raise ValueError('Expected one count marker: ' + pattern)
    return result


def update_ledger(svg, count):
    svg = replace_one(svg, r'\d+ projects in the directory', f'{count} projects in the directory')
    return replace_one(svg, r'(?<=id="directory-count">)\d+(?=</text>)', str(count))


def generate(repos, root=ROOT):
    def read(path):
        return (root / path).read_text(encoding='utf-8')

    index, count, websites, categories = build_index(
        repos, json.loads(read('data/project-overrides.json')), read('scripts/directory.html'))
    files = {
        'docs/index.html': index,
        'README.md': replace_one(read('README.md'), r'(?<=alt=")Explore \d+ projects?\.[^"]*(?=" src="\./assets/projects-light\.svg")',
                                 escape(project_banner.alt_text(count))),
    }
    for theme in ('light', 'dark'):
        files[f'assets/projects-{theme}.svg'] = project_banner.render(count, theme)
        ledger = f'assets/ledger-{theme}.svg'
        files[ledger] = update_ledger(read(ledger), count)
    for path, content in files.items():
        if path.endswith('.svg'):
            ET.fromstring(content)
    print(f'{count} projects, {websites} websites. Categories: {dict(categories)}')
    return files


def main():
    files = generate(public_inventory())
    for path, content in files.items():
        target = ROOT / path
        if target.read_text(encoding='utf-8') != content:
            target.write_bytes(content.encode('utf-8'))
            print('Updated', path)


if __name__ == '__main__':
    main()
