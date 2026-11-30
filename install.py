#!/usr/bin/env python3
"""Claude PL — instalator nieoficjalnego polskiego tłumaczenia Claude Desktop (Linux).

Tworzy osobną kopię zainstalowanej aplikacji Claude Desktop w
~/.local/share/claude-pl, wpina do niej dodatek tłumaczący interfejs
i dodaje skrót „Claude PL” do menu aplikacji. Oryginalna instalacja
Claude nie jest zmieniana.

Użycie:
  python3 install.py              # instalacja lub aktualizacja
  python3 install.py --uninstall  # usuwa Claude PL (profil zostaje)
  python3 install.py --uninstall --purge  # usuwa także profil (logowanie, ustawienia)
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys

ADDON_VERSION = '1.0.0'
HERE = os.path.dirname(os.path.abspath(__file__))
EXTENSION_SRC = os.path.join(HERE, 'extension')
EXTENSION_FILES = ['loader.cjs', 'native-menu.cjs', 'native-labels.json', 'addon-preload.cjs']
SOURCE_CANDIDATES = ['/usr/lib/claude-desktop', '/opt/claude-desktop', '/opt/Claude', '/usr/lib/claude']
MARKER = 'claude-pl-extension'
HOOK = ('try{require(require("path").join(process.resourcesPath,"claude-pl-extension","loader.cjs"))}'
        'catch(_){console.warn("Claude PL: nie udało się załadować dodatku.")}\n')
KEEP_VERSIONS = 2
# Filled in by build.py for the single-file installer (dist/claude-pl-install.py).
EMBEDDED = {}


def extension_file(name):
    """Return the add-on file's bytes, from the embedded copy or extension/."""
    if EMBEDDED:
        import base64
        import zlib
        return zlib.decompress(base64.b64decode(EMBEDDED[name]))
    with open(os.path.join(EXTENSION_SRC, name), 'rb') as f:
        return f.read()


def fail(message):
    print('Błąd: ' + message, file=sys.stderr)
    sys.exit(1)


def find_source(explicit):
    for path in ([explicit] if explicit else SOURCE_CANDIDATES):
        if path and os.path.isfile(os.path.join(path, 'resources', 'app.asar')) and \
                os.path.isfile(os.path.join(path, 'claude-desktop')):
            return os.path.realpath(path)
    if explicit:
        fail(f'w {explicit} nie ma Claude Desktop (brak resources/app.asar lub pliku claude-desktop).')
    fail('nie znaleziono Claude Desktop. Zainstaluj najpierw oficjalną aplikację Claude '
         'albo wskaż jej folder: --source /ścieżka/do/claude-desktop')


# --- asar ------------------------------------------------------------------
def read_asar(path):
    with open(path, 'rb') as f:
        head = f.read(16)
        header_size = struct.unpack('<I', head[4:8])[0]
        json_size = struct.unpack('<I', head[12:16])[0]
        header = json.loads(f.read(json_size).decode('utf8'))
    return header, 8 + header_size


def asar_entry(header, path):
    node = header
    for part in path.split('/'):
        node = node['files'][part]
    return node


def integrity(data):
    block = 4 * 1024 * 1024
    return {
        'algorithm': 'SHA256',
        'hash': hashlib.sha256(data).hexdigest(),
        'blockSize': block,
        'blocks': [hashlib.sha256(data[i:i + block]).hexdigest() for i in range(0, max(len(data), 1), block)],
    }


