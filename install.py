#!/usr/bin/env python3
"""Claude PL — installer for the unofficial Polish translation of Claude Desktop (Linux).

Makes a separate copy of the installed Claude Desktop app in
~/.local/share/claude-pl, adds the add-on that translates the interface,
and adds a "Claude PL" entry to the application menu. The original
Claude installation is not changed.

Usage:
  python3 install.py                        # install or update
  python3 install.py --uninstall            # remove Claude PL (keeps the profile)
  python3 install.py --uninstall --purge    # also remove the profile (sign-in, settings)
  python3 install.py --lang pl              # installer messages in Polish
  python3 install.py --main                 # make the translated copy the main Claude app
                                            # (same profile, "Claude" menu entry, auto-update)
"""
import argparse
import datetime
import hashlib
import json
import os
import shlex
import shutil
import struct
import subprocess
import sys

ADDON_VERSION = '1.2.0'
HERE = os.path.dirname(os.path.abspath(__file__))
EXTENSION_SRC = os.path.join(HERE, 'extension')
EXTENSION_FILES = ['loader.cjs', 'native-menu.cjs', 'native-labels.json', 'addon-preload.cjs']
SOURCE_CANDIDATES = ['/usr/lib/claude-desktop', '/opt/claude-desktop', '/opt/Claude', '/usr/lib/claude']
MARKER = 'claude-pl-extension'
HOOK = ('try{require(require("path").join(process.resourcesPath,"claude-pl-extension","loader.cjs"))}'
        'catch(_){console.warn("Claude PL: the add-on could not be loaded.")}\n')
KEEP_VERSIONS = 2
# --main: a claude-desktop wrapper earlier in PATH than /usr/bin, so the app's own
# menu entry (Exec=claude-desktop) and claude:// links start the translated copy.
WRAPPER = '~/.local/bin/claude-desktop'
WRAPPER_MARKER = '# claude-pl-main-wrapper'
# Filled in by build.py for the single-file installer (dist/claude-pl-install.py).
EMBEDDED = {}

