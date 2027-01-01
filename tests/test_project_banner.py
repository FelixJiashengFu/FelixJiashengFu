import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from project_banner import alt_text, render


class ProjectBannerTest(unittest.TestCase):
    def test_title_visible_digits_and_alt_text_stay_in_sync(self):
        for count in [0, 1, 75, 76, 100, 1000, 23456789]:
            for theme in ['light', 'dark']:
                with self.subTest(count=count, theme=theme):
                    root = ET.fromstring(render(count, theme))
                    title = f'Explore {count} ' + ('project' if count == 1 else 'projects')
                    self.assertEqual(root.find('{*}title').text, title)
                    self.assertEqual(root.find('{*}desc').text, alt_text(count))
                    self.assertTrue(alt_text(count).startswith(title + '.'))
                    line = root.find(".//*[@id='project-count']")
                    pieces = [node.attrib['href'][1:] for node in line]
                    expected = ['explore', *(f'digit-{d}' for d in str(count)), 'project']
                    self.assertEqual(pieces, expected + (['plural'] if count != 1 else []))
                    ids = {node.attrib['id'] for node in root.iter() if 'id' in node.attrib}
                    self.assertTrue(all(use.attrib['href'][1:] in ids for use in root.iterfind('.//{*}use')))
                    self.assertEqual('transform' in line.attrib, count == 23456789)

    def test_reject_invalid_input(self):
        for count in [-1, 1.5, True]:
            with self.assertRaises(ValueError):
                render(count, 'light')
        with self.assertRaises(ValueError):
            render(100, 'unknown')


if __name__ == '__main__':
    unittest.main()