def patch_asar(path):
    """Prepend the add-on hook to the app's main script.

    The new script is appended to the archive and the header points to it;
    every other file keeps its original bytes and offset.
    """
    header, base = read_asar(path)
    with open(path, 'rb') as f:
        f.seek(base)
        payload = f.read()
    package = asar_entry(header, 'package.json')
    meta = json.loads(payload[int(package['offset']):int(package['offset']) + package['size']])
    main = os.path.normpath(meta.get('main', '.vite/build/index.pre.js')).replace(os.sep, '/')
    entry = asar_entry(header, main)
    if entry.get('unpacked'):
        fail(f'plik startowy {main} jest poza archiwum; ta wersja Claude nie jest obsługiwana.')
    original = payload[int(entry['offset']):int(entry['offset']) + entry['size']].decode('utf8')
    if MARKER in original:
        return main, False
    if original.startswith('"use strict";'):
        patched = '"use strict";;' + HOOK + original[len('"use strict";'):]
    else:
        patched = HOOK + original
    data = patched.encode('utf8')
    entry['offset'] = str(len(payload))
    entry['size'] = len(data)
    entry['integrity'] = integrity(data)
    text = json.dumps(header, separators=(',', ':'), ensure_ascii=False).encode('utf8')
    padding = (4 - len(text) % 4) % 4
    pickle = struct.pack('<I', len(text) + padding + 4) + struct.pack('<I', len(text)) + text + b'\0' * padding
    temporary = path + '.claude-pl.tmp'
    with open(temporary, 'wb') as f:
        f.write(struct.pack('<I', 4) + struct.pack('<I', len(pickle)))
        f.write(pickle)
        f.write(payload)
        f.write(data)
    os.replace(temporary, path)
    # Verify the result can be read back.
    header2, base2 = read_asar(path)
    entry2 = asar_entry(header2, main)
    with open(path, 'rb') as f:
        f.seek(base2 + int(entry2['offset']))
        if f.read(entry2['size']) != data:
            fail('weryfikacja zmodyfikowanego app.asar nie powiodła się.')
    return main, True


# --- install -----------------------------------------------------------------
def app_version(source):
    try:
        header, base = read_asar(os.path.join(source, 'resources', 'app.asar'))
        package = asar_entry(header, 'package.json')
        with open(os.path.join(source, 'resources', 'app.asar'), 'rb') as f:
            f.seek(base + int(package['offset']))
            return json.loads(f.read(package['size']))['version']
    except Exception:
        return 'unknown'


def copy_app(source, target):
    def ignore(directory, names):
        return {'chrome-sandbox'} if os.path.realpath(directory) == source else set()
    shutil.copytree(source, target, symlinks=True, ignore=ignore)
    sandbox = os.path.join(source, 'chrome-sandbox')
    if os.path.exists(sandbox):
        # The sandbox helper needs its setuid bit, which a copy loses.
        os.symlink(sandbox, os.path.join(target, 'chrome-sandbox'))


