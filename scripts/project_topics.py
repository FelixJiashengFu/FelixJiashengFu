"""Local classification and card copy for public projects without curated entries."""

import re


CATEGORIES = {
    'chemistry': ('化学与材料', 'Chemistry & materials'),
    'science': ('数理与学习', 'Math & science'),
    'campus': ('校园与体验', 'Campus & play'),
    'tools': ('开发与效率', 'Developer tools'),
}

# Match entire English tokens, so "game" does not match "endgame" and "chem"
# does not match "schema". Split CamelCase and hyphenated names before scoring.
_WORDS = {
    'chemistry': (
        'chem chemistry chemical compchem cheminformatics electrochemistry biochemistry '
        'molecule molecules molecular materials metallurgy crystals crystal crystallography '
        'organometallic lanthanide lanthanides spectroscopy spectrometry nmr dft mof '
        'atomistic polymer polymers catalyst catalysis electrolyte battery batteries '
        'bio biology bioinformatics protein proteins enzyme calphad dwsim rdkit'
    ),
    'science': (
        'math maths mathematics mathematical physics phys astrophysics mechanics quantum '
        'calculus algebra geometry equations pde pdes thermodynamics tensor tensors '
        'statistics probability topology astronomy neuroscience robotics particle science '
        'course courses coursework lessons lecture lectures study textbook education '
        'tutorials history histpol'
    ),
    'campus': (
        'campus campuses uoft utsc games game gaming videogame arcade puzzle puzzles '
        'billiards webxr vr metaverse tours tour'
    ),
    'tools': (
        'automation cli editor plugin plugins extension extensions debugger dashboard '
        'productivity workflow orchestrator harness ide sdk pdf clipboard screenshot '
        'codex ollama mcp mlx latex preprint'
    ),
}
_PHRASES = {
    'chemistry': (
        '化学', '分子', '材料', '光谱', '质谱', '核磁', '晶体', '晶格', '催化', '电池',
        '金属', '元素周期表', '生物信息', '蛋白质', '聚合物',
        ' mass spectra ', ' density functional ', ' electronic structure ',
    ),
    'science': (
        '数学', '物理', '力学', '微积分', '微分', '方程', '概率', '统计学', '几何',
        '代数', '拓扑', '天文', '课程', '学习资料', '讲义', '教材', '神经科学', '神经机制',
    ),
    'campus': ('校园', '漫游', '游戏', '数字孪生', '虚拟现实', '台球', ' digital twin ', ' pixel art '),
    'tools': ('编程', '插件', '编辑器', '客户端', '开发工具', '工作流', '排版', '截图', '命令行'),
}


def _normalize(text: str) -> str:
    text = re.sub(r'([A-Z])([A-Z][a-z]{2})', r'\1 \2', text)
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    return ' '.join(re.findall('[a-z0-9]+|[一-鿿]+', text.casefold()))


def classify(repo: dict) -> str:
    """Prefer a directory-<category> GitHub topic, then public metadata."""
    topics = sorted(set(t.casefold() for t in repo.get('topics') or []))
    for category in CATEGORIES:
        if 'directory-' + category in topics:
            return category

    scores = dict.fromkeys(CATEGORIES, 0)
    for text, weight in ((repo.get('name'), 5), (' '.join(topics), 4), (repo.get('description'), 2)):
        normalized = _normalize(text or '')
        tokens = set(normalized.split())
        for category in CATEGORIES:
            matches = len(tokens.intersection(_WORDS[category].split()))
            matches += sum(phrase in f' {normalized} ' for phrase in _PHRASES[category])
            scores[category] += weight * min(matches, 3)
    return max(scores, key=scores.get) if any(scores.values()) else 'tools'


_HAN = re.compile('[一-鿿]')
_BREAK = re.compile(r'[|｜·•]|\s+[-–—]\s+|(?<=[。！？])\s*(?=[A-Za-z])|(?<=[.!?])\s+(?=[一-鿿])')


def _short(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text.rfind(' ', limit // 2, limit) if not _HAN.search(text) else -1
    return text[:cut if cut > 0 else limit - 1].rstrip(' ,，.。;；') + '…'


def summary(repo: dict, category: str) -> tuple[str, str]:
    """Extract author-written Chinese and English. The caller escapes both for HTML."""
    text = ' '.join((repo.get('description') or '').split())
    text = re.sub(r'<[^>]*>|https?://\S+', '', text)
    text = re.sub(r'(?i)[（(]?中文\s*/\s*(?:English|EN)\b[）)]?', '', text)
    chinese, english = [], []
    for part in _BREAK.split(text):
        part = part.strip()
        if _HAN.search(part):
            chinese.append(part)
        elif re.search('[A-Za-z]', part) and part.casefold() != (repo.get('name') or '').casefold():
            english.append(part)
    zh, en = CATEGORIES[category]
    if repo.get('language'):
        zh += ' · ' + repo['language']
        en += ' · ' + repo['language']
    return _short(' · '.join(chinese) or zh, 42), _short(' · '.join(english) or en, 84)
