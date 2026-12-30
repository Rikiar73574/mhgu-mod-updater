"""Installed community updates with pinned sources and read-only fallback."""
import hashlib
import http.client
import urllib.parse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import urllib.request

from updater import (GitHubClient, Installation, MAX_DOWNLOAD, Result, SecureRedirect,
                     UpdateError, digest_of, read_zip, sha256, validate_nro)

INDEX = 'https://raw.githubusercontent.com/Oddity-git/MHGURecomp-mods/main/README.md'
ALIASES = {'mapassist': 'mapassist-monster-icons-on-the-map',
           'worldsharpnessgauge': 'world-like-sharpness-gauge'}
VERSION = re.compile(r'([rv]?)([0-9]{1,9}(?:\.[0-9]{1,9}){0,3})', re.I)


def key(value):
    return re.sub('[^a-z0-9]', '', value.lower())


def candidates(mods, managed):
    if not mods.is_dir():
        return
    ignored = {name for spec in managed for name in spec.plugin_names}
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


def version_number(match):
    return tuple(map(int, match[2].split('.'))) + (0,) * (3 - match[2].count('.'))


def newer(local, latest):
    a, b = VERSION.fullmatch(local), VERSION.fullmatch(latest)
    return bool(a and b and (a[1].lower() == 'r') == (b[1].lower() == 'r')
                and version_number(a) < version_number(b))


def compare(local, latest):
    a, b = VERSION.fullmatch(local), VERSION.fullmatch(latest)
    if not b:
        return 'No published version'
    if not a or (a[1].lower() == 'r') != (b[1].lower() == 'r'):
        return f'Latest {latest} (installed version unverified)'
    if newer(local, latest):
        return f'Update available: {local} -> {latest}'
    return f'Installed {local}, latest {latest}'


# The live directory can advertise releases, but cannot select arbitrary
# publishers or executable paths for automatic updates.
PLUGINS = {
    'rise-chargeblade-for-alchemy-style': (735956, 'ninja'),
    'katlib': (732712, 'katlib'),
    'better-box': (732709, 'betterbox'),
    'better-inputs': (689270, 'better_inputs'),
    'damage-numbers': (725408, 'damage_numbers'),
    'ff14-damage-text': (727751, 'ff14_damage_text'),
    'key-quest-markers': (727960, 'key_quest_markers'),
    'mapassist-monster-icons-on-the-map': (732716, 'mapassist'),
    'mhgu-monster-health-bar': (739468, 'monster_health_bar'),
    'multiplayer-roaming': (736527, 'online_roaming'),
    'uiscale-hud-scale-and-layout-editor': (732711, 'uiscale'),
    'world-like-sharpness-gauge': (735541, 'world_sharpness_gauge'),
    'mhgu-dps-meter': ('sadgnk169/MHGU-DPS-Meter', 'mhgu_dps_meter'),
    'forge': ('Fexty12573/forge', None),
}
ERRORS = (OSError, ValueError, UpdateError, RecursionError, http.client.HTTPException,
          KeyError, TypeError, AttributeError, IndexError)


@dataclass(frozen=True)
class Package:
    name: str
    source: int | str
    plugin: str | None

    @property
    def core(self):
        return f'romfs/nativeNX/plugins/{self.plugin}.nro' if self.plugin else 'exefs/subsdk9'

    @property
    def link(self):
        if isinstance(self.source, int):
            return f'https://gamebanana.com/mods/{self.source}'
        return f'https://github.com/{self.source}/releases/latest'


class BananaRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urllib.parse.urlsplit(newurl)
        if url.scheme != 'https' or not re.fullmatch(r'(?:files|filecache\d+)\.gamebanana\.com', url.netloc):
            raise UpdateError('Unexpected GameBanana mirror')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def banana_zip(asset):
    row = int(asset['_idRow'])
    url = f'https://gamebanana.com/dl/{row}'
    if (asset['_sDownloadUrl'] != url or asset['_sAvResult'] != 'clean'
            or asset['_sAnalysisResult'] != 'ok' or not 0 < asset['_nFilesize'] <= MAX_DOWNLOAD):
        raise UpdateError('Unverified GameBanana file')
    client = GitHubClient()
    client.opener = urllib.request.build_opener(BananaRedirect())
    data = client.request(url, asset['_nFilesize'])
    # Transport integrity only. Publisher identity comes from the pinned HTTPS page.
    if len(data) != asset['_nFilesize'] or hashlib.md5(data, usedforsecurity=False).hexdigest() != asset['_sMd5Checksum']:
        raise UpdateError('GameBanana checksum mismatch')
    return data


def github_zip(package, release):
    tag = release['tag_name']
    assets = [a for a in release['assets'] if a['name'].lower().endswith('.zip')]
    if release['draft'] or release['prerelease'] or not VERSION.fullmatch(tag) or len(assets) != 1:
        raise UpdateError('No unique stable ZIP')
    asset = assets[0]
    name = asset['name']
    url = f'https://github.com/{package.source}/releases/download/{tag}/{name}'
    if not re.fullmatch(r'[\w.-]+\.zip', name) or url != asset['browser_download_url'] or not digest_of(asset):
        raise UpdateError('Unverified GitHub asset')
    data = GitHubClient().request(url, MAX_DOWNLOAD)
    if sha256(data) != digest_of(asset):
        raise UpdateError('GitHub checksum mismatch')
    return data


def contents(package, data):
    archive = read_zip(data)
    roots = [n[:-len(package.core)] for n in archive if n == package.core or n.endswith('/'+package.core)]
    if len(roots) != 1:
        raise UpdateError('Missing or ambiguous plugin')
    root = roots[0]
    files = {}
    for path, body in archive.items():
        if path.lower().endswith(('.txt', '.md')) or path.endswith(('/LICENSE', '/OFL')):
            continue
        if not path.startswith(root):
            raise UpdateError('Multiple mod folders')
        name = path[len(root):]
        if name != package.core and name != 'manifest.json':
            if not package.plugin and name == 'exefs/main.npdm':
                pass
            elif (package.plugin == 'ninja' and name.startswith('romfs/nativeNX/partial/RiseCBReplacesAlchemy/')
                  and name.endswith('.arc')):
                pass
            elif not (name.startswith('romfs/nativeNX/') and
                      name.lower().endswith(('.otf', '.ttf', '.rgba', '.ini', '.png', '.fbin', '.fsh', '.vsh'))):
                raise UpdateError('Unsupported package contents')
        files[name] = body
    if package.plugin:
        validate_nro(files[package.core], package.name)
    elif files[package.core][:4] != b'NSO0' or files.get('exefs/main.npdm', b'')[:4] != b'META':
        raise UpdateError('Unexpected Forge layout')
    return files


def release_files(package, data):
    if isinstance(package.source, str):
        return data['tag_name'], contents(package, github_zip(package, data))
    assets = [a for a in data['_aFiles'] if not a['_bIsArchived'] and a['_sFile'].lower().endswith('.zip')]
    if package.name in ('multiplayer-roaming', 'ff14-damage-text'):
        assets = [a for a in assets if a['_sFile'].startswith(package.name+'-')]
    if len(assets) != 1:
        raise UpdateError('No unique ZIP')
    asset = assets[0]
    version = asset.get('_sVersion') or data.get('_sVersion') or ''
    return version, contents(package, banana_zip(asset))


def previous_match(package, data, image):
    # A legacy install with no version must match an older official binary.
    if isinstance(package.source, int):
        old = sorted(data.get('_aArchivedFiles') or [], key=lambda a: a['_tsDateAdded'], reverse=True)
        for asset in old[:6]:
            if (asset['_bIsArchived'] and asset['_sFile'].lower().endswith('.zip')
                    and asset['_nFilesize'] <= 2_000_000 and asset['_tsDateAdded'] < data['_aFiles'][0]['_tsDateAdded']):
                if contents(package, banana_zip(asset))[package.core] == image:
                    return True
    else:
        releases = json.loads(fetch(f'https://api.github.com/repos/{package.source}/releases?per_page=6'))
        for release in releases:
            if (not release['prerelease'] and not release['draft']
                    and newer(release['tag_name'], data['tag_name']) and len(release['assets']) == 1
                    and release['assets'][0]['size'] <= 10_000_000):
                if contents(package, github_zip(package, release))[package.core] == image:
                    return True
    return False