def write_file(path, text, mode=0o600):
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf8') as f:
        f.write(text)
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def install(args):
    for name in EXTENSION_FILES:
        if name not in EMBEDDED and not os.path.isfile(os.path.join(EXTENSION_SRC, name)):
            fail(f'brak pliku extension/{name} obok instalatora. Pobierz całe repozytorium '
                 'albo gotowy plik claude-pl-install.py z zakładki Releases.')
    source = find_source(args.source)
    base = os.path.abspath(os.path.expanduser(args.base))
    version = app_version(source)
    stamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    versions = os.path.join(base, 'versions')
    target = os.path.join(versions, f'{version}-{stamp}')
    print(f'Źródło: {source} (Claude {version})')
    print(f'Kopia:  {target}')
    os.makedirs(versions, exist_ok=True)
    copy_app(source, target)
    try:
        main, changed = patch_asar(os.path.join(target, 'resources', 'app.asar'))
        extension = os.path.join(target, 'resources', 'claude-pl-extension')
        os.makedirs(extension, exist_ok=True)
        for name in EXTENSION_FILES:
            with open(os.path.join(extension, name), 'wb') as f:
                f.write(extension_file(name))
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    print(f'Dodatek wpięty w {main}.')

    profile = os.path.join(base, 'profile')
    launcher = os.path.join(base, 'claude-pl')
    write_file(launcher, '\n'.join([
        '#!/bin/sh',
        'set -eu',
        'umask 077',
        f'export XDG_CONFIG_HOME="{profile}/config"',
        f'export XDG_CACHE_HOME="{profile}/cache"',
        f'export XDG_DATA_HOME="{profile}/data"',
        'mkdir -p "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME"',
        f'exec "{target}/claude-desktop" "$@"',
        '']), 0o700)
    preferences = os.path.join(base, 'preferences.json')
    if not os.path.exists(preferences):
        write_file(preferences, json.dumps({'mode': 'pl'}) + '\n')
    write_file(os.path.join(base, 'installation.json'), json.dumps({
        'source': source, 'source_version': version, 'copy': target, 'profile': profile,
        'addon_version': ADDON_VERSION, 'installed': stamp, 'format': 2}, indent=2) + '\n')

    if not args.no_desktop:
        applications = os.path.expanduser('~/.local/share/applications')
        os.makedirs(applications, exist_ok=True)
        write_file(os.path.join(applications, 'claude-pl.desktop'), '\n'.join([
            '[Desktop Entry]',
            'Type=Application',
            'Name=Claude PL',
            'Comment=Claude Desktop z nieoficjalnym polskim tłumaczeniem',
            f'Exec="{launcher}" %U',
            f'Icon={target}/resources/icon.png',
            'Terminal=false',
            'Categories=Network;Office;',
            'X-Claude-PL-Managed=true',
            '']), 0o644)
        subprocess.run(['update-desktop-database', applications], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False) if shutil.which('update-desktop-database') else None

    # Keep only the newest copies (and never the one just made).
    copies = sorted((d for d in os.listdir(versions) if os.path.isdir(os.path.join(versions, d))),
                    key=lambda d: os.path.getmtime(os.path.join(versions, d)), reverse=True)
    for old in copies[KEEP_VERSIONS:]:
        if os.path.join(versions, old) != target:
            shutil.rmtree(os.path.join(versions, old), ignore_errors=True)

    print('\nGotowe. Uruchom „Claude PL” z menu aplikacji albo poleceniem:')
    print(f'  {launcher}')
    print('Jeśli Claude PL już działa, zamknij go najpierw przez Ctrl+Q.')
    print('Język przełączysz w Ustawienia → Język (kafelek „Polski”).')


def uninstall(args):
    base = os.path.abspath(os.path.expanduser(args.base))
    desktop = os.path.expanduser('~/.local/share/applications/claude-pl.desktop')
    if os.path.exists(desktop):
        os.remove(desktop)
    for name in ['versions']:
        shutil.rmtree(os.path.join(base, name), ignore_errors=True)
    for name in ['claude-pl', 'installation.json']:
        if os.path.exists(os.path.join(base, name)):
            os.remove(os.path.join(base, name))
    if args.purge:
        shutil.rmtree(base, ignore_errors=True)
        print('Usunięto Claude PL razem z profilem.')
    else:
        print(f'Usunięto Claude PL. Profil (logowanie, ustawienia) został w {base}/profile.')
        print('Aby usunąć także profil, uruchom: python3 install.py --uninstall --purge')


def main():
    parser = argparse.ArgumentParser(description='Instalator Claude PL (nieoficjalne polskie tłumaczenie Claude Desktop).')
    parser.add_argument('--source', help='folder zainstalowanej aplikacji Claude Desktop (domyślnie wykrywany)')
    parser.add_argument('--base', default='~/.local/share/claude-pl', help='gdzie zainstalować Claude PL')
    parser.add_argument('--no-desktop', action='store_true', help='nie dodawaj skrótu do menu aplikacji')
    parser.add_argument('--uninstall', action='store_true', help='usuń Claude PL')
    parser.add_argument('--purge', action='store_true', help='przy --uninstall usuń także profil')
    args = parser.parse_args()
    if sys.platform != 'linux':
        fail('instalator działa tylko na Linuksie.')
    if os.geteuid() == 0:
        fail('nie uruchamiaj instalatora jako root ani przez sudo.')
    uninstall(args) if args.uninstall else install(args)


if __name__ == '__main__':
    main()