MESSAGES = {
    'en': {
        'error': 'Error: ',
        'missing_file': 'extension/{name} is missing next to the installer. Download the whole repository '
                        'or the ready-made claude-pl-install.py from Releases.',
        'bad_source': 'there is no Claude Desktop in {path} (resources/app.asar or claude-desktop is missing).',
        'no_source': 'Claude Desktop was not found. Install the official Claude app first, '
                     'or point to its folder: --source /path/to/claude-desktop',
        'unpacked_main': 'the main script {main} is outside the archive; this Claude version is not supported.',
        'verify_failed': 'the modified app.asar could not be verified.',
        'source': 'Source:  {source} (Claude {version})',
        'copy': 'Copy:    {target}',
        'hooked': 'Add-on hooked into {main}.',
        'done': '\nDone. Start "Claude PL" from the application menu, or run:',
        'quit_first': 'If Claude PL is already running, quit it first with Ctrl+Q.',
        'language': 'To turn Polish on, go to Settings → Language and pick the "Polski" tile.',
        'removed_all': 'Removed Claude PL together with its profile.',
        'removed': 'Removed Claude PL. The profile (sign-in, settings) is still in {path}/profile.',
        'purge_hint': 'To remove the profile as well, run: python3 install.py --uninstall --purge',
        'linux_only': 'the installer only works on Linux.',
        'no_root': 'do not run the installer as root or with sudo.',
        'comment': 'Claude Desktop with the unofficial Polish translation',
        'help': 'Installer for Claude PL (unofficial Polish translation of Claude Desktop).',
        'h_source': 'folder of the installed Claude Desktop app (detected by default)',
        'h_base': 'where to install Claude PL',
        'h_no_desktop': 'do not add an application menu entry',
        'h_uninstall': 'remove Claude PL',
        'h_purge': 'with --uninstall, also remove the profile',
        'h_lang': 'installer language: en or pl (default: from the system language)',
        'h_main': 'make the translated copy the main Claude app: same profile and sign-in, '
                  'the regular "Claude" menu entry, rebuilt automatically after Claude updates',
        'h_if_changed': 'only reinstall when the official Claude app has changed (used by the --main wrapper)',
        'main_done': '\nDone. The regular "Claude" entry in the application menu now starts Claude with '
                     'the Polish add-on. Quit Claude with Ctrl+Q and start it again to switch.',
        'main_path': '{wrapper} must come before /usr/bin in PATH (it does on most systems via ~/.profile).',
        'up_to_date': 'Claude PL is up to date.',
    },
    'pl': {
        'error': 'Błąd: ',
        'missing_file': 'brak pliku extension/{name} obok instalatora. Pobierz całe repozytorium '
                        'albo gotowy plik claude-pl-install.py z zakładki Releases.',
        'bad_source': 'w {path} nie ma Claude Desktop (brak resources/app.asar lub pliku claude-desktop).',
        'no_source': 'nie znaleziono Claude Desktop. Zainstaluj najpierw oficjalną aplikację Claude '
                     'albo wskaż jej folder: --source /ścieżka/do/claude-desktop',
        'unpacked_main': 'plik startowy {main} jest poza archiwum; ta wersja Claude nie jest obsługiwana.',
        'verify_failed': 'weryfikacja zmodyfikowanego app.asar nie powiodła się.',
        'source': 'Źródło: {source} (Claude {version})',
        'copy': 'Kopia:  {target}',
        'hooked': 'Dodatek wpięty w {main}.',
        'done': '\nGotowe. Uruchom „Claude PL” z menu aplikacji albo poleceniem:',
        'quit_first': 'Jeśli Claude PL już działa, zamknij go najpierw przez Ctrl+Q.',
        'language': 'Polski włączysz w Ustawienia → Język, wybierając kafelek „Polski”.',
        'removed_all': 'Usunięto Claude PL razem z profilem.',
        'removed': 'Usunięto Claude PL. Profil (logowanie, ustawienia) został w {path}/profile.',
        'purge_hint': 'Aby usunąć także profil, uruchom: python3 install.py --uninstall --purge',
        'linux_only': 'instalator działa tylko na Linuksie.',
        'no_root': 'nie uruchamiaj instalatora jako root ani przez sudo.',
        'comment': 'Claude Desktop z nieoficjalnym polskim tłumaczeniem',
        'help': 'Instalator Claude PL (nieoficjalne polskie tłumaczenie Claude Desktop).',
        'h_source': 'folder zainstalowanej aplikacji Claude Desktop (domyślnie wykrywany)',
        'h_base': 'gdzie zainstalować Claude PL',
        'h_no_desktop': 'nie dodawaj skrótu do menu aplikacji',
        'h_uninstall': 'usuń Claude PL',
        'h_purge': 'przy --uninstall usuń także profil',
        'h_lang': 'język instalatora: en lub pl (domyślnie: język systemu)',
        'h_main': 'zrób z kopii z tłumaczeniem główną aplikację Claude: ten sam profil i logowanie, '
                  'zwykły skrót „Claude” w menu, automatyczna przebudowa po aktualizacji Claude',
        'h_if_changed': 'instaluj tylko, gdy oficjalny Claude się zmienił (używane przez skrypt z --main)',
        'main_done': '\nGotowe. Zwykły skrót „Claude” w menu aplikacji uruchamia teraz Claude z polskim '
                     'dodatkiem. Zamknij Claude przez Ctrl+Q i uruchom go ponownie, aby przełączyć.',
        'main_path': '{wrapper} musi być w PATH przed /usr/bin (zwykle jest, dzięki ~/.profile).',
        'up_to_date': 'Claude PL jest aktualny.',
    },
}
LANG = 'pl' if any(os.environ.get(v, '').lower().startswith('pl') for v in ('LC_ALL', 'LC_MESSAGES', 'LANG')) else 'en'


def t(key, **values):
    return MESSAGES[LANG][key].format(**values)


def extension_file(name):
    """Return the add-on file's bytes, from the embedded copy or extension/."""
    if EMBEDDED:
        import base64
        import zlib
        return zlib.decompress(base64.b64decode(EMBEDDED[name]))
    with open(os.path.join(EXTENSION_SRC, name), 'rb') as f:
        return f.read()


def fail(message):
    print(t('error') + message, file=sys.stderr)
    sys.exit(1)


