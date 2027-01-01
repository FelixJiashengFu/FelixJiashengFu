import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from project_topics import classify, summary


class ProjectTopicsTest(unittest.TestCase):
    def test_classify_from_different_fields(self):
        cases = [
            ({'name': 'NMRPeak'}, 'chemistry'),
            ({'name': 'web-tool', 'topics': ['materials-science']}, 'chemistry'),
            ({'description': '晶体材料的光谱分析'}, 'chemistry'),
            ({'description': 'Density functional theory explorer'}, 'chemistry'),
            ({'topics': ['statistical-mechanics', 'physics']}, 'science'),
            ({'name': 'PDE-visualization', 'description': '11 chemistry examples'}, 'science'),
            ({'description': 'Hamiltonian PDEs'}, 'science'),
            ({'name': 'LinearAlgebra'}, 'science'),
            ({'description': '互动几何课程'}, 'science'),
            ({'name': 'cities', 'topics': ['digital-twin']}, 'campus'),
            ({'description': '多伦多大学校园漫游'}, 'campus'),
            ({'name': 'pool', 'topics': ['browser-game']}, 'campus'),
            ({'description': '用于排版的编辑器插件'}, 'tools'),
            ({'topics': None, 'name': 'experimental', 'fork': True}, 'tools'),
            ({'description': None, 'language': None}, 'tools'),
        ]
        for repo, expected in cases:
            with self.subTest(repo=repo):
                self.assertEqual(classify(repo), expected)

    def test_lookalike_substrings_do_not_trigger_categories(self):
        for name in ['schema', 'endgame', 'aftermath', 'biography', 'pixel-artifacts']:
            with self.subTest(name=name):
                self.assertEqual(classify({'name': name}), 'tools')

    def test_explicit_topic_beats_inference(self):
        for category in ('chemistry', 'science', 'campus', 'tools'):
            repo = {'name': 'math-study', 'topics': ['geometry', 'directory-' + category]}
            self.assertEqual(classify(repo), category)

    def test_bilingual_description(self):
        for desc in ['物理实验 · Physics experiments', 'Physics experiments | 物理实验',
                     '物理实验。Physics experiments']:
            zh, en = summary({'description': desc}, 'science')
            self.assertEqual(zh.rstrip('。'), '物理实验')
            self.assertEqual(en, 'Physics experiments')

    def test_plain_text_and_missing_language(self):
        repo = {'description': '<b>Tools</b> for editors · 中文 / English.', 'language': 'Rust'}
        self.assertEqual(summary(repo, 'tools'), ('开发与效率 · Rust', 'Tools for editors'))
        self.assertEqual(summary({'description': None}, 'campus'), ('校园与体验', 'Campus & play'))
        self.assertEqual(summary({'description': '化学实验'}, 'chemistry'),
                         ('化学实验', 'Chemistry & materials'))

    def test_summary_is_bounded(self):
        repo = {'description': '图解' * 60 + ' | ' + 'long description ' * 20}
        zh, en = summary(repo, 'science')
        self.assertLessEqual(len(zh), 42)
        self.assertLessEqual(len(en), 84)
        self.assertTrue(zh.endswith('…') and en.endswith('…'))


if __name__ == '__main__':
    unittest.main()
