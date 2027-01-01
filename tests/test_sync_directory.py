import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from project_source import EXCLUDED, OWNER, OWNER_ID, eligible, public_inventory
from sync_directory import build_index, generate
from project_topics import CATEGORIES


def item(number, name=None, **extras):
    return dict({
        'name': name or f'repo-{number}', 'id': number, 'owner': {'login': OWNER, 'id': OWNER_ID},
        'visibility': 'public', 'private': False, 'fork': False, 'has_pages': False,
        'description': '测试目录 · Directory test', 'topics': [], 'language': 'Python',
        'created_at': '2026-01-01T00:00:00Z',
    }, **extras)


class InventoryTests(unittest.TestCase):
    def test_paginated_and_verified(self):
        items = [item(n) for n in range(203)]
        paths = []

        def api(path):
            if path == '/users/' + OWNER:
                return {'login': OWNER, 'id': OWNER_ID, 'public_repos': len(items)}
            paths.append(path)
            start = (int(path.split('page=')[-1]) - 1) * 100
            return items[start:start + 100]

        self.assertEqual(public_inventory(api), items)
        self.assertEqual(len(paths), 3)
        self.assertTrue(all(s.startswith('/users/' + OWNER + '/repos?type=owner') for s in paths))

    def test_truncated_or_unexpected_data_is_rejected(self):
        profile = {'login': OWNER, 'id': OWNER_ID, 'public_repos': 2}
        for rows in [[], [item(1)], [item(1), item(1)], [item(1), item(2, 'REPO-1')],
                     [item(1), item(2, private=True)], [item(1), item(2, visibility='internal')],
                     [item(1), item(2, owner={'login': 'other', 'id': 999})]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                public_inventory(lambda path: rows if 'repos?' in path else profile)

    def test_no_exclusions_or_nonpublic_rows_even_with_curated_data(self):
        blocked = [item(i, 'renamed-blocked-' + str(i)) for i in EXCLUDED]
        blocked += [item(10 + n, name.upper()) for n, name in enumerate(EXCLUDED.values())]
        blocked += [item(20, private=True), item(21, visibility='internal'),
                    item(22, visibility=None), item(23, owner={'login': 'someone', 'id': 123})]
        self.assertFalse(any(map(eligible, blocked)))
        html, count, _, _ = build_index(blocked + [item(1)], {str(r['id']): {'zh': 'NEVER'} for r in blocked}, '{{CARDS}}')
        self.assertEqual(count, 1)
        self.assertNotIn('NEVER', html)
        self.assertEqual(html.count('class="cta"'), 1)

    def test_recently_pushed_uses_the_same_exclusions(self):
        spec = importlib.util.spec_from_file_location('focus', ROOT / 'scripts/update-focus.py')
        focus = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(focus)
        def pushed(n, **kw):
            return item(n, size=3, archived=False, pushed_at=str(n), **kw)
        selected = focus.pick([pushed(i) for i in range(1, 5)] +
                              [pushed(i) for i in EXCLUDED] + [pushed(9, private=True)], OWNER)
        self.assertEqual([row['id'] for row in selected], [4, 3, 2, 1])


class DirectoryTests(unittest.TestCase):
    def test_add_remove_rename_and_count_all_surfaces(self):
        original = [item(i) for i in range(1, 76)]
        new = item(76, 'foxtrot', topics=['molecular'], has_pages=True, fork=True)
        for count, inventory in [(75, original), (76, original + [new]),
                                 (75, original + [dict(new, private=True, visibility='private')]),
                                 (74, original[:-1])]:
            files = generate(inventory)
            page = files['docs/index.html']
            self.assertEqual(page.count('<article '), count)
            self.assertIn(f'{count} 个公开项目', page)
            self.assertIn(f'{count} public GitHub projects', page)
            self.assertIn(f'Explore {count} projects.', files['README.md'])
            self.assertEqual('foxtrot' in page, count == 76)
            self.assertIn(f'体验 {int(count == 76)} 个网站', page)
            for theme in ('light', 'dark'):
                banner = ET.fromstring(files[f'assets/projects-{theme}.svg'])
                self.assertEqual(banner.find('{*}title').text, f'Explore {count} projects')
                ledger = ET.fromstring(files[f'assets/ledger-{theme}.svg'])
                self.assertEqual(ledger.find(".//*[@id='directory-count']").text, str(count))
            if count == 76:
                self.assertIn('data-cat="chemistry" data-fork="1" id="repo-76"', page)
                self.assertIn('https://github.com/' + OWNER + '/foxtrot#start-of-content', page)
                self.assertIn('https://felixjiashengfu.github.io/foxtrot/', page)
        self.assertEqual(generate(original), generate(original[::-1]))

    def test_manual_metadata_tracks_id_not_name(self):
        manual = {'12': {'category': 'science', 'zh': '原有简介', 'en': 'Original'}}
        for name in ('old-name', 'new-name'):
            result, *_ = build_index([item(12, name)], manual, '{{CARDS}}')
            self.assertIn('原有简介', result)
            self.assertIn('data-cat="science"', result)
            self.assertIn('/' + name + '#start-of-content', result)
        result, *_ = build_index([item(13, 'old-name')], manual, '{{CARDS}}')
        self.assertNotIn('Original', result)

    def test_html_escaping_and_no_automatic_external_homepages(self):
        new = item(1, 'my-study', description='Study & "demo" <script>x</script>', homepage='https://example.org')
        result, *_ = build_index([new], {}, '{{CARDS}}')
        self.assertNotIn('<script>', result)
        self.assertIn('Study &amp; &quot;demo&quot;', result)
        self.assertNotIn('example.org', result)
        self.assertNotIn('class="web"', result)
        self.assertNotIn('class="web"', build_index([item(2, OWNER, has_pages=True)], {}, '{{CARDS}}')[0])

    def test_current_configuration(self):
        manual = json.loads((ROOT / 'data/project-overrides.json').read_text(encoding='utf-8'))
        self.assertTrue(set(map(int, manual)).isdisjoint(EXCLUDED))
        self.assertTrue(all(x['category'] in CATEGORIES for x in manual.values()))
        sample = [item(int(k)) for k in manual] + [item(200, 'new-game')]
        generated = generate(sample)['docs/index.html']
        self.assertEqual(generated.count('<article '), len(sample))
        self.assertNotIn('{{CARDS}}', generated)
        self.assertNotIn('{{COUNT}}', generated)
        self.assertTrue(all(f'id="{m}"' in generated for m in re.findall(r'<use href="#([^"]+)"', generated)))


if __name__ == '__main__':
    unittest.main()