def find_source(explicit):
    for path in ([explicit] if explicit else SOURCE_CANDIDATES):
        if path and os.path.isfile(os.path.join(path, 'resources', 'app.asar')) and \
                os.path.isfile(os.path.join(path, 'claude-desktop')):
            return os.path.realpath(path)
    if explicit:
        fail(t('bad_source', path=explicit))
    fail(t('no_source'))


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
        fail(t('unpacked_main', main=main))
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
            fail(t('verify_failed'))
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


def source_stamp(source):
    """Size and mtime of the official app.asar, as `stat -c '%s %Y'` prints them."""
    st = os.stat(os.path.join(source, 'resources', 'app.asar'))
    return f'{st.st_size} {int(st.st_mtime)}'


def standalone_installer():
    """This installer's source with the add-on embedded, so it can run without the repository."""
    with open(os.path.abspath(__file__), encoding='utf8') as f:
        text = f.read()
    if not EMBEDDED:
        import base64
        import zlib
        files = {name: base64.b64encode(zlib.compress(extension_file(name), 9)).decode('ascii')
                 for name in EXTENSION_FILES}
        marker = 'EMBEDDED = ' + '{}'  # split so build.py finds a single marker
        text = text.replace(marker, 'EMBEDDED = ' + json.dumps(files, indent=0), 1)
    return text


def our_wrapper(path):
    try:
        with open(path, encoding='utf8') as f:
            return WRAPPER_MARKER in f.read(4096)
    except OSError:
        return False


def write_file(path, text, mode=0o600):
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf8') as f:
        f.write(text)
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def install(args):
    for name in EXTENSION_FILES:
        if name not in EMBEDDED and not os.path.isfile(os.path.join(EXTENSION_SRC, name)):
            fail(t('missing_file', name=name))
    source = find_source(args.source)
    base = os.path.abspath(os.path.expanduser(args.base))
    stamp_file = os.path.join(base, 'source-stamp')
    launcher = os.path.join(base, 'claude-pl')
    if args.if_changed and os.path.isfile(launcher):
        try:
            with open(stamp_file, encoding='utf8') as f:
                if f.read().strip() == source_stamp(source):
                    print(t('up_to_date'))
                    return
        except OSError:
            pass
    version = app_version(source)
    stamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    versions = os.path.join(base, 'versions')
    target = os.path.join(versions, f'{version}-{stamp}')
    print(t('source', source=source, version=version))
    print(t('copy', target=target))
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
    print(t('hooked', main=main))

    # --main uses Claude's own profile (~/.config/Claude); otherwise a separate one.
    profile = None if args.main else os.path.join(base, 'profile')
    write_file(launcher, '\n'.join(['#!/bin/sh', 'set -eu'] + ([] if args.main else [
        'umask 077',
        f'export XDG_CONFIG_HOME="{profile}/config"',
        f'export XDG_CACHE_HOME="{profile}/cache"',
        f'export XDG_DATA_HOME="{profile}/data"',
        'mkdir -p "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME"']) + [
        f'exec "{target}/claude-desktop" "$@"',
        '']), 0o700)
    preferences = os.path.join(base, 'preferences.json')
    if not os.path.exists(preferences):
        write_file(preferences, json.dumps({'mode': 'pl'}) + '\n')
    write_file(os.path.join(base, 'installation.json'), json.dumps({
        'source': source, 'source_version': version, 'copy': target, 'profile': profile,
        'addon_version': ADDON_VERSION, 'installed': stamp, 'main': bool(args.main),
        'format': 2}, indent=2) + '\n')
    write_file(stamp_file, source_stamp(source) + '\n')

    wrapper = os.path.expanduser(WRAPPER)
    desktop = os.path.expanduser('~/.local/share/applications/claude-pl.desktop')
    if args.main:
        installer = os.path.join(base, 'installer.py')
        write_file(installer, standalone_installer(), 0o700)
        os.makedirs(os.path.dirname(wrapper), exist_ok=True)
        if os.path.exists(wrapper) and not our_wrapper(wrapper):
            fail(f'{wrapper} already exists and was not made by Claude PL.')
        q = shlex.quote
        write_file(wrapper, '\n'.join([
            '#!/bin/sh',
            WRAPPER_MARKER,
            '# Starts Claude with the Polish add-on (python3 install.py --main).',
            '# After a Claude update the translated copy is rebuilt first; if anything',
            '# fails, the official Claude starts instead. Remove: install.py --uninstall',
            f'base={q(base)}',
            f'source={q(source)}',
            'stamp=$(stat -c \'%s %Y\' "$source/resources/app.asar" 2>/dev/null || echo missing)',
            'if [ "$stamp" != "$(cat "$base/source-stamp" 2>/dev/null)" ]; then',
            '  flock "$base/.update.lock" python3 "$base/installer.py" --main --if-changed '
            '--source "$source" >"$base/update.log" 2>&1 || true',
            'fi',
            'if [ -x "$base/claude-pl" ] && [ "$stamp" = "$(cat "$base/source-stamp" 2>/dev/null)" ]; then',
            '  exec "$base/claude-pl" "$@"',
            'fi',
            'exec "$source/claude-desktop" "$@"',
            '']), 0o755)
        if os.path.exists(desktop):
            os.remove(desktop)
    elif our_wrapper(wrapper):
        os.remove(wrapper)

    if not args.main and not args.no_desktop:
        applications = os.path.expanduser('~/.local/share/applications')
        os.makedirs(applications, exist_ok=True)
        write_file(os.path.join(applications, 'claude-pl.desktop'), '\n'.join([
            '[Desktop Entry]',
            'Type=Application',
            'Name=Claude PL',
            'Comment=' + MESSAGES['en']['comment'],
            'Comment[pl]=' + MESSAGES['pl']['comment'],
            f'Exec="{launcher}" %U',
            f'Icon={target}/resources/icon.png',
            'Terminal=false',
            'Categories=Network;Office;',
            'X-Claude-PL-Managed=true',
            '']), 0o644)
        if shutil.which('update-desktop-database'):
            subprocess.run(['update-desktop-database', applications], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, check=False)

    # Keep only the newest copies (and never the one just made).
    copies = sorted((d for d in os.listdir(versions) if os.path.isdir(os.path.join(versions, d))),
                    key=lambda d: os.path.getmtime(os.path.join(versions, d)), reverse=True)
    for old in copies[KEEP_VERSIONS:]:
        if os.path.join(versions, old) != target:
            shutil.rmtree(os.path.join(versions, old), ignore_errors=True)

    if args.main:
        print(t('main_done'))
        print(t('main_path', wrapper=wrapper))
    else:
        print(t('done'))
        print(f'  {launcher}')
        print(t('quit_first'))
    print(t('language'))


