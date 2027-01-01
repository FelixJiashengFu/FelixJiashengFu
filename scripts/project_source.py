"""Fetch only the public account inventory, with one shared exclusion policy."""
import json
import os
import re
import time
import urllib.request
from urllib.error import URLError

OWNER = 'FelixJiashengFu'
OWNER_ID = 173298303
# IDs follow renames. Also exclude case-insensitive names if a project is recreated.
EXCLUDED = {
    1502654151: 'block2-report',
    1513241161: 'chengdu-canada-metal-research',
    1516888268: 'pstack-adapters',
}


def belongs_to_owner(repo):
    owner = repo.get('owner') or {}
    return owner.get('id') == OWNER_ID and owner.get('login', '').casefold() == OWNER.casefold()


def eligible(repo):
    return (belongs_to_owner(repo) and repo.get('private') is False
            and repo.get('visibility') == 'public'
            and type(repo.get('id')) is int and repo['id'] not in EXCLUDED
            and bool(re.fullmatch(r'[A-Za-z0-9_.-]+', repo.get('name') or ''))
            and repo['name'].casefold() not in EXCLUDED.values())


def github(path):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': OWNER + '-directory'}
    if token := os.environ.get('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request('https://api.github.com' + path, headers=headers)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def public_inventory(fetch=github):
    """Require a complete listing before replacing any previously published files."""
    user = fetch(f'/users/{OWNER}')
    if user['id'] != OWNER_ID or user['login'].casefold() != OWNER.casefold():
        raise ValueError('Unexpected account')
    expected = user['public_repos']
    if type(expected) is not int or expected < 1:
        raise ValueError('Missing public repository count')
    repos = []
    for page in range(1, (expected + 99) // 100 + 1):
        batch = fetch(f'/users/{OWNER}/repos?type=owner&sort=full_name&direction=asc&per_page=100&page={page}')
        if not isinstance(batch, list) or not all(
            belongs_to_owner(r) and r.get('visibility') == 'public' and r.get('private') is False
            for r in batch
        ):
            raise ValueError('Unexpected repository visibility or owner')
        repos.extend(batch)
    if (len(repos) != expected or len({r['id'] for r in repos}) != expected
            or len({r['name'].casefold() for r in repos}) != expected):
        raise ValueError('Incomplete or changing repository inventory. Try again later.')
    return repos