def prepare(package, folder, data, log):
    core = folder/package.core
    version, files = release_files(package, data)
    image = core.read_bytes()
    if image == files[package.core]:
        log(f'{package.name}: already up to date.')
        return
    if package.plugin:
        validate_nro(image, package.name)
    local = installed_version(folder, package.name)
    if package.plugin == 'ninja' and not (folder/'manifest.json').is_file():
        raise UpdateError('Cannot identify Chargeblade without a manifest')
    if 'manifest.json' in files:
        manifest = json.loads(files['manifest.json'])
        if package.plugin == 'ninja' and manifest.get('id') != 'morerokk/rise-chargeblade-for-alchemy-style':
            raise UpdateError('Unexpected Chargeblade package')
        if (folder/'manifest.json').exists():
            current = json.loads((folder/'manifest.json').read_bytes())
            if not manifest.get('id') or current.get('id') != manifest['id']:
                raise UpdateError('Manifest identity mismatch')
            version = manifest['version']
    elif (folder/'manifest.json').exists():
        raise UpdateError('Release lacks installed manifest')
    if not package.plugin and not previous_match(package, data, image):
        raise UpdateError('Unrecognized Forge build')
    if local:
        if not newer(local, version):
            log(f'{package.name}: {compare(local, version)}  {package.link}')
            return
    elif package.plugin and not previous_match(package, data, image):
        raise UpdateError('Unrecognized installed build')
    for name in list(files):
        if name.lower().endswith('.ini') and (folder/name).exists():
            del files[name]
    result = Result(package.name, 'available', version or 'latest', str(folder))
    return package, Installation(folder, core, folder, False), files, result


def community_plans(mods, managed, plugins, log):
    try:
        local = list(candidates(mods, managed))
        if not local:
            return
        cards = list(listings(fetch(INDEX)))
        if not cards:
            raise ValueError('Empty directory')
    except ERRORS:
        log('Community directory unavailable. No community mods changed.')
        return
    for slug, api, link in cards:
        package = Package(slug, *PLUGINS[slug]) if slug in PLUGINS else None
        if package and package.link == link:
            matches = [f for f, _ in local if (f/package.core).is_file()]
            if not package.plugin:
                matches = [f for f in matches if (f/'romfs/nativeNX/forge').is_dir() and (f/'exefs/main.npdm').is_file()]
            if len(matches) != 1:
                if matches:
                    log(f'{slug}: duplicate installations, skipped.')
                continue
            folder = matches[0]
            if package.plugin and sum(p.name.casefold() == Path(package.core).name.casefold() for p in plugins) != 1:
                log(f'{slug}: duplicate plugins, skipped.')
                continue
            if any(p != folder/package.core and p.is_relative_to(folder) for p in plugins):
                log(f'{slug}: shared folder, skipped.')
                continue
            try:
                log(f'Checking {slug}...')
                plan = prepare(package, folder, json.loads(fetch(api)), log)
                if plan:
                    yield plan
                continue
            except ERRORS as error:
                status = f'Skipped ({error})'
        else:
            matches = [folder for folder, keys in local if key(slug) in keys]
            if len(matches) != 1:
                continue
            try:
                data = json.loads(fetch(api))
                latest = data.get('_sVersion' if 'gamebanana.com/' in api else 'tag_name')
                status = compare(installed_version(matches[0], slug), str(latest or ''))
            except ERRORS:
                status = 'Check unavailable'
        log(f'[Manual] {slug}: {status}  {link}')