def uninstall(args):
    base = os.path.abspath(os.path.expanduser(args.base))
    desktop = os.path.expanduser('~/.local/share/applications/claude-pl.desktop')
    if os.path.exists(desktop):
        os.remove(desktop)
    if our_wrapper(os.path.expanduser(WRAPPER)):
        os.remove(os.path.expanduser(WRAPPER))
    shutil.rmtree(os.path.join(base, 'versions'), ignore_errors=True)
    for name in ['claude-pl', 'installation.json', 'installer.py', 'source-stamp', 'update.log']:
        if os.path.exists(os.path.join(base, name)):
            os.remove(os.path.join(base, name))
    if args.purge:
        shutil.rmtree(base, ignore_errors=True)
        print(t('removed_all'))
    else:
        print(t('removed', path=base))
        print(t('purge_hint'))


def main():
    global LANG
    if '--lang' in sys.argv[1:-1]:
        requested = sys.argv[sys.argv.index('--lang') + 1]
        if requested in MESSAGES:
            LANG = requested
    parser = argparse.ArgumentParser(description=t('help'))
    parser.add_argument('--source', help=t('h_source'))
    parser.add_argument('--base', default='~/.local/share/claude-pl', help=t('h_base'))
    parser.add_argument('--no-desktop', action='store_true', help=t('h_no_desktop'))
    parser.add_argument('--uninstall', action='store_true', help=t('h_uninstall'))
    parser.add_argument('--purge', action='store_true', help=t('h_purge'))
    parser.add_argument('--lang', choices=sorted(MESSAGES), help=t('h_lang'))
    parser.add_argument('--main', action='store_true', help=t('h_main'))
    parser.add_argument('--if-changed', action='store_true', help=t('h_if_changed'))
    args = parser.parse_args()
    if sys.platform != 'linux':
        fail(t('linux_only'))
    if os.geteuid() == 0:
        fail(t('no_root'))
    uninstall(args) if args.uninstall else install(args)


if __name__ == '__main__':
    main()
