"""Read-only release notices for installed MHGURecomp-mods entries."""
import json
from pathlib import Path
import re
import urllib.request

from updater import SecureRedirect, UpdateError

INDEX = 'https://raw.githubusercontent.com/Oddity-git/MHGURecomp-mods/main/README.md'
ALIASES = {'mapassist': 'mapassist-monster-icons-on-the-map',
           'worldsharpnessgauge': 'world-like-sharpness-gauge'}
VERSION = re.compile(r'([rv]?)([0-9]{1,9}(?:\.[0-9]{1,9}){0,3})', re.I)


def key(value):
    return re.sub('[^a-z0-9]', '', value.lower())


def candidates(mods, managed):
    if not mods.is_dir():
        return
    ignored = {spec.nro.casefold() for spec in managed}
    for folder in sorted(mods.iterdir()):
        if not folder.is_dir():
            continue
        plugins = folder / 'romfs/nativeNX/plugins'
        names = [p for p in plugins.glob('*') if p.is_file() and p.suffix.lower() == '.nro']
        if any(p.name.casefold() in ignored for p in names):
            continue
        if not names and not any((folder / sub).is_dir() for sub in ('romfs', 'exefs')):
            continue
        keys = {key(folder.name), *(key(p.stem) for p in names)}
        yield folder, keys | {key(ALIASES[k]) for k in keys if k in ALIASES}


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'MHGU-Mod-Updater/1.0'})
    with urllib.request.build_opener(SecureRedirect()).open(request, timeout=6) as response:
        data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError('Response too large')
    return data.decode('utf-8')


def listings(index):
    for card in index.split('</table>'):
        slug = re.search(r'<h3><a href="mods/([a-z0-9-]+)/README.md"', card)
        link = re.search(r'<b>Download:</b>\s*<a href="https://([^"]+)"', card)
        if not slug or not link:
            continue
        github = re.fullmatch(r'github\.com/([\w-]+/[\w.-]+)(?:/releases(?:/.*)?)?/?', link[1])
        banana = re.fullmatch(r'gamebanana\.com/mods/([0-9]+)/?', link[1])
        if github and '..' not in github[1]:
            yield slug[1], f'https://api.github.com/repos/{github[1]}/releases/latest', f'https://github.com/{github[1]}/releases/latest'
        elif banana:
            yield slug[1], f'https://gamebanana.com/apiv11/Mod/{banana[1]}/ProfilePage', f'https://gamebanana.com/mods/{banana[1]}'


def installed_version(folder, slug):
    def read(name):
        path = folder / name
        if path.is_file() and path.stat().st_size <= 131072:
            return path.read_text(encoding='utf-8-sig', errors='replace')
        return ''
    manifest = json.loads(read('manifest.json') or '{}')
    if isinstance(manifest, dict) and 'version' in manifest:
        return str(manifest['version'])
    if slug == 'world-like-sharpness-gauge':
        match = re.match(r'World\(like\) Sharpness Gauge (r\d+)\b', read('SOURCE.txt'))
        if match:
            return match[1]
    match = re.search(r'(?im)^\d+\. Extract `' + re.escape(slug) + r'-(r\d+)\.zip`', read('README.md'))
    return match[1] if match else ''


def compare(local, latest):
    a, b = VERSION.fullmatch(local), VERSION.fullmatch(latest)
    if not b:
        return 'No published version'
    if not a or (a[1].lower() == 'r') != (b[1].lower() == 'r'):
        return f'Latest {latest} (installed version unverified)'
    def number(m):
        return tuple(map(int, m[2].split('.'))) + (0,) * (3 - m[2].count('.'))
    if number(a) < number(b):
        return f'Update available: {local} -> {latest}'
    return f'Installed {local}, latest {latest}'


def check_directory(mods, managed, log=print):
    errors = (OSError, ValueError, UpdateError, RecursionError)
    try:
        local = list(candidates(Path(mods), managed))
        if not local:
            return
        cards = list(listings(fetch(INDEX)))
        if not cards:
            raise ValueError('Empty directory')
    except errors:
        log('Community directory unavailable. No community mods changed.')
        return
    for slug, api, link in cards:
        matches = [folder for folder, keys in local if key(slug) in keys]
        if len(matches) != 1:
            continue
        try:
            data = json.loads(fetch(api))
            if not isinstance(data, dict):
                raise ValueError('Invalid release')
            latest = data.get('_sVersion' if 'gamebanana.com/' in api else 'tag_name')
            status = compare(installed_version(matches[0], slug), str(latest or ''))
        except errors:
            status = 'Check unavailable'
        log(f'[Read only] {slug}: {status}  {link}')
