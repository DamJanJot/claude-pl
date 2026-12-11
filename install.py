#!/usr/bin/env python3
"""Claude PL — installer for the unofficial Polish translation of Claude Desktop (Linux, Windows).

Makes a separate copy of the installed Claude Desktop app in
~/.local/share/claude-pl (on Windows: %LOCALAPPDATA%\\claude-pl), adds the
add-on that translates the interface, and adds a "Claude PL" entry to the
application menu (on Windows: the Start menu). The original Claude
installation is not changed.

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

ADDON_VERSION = '1.4.4'
HERE = os.path.dirname(os.path.abspath(__file__))
EXTENSION_SRC = os.path.join(HERE, 'extension')
EXTENSION_FILES = ['loader.cjs', 'native-menu.cjs', 'native-labels.json', 'addon-preload.cjs']
SOURCE_CANDIDATES = ['/usr/lib/claude-desktop', '/opt/claude-desktop', '/opt/Claude', '/usr/lib/claude']
MARKER = 'claude-pl-extension'
HOOK = ('try{require(require("path").join(process.resourcesPath,"claude-pl-extension","loader.cjs"))}'
        'catch(_){console.warn("Claude PL: the add-on could not be loaded.")}\n')
KEEP_VERSIONS = 2
WINDOWS = sys.platform == 'win32'
# Windows: the Microsoft Store package and the older per-user (Squirrel) install.
# Claude as an MSIX package: from the Microsoft Store (AnthropicPBC.Claude), or from claude.com
# and winget (Claude, family Claude_pzs8sxrjxfjjc). Both are Anthropic's.
APPX_FAMILIES = {'AnthropicPBC.Claude': 'AnthropicPBC.Claude_fnn82j28hfe8t', 'Claude': 'Claude_pzs8sxrjxfjjc'}
SHORTCUT_NAME = 'Claude PL.lnk'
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
        'linux_only': 'the installer only works on Linux and Windows.',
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
        'h_install_claude': 'Windows: if the official Claude app is missing, install it first (winget, '
                            'or the Microsoft Store page)',
        'claude_missing': 'The official Claude app is not installed. Installing it first...',
        'claude_winget': 'Installing Claude from Anthropic with winget (package Anthropic.Claude). '
                         'This may take a few minutes...',
        'claude_store': 'Opening the Claude page in the Microsoft Store: '
                        'click Get or Install there. Waiting for the installation (up to 15 minutes)...',
        'claude_installed': 'Claude {version} is installed.',
        'claude_not_installed': 'the official Claude app was not installed, so Claude PL cannot be installed. '
                                'Install Claude from the Microsoft Store or claude.com/download, then try again.',
        'main_done': '\nDone. The regular "Claude" entry in the application menu now starts Claude with '
                     'the Polish add-on. Quit Claude with Ctrl+Q and start it again to switch.',
        'main_path': '{wrapper} must come before /usr/bin in PATH (it does on most systems via ~/.profile).',
        'up_to_date': 'Claude PL is up to date.',
        'win_done': '\nDone. Start "Claude PL" from the Start menu.',
        'win_quit_first': 'If Claude PL is already running, quit it first (tray icon → Quit).',
        'win_main_done': '\nDone. "Claude PL" in the Start menu starts Claude with the Polish add-on, on the '
                         'same profile as the official app (one sign-in, the same chats). It rebuilds the copy '
                         'by itself after a Claude update. Quit the official Claude first (tray icon → Quit): '
                         'only one of them can run at a time.',
        'no_exe_hash': 'the app.asar checksum was not found in claude.exe; this Claude version is not supported.',
        'in_use': 'Claude PL is running, so its copy was left in {path}. Quit it and run the uninstall again.',
        'outside': 'The installer was started from inside a Store app (for example from Claude), where Windows '
                   'redirects AppData. Running it again outside that app...',
        'still_packaged': 'the installer could not leave the container of the Store app. Run claude-pl-setup.exe '
                          'yourself, from File Explorer.',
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
        'linux_only': 'instalator działa tylko na Linuksie i Windows.',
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
        'h_install_claude': 'Windows: jeśli brakuje oficjalnej aplikacji Claude, najpierw ją zainstaluj (winget '
                            'albo strona w Microsoft Store)',
        'claude_missing': 'Oficjalna aplikacja Claude nie jest zainstalowana. Najpierw ją instaluję...',
        'claude_winget': 'Instalowanie Claude od Anthropic przez winget (pakiet Anthropic.Claude). '
                         'To może potrwać kilka minut...',
        'claude_store': 'Otwieram stronę Claude w Microsoft Store: '
                        'kliknij tam Pobierz lub Zainstaluj. Czekam na instalację (do 15 minut)...',
        'claude_installed': 'Claude {version} jest zainstalowany.',
        'claude_not_installed': 'oficjalna aplikacja Claude nie została zainstalowana, więc nie można zainstalować '
                                'Claude PL. Zainstaluj Claude z Microsoft Store lub claude.com/download '
                                'i spróbuj ponownie.',
        'main_done': '\nGotowe. Zwykły skrót „Claude” w menu aplikacji uruchamia teraz Claude z polskim '
                     'dodatkiem. Zamknij Claude przez Ctrl+Q i uruchom go ponownie, aby przełączyć.',
        'main_path': '{wrapper} musi być w PATH przed /usr/bin (zwykle jest, dzięki ~/.profile).',
        'up_to_date': 'Claude PL jest aktualny.',
        'win_done': '\nGotowe. Uruchom „Claude PL” z menu Start.',
        'win_quit_first': 'Jeśli Claude PL już działa, zamknij go najpierw (ikona w zasobniku → Zakończ).',
        'win_main_done': '\nGotowe. „Claude PL” w menu Start uruchamia Claude z polskim dodatkiem na tym samym '
                         'profilu co oficjalna aplikacja (jedno logowanie, te same czaty). Po aktualizacji '
                         'Claude sam przebuduje kopię. Zamknij najpierw oficjalnego Claude (ikona w zasobniku → '
                         'Zakończ): naraz może działać tylko jeden z nich.',
        'no_exe_hash': 'w claude.exe nie znaleziono sumy kontrolnej app.asar; ta wersja Claude nie jest obsługiwana.',
        'in_use': 'Claude PL działa, więc jego kopia została w {path}. Zamknij go i uruchom odinstalowanie ponownie.',
        'outside': 'Instalator uruchomiono z wnętrza aplikacji ze Sklepu (np. z Claude), gdzie Windows przekierowuje '
                   'AppData. Uruchamiam go ponownie poza tą aplikacją...',
        'still_packaged': 'instalator nie mógł wyjść z kontenera aplikacji ze Sklepu. Uruchom claude-pl-setup.exe '
                          'samodzielnie, z Eksploratora plików.',
    },
}
def system_language():
    if any(os.environ.get(v, '').lower().startswith('pl') for v in ('LC_ALL', 'LC_MESSAGES', 'LANG')):
        return 'pl'
    if sys.platform == 'win32':
        import locale
        if (locale.getlocale()[0] or '').lower().startswith(('pl', 'polish')):
            return 'pl'
    return 'en'


LANG = system_language()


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


def powershell(script, env=None):
    """Run a PowerShell script on Windows and return its output (empty on failure)."""
    try:
        result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                                capture_output=True, text=True, env=env, timeout=120,
                                creationflags=0x08000000)  # CREATE_NO_WINDOW
        return result.stdout.strip() if result.returncode == 0 else ''
    except (OSError, subprocess.SubprocessError):
        return ''


def appx_package():
    """InstallLocation and PackageFamilyName of Claude installed as a package, or (None, None)."""
    names = ', '.join(f"'{name}'" for name in APPX_FAMILIES)
    families = ', '.join(f"'{family}'" for family in APPX_FAMILIES.values())
    out = powershell(f"$p = {names} | ForEach-Object {{ Get-AppxPackage -Name $_ }} | "
                     f"Where-Object {{ $_.PackageFamilyName -in @({families}) }} | Sort-Object Version -Descending | "
                     "Select-Object -First 1; if ($p) { $p.InstallLocation; $p.PackageFamilyName }")
    lines = out.splitlines()
    return (lines[0].strip(), lines[1].strip()) if len(lines) >= 2 else (None, None)


def source_candidates():
    if not WINDOWS:
        return SOURCE_CANDIDATES
    location, _ = appx_package()
    candidates = [os.path.join(location, 'app'), location] if location else []
    squirrel = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'AnthropicClaude')
    if os.path.isdir(squirrel):
        candidates += sorted((os.path.join(squirrel, d) for d in os.listdir(squirrel) if d.startswith('app-')),
                             reverse=True)
    return candidates


def app_executable():
    return 'claude.exe' if WINDOWS else 'claude-desktop'


def detect_source():
    """The official Claude app's folder, or None when it is not installed."""
    for path in source_candidates():
        if path and os.path.isfile(os.path.join(path, 'resources', 'app.asar')) and \
                os.path.isfile(os.path.join(path, app_executable())):
            return os.path.realpath(path)
    return None


def find_source(explicit):
    if explicit:
        if os.path.isfile(os.path.join(explicit, 'resources', 'app.asar')) and \
                os.path.isfile(os.path.join(explicit, app_executable())):
            return os.path.realpath(explicit)
        fail(t('bad_source', path=explicit))
    return detect_source() or fail(t('no_source'))


WINGET_ID = 'Anthropic.Claude'
STORE_PAGE = 'ms-windows-store://pdp/?ProductId=9P6K58THS811'


def winget_path():
    found = shutil.which('winget')
    if found:
        return found
    alias = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'WindowsApps', 'winget.exe')
    return alias if os.path.isfile(alias) else None


def wait_for_source(seconds):
    """Poll until the official Claude app shows up, for at most `seconds`."""
    import time
    deadline = time.monotonic() + seconds
    while True:
        source = detect_source()
        if source or time.monotonic() >= deadline:
            return source
        time.sleep(5)


def install_official_claude():
    """Windows: install the official Claude app from Anthropic and return its folder.

    winget installs the Anthropic.Claude package (Anthropic's own installer from
    downloads.claude.ai) without asking anything. Without winget, or when it fails,
    the Claude page in the Microsoft Store opens and the installer waits for it.
    """
    print(t('claude_missing'), flush=True)
    winget = winget_path()
    if winget:
        print(t('claude_winget'), flush=True)
        try:
            process = subprocess.Popen(
                [winget, 'install', '--id', WINGET_ID, '--exact', '--source', 'winget', '--silent',
                 '--accept-package-agreements', '--accept-source-agreements', '--disable-interactivity'],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf8', errors='replace',
                creationflags=0x08000000, env=child_environment())
            for line in process.stdout:
                # winget draws progress bars with \r and block characters; keep the readable lines.
                line = line.split('\r')[-1].strip()
                if line and any(c.isalpha() for c in line) and not set(line) & set('█▒'):
                    print('  ' + line, flush=True)
            process.wait(timeout=1800)
        except (OSError, subprocess.SubprocessError) as error:
            print(f'  winget: {error}', flush=True)
        source = wait_for_source(120)
        if source:
            print(t('claude_installed', version=app_version(source)), flush=True)
            return source
    try:
        os.startfile(STORE_PAGE)
    except OSError:
        fail(t('claude_not_installed'))
    print(t('claude_store'), flush=True)
    source = wait_for_source(15 * 60)
    if not source:
        fail(t('claude_not_installed'))
    print(t('claude_installed', version=app_version(source)), flush=True)
    return source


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
    """Size and mtime of the official app.asar, as `stat -c '%s %Y'` prints them.

    On Windows the folder is part of the stamp too: a Store update installs
    Claude into a new versioned folder.
    """
    st = os.stat(os.path.join(source, 'resources', 'app.asar'))
    stamp = f'{st.st_size} {int(st.st_mtime)}'
    return f'{source}|{stamp}' if WINDOWS else stamp


def asar_header_hash(path):
    """SHA-256 of the asar header JSON, as Electron's embedded asar integrity check computes it."""
    with open(path, 'rb') as f:
        head = f.read(16)
        json_size = struct.unpack('<I', head[12:16])[0]
        return hashlib.sha256(f.read(json_size)).hexdigest()


def update_exe_integrity(exe, old, new):
    """Windows: claude.exe embeds the app.asar header hash (EnableEmbeddedAsarIntegrityValidation).

    The copy's exe gets the hash of the patched header, in place: both are 64 hex digits.
    """
    with open(exe, 'rb') as f:
        data = f.read()
    if data.count(old.encode('ascii')) != 1:
        fail(t('no_exe_hash'))
    temporary = exe + '.claude-pl.tmp'
    with open(temporary, 'wb') as f:
        f.write(data.replace(old.encode('ascii'), new.encode('ascii')))
    os.replace(temporary, exe)


def start_menu_shortcut():
    return os.path.join(os.environ.get('APPDATA', ''), 'Microsoft', 'Windows', 'Start Menu', 'Programs',
                        SHORTCUT_NAME)


def write_shortcut(path, target, arguments, icon, description):
    env = dict(os.environ, CPL_LNK=path, CPL_TARGET=target, CPL_ARGS=arguments, CPL_ICON=icon,
               CPL_DESC=description, CPL_DIR=os.path.dirname(target))
    powershell('$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:CPL_LNK); '
               '$s.TargetPath = $env:CPL_TARGET; $s.Arguments = $env:CPL_ARGS; '
               '$s.IconLocation = $env:CPL_ICON + ",0"; $s.Description = $env:CPL_DESC; '
               '$s.WorkingDirectory = $env:CPL_DIR; $s.Save(); "ok"', env=env)


def windows_main_profile():
    """The official Claude's data folder.

    Claude installed as a package keeps it in %LOCALAPPDATA%\\Claude-Data\\<package family>, also
    before its first start (right after the installer has installed Claude); the older
    per-user install uses %APPDATA%\\Claude.
    """
    _, family = appx_package()
    if family:
        return os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Claude-Data', family.lower())
    return os.path.join(os.environ.get('APPDATA', ''), 'Claude')


def windows_official_launch(source):
    """How to start the official Claude: through its package when it is a Store app."""
    _, family = appx_package()
    if family and 'WindowsApps' in source:
        return f'shell:AppsFolder\\{family}!Claude'
    return os.path.join(source, 'claude.exe')


WINDOWS_LAUNCHER = r'''# claude-pl-main-wrapper
# Starts Claude with the Polish add-on (install.py --main on Windows).
# After a Claude update the translated copy is rebuilt first; if anything
# fails, the official Claude starts instead. Remove: install.py --uninstall
import importlib.util, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('claude_pl_installer', os.path.join(BASE, 'installer.py'))
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)
installer.windows_launch(BASE, sys.argv[1:])
'''
LAUNCHER_EXE = 'Claude PL.exe'


def frozen():
    """True when running as the Windows setup program (PyInstaller), not as a .py script."""
    return bool(getattr(sys, 'frozen', False))


OUTSIDE_ENV = 'CLAUDE_PL_OUTSIDE_PACKAGE'


def packaged():
    """True inside an MSIX package's container, e.g. when started from the Store Claude app.

    There Windows redirects writes under AppData to the package's own storage, so a copy
    installed from inside would be invisible to the Start menu and everything else.
    """
    if not WINDOWS:
        return False
    import ctypes
    length = ctypes.c_uint32(0)
    try:
        result = ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(length), None)
    except (AttributeError, OSError):
        return False
    return result != 15700  # APPMODEL_ERROR_NO_PACKAGE


def run_outside_package(argv, wait=True):
    """Start this installer again outside the package (via WMI, whose processes have no package).

    The program is copied to %TEMP%, which Windows does not redirect. With wait, the output
    is shown here and the exit code returned.
    """
    import ctypes
    import tempfile
    folder = os.path.join(tempfile.gettempdir(), 'claude-pl-outside')
    os.makedirs(folder, exist_ok=True)
    if frozen():
        program = os.path.join(folder, 'claude-pl-setup.exe')
        if os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(program):
            shutil.copy2(sys.executable, program)
        command = [program] + list(argv)
    else:
        program = os.path.join(folder, 'claude-pl-install.py')
        with open(program, 'w', encoding='utf8') as f:
            f.write(standalone_installer())
        command = [sys.executable, program] + list(argv)
    log = os.path.join(folder, f'output-{os.getpid()}.log')
    line = subprocess.list2cmdline(command)
    shell = f'cmd.exe /d /s /c "set {OUTSIDE_ENV}=1&& set PYTHONUTF8=1&& {line} > "{log}" 2>&1"'
    out = powershell('$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments '
                     '@{ CommandLine = $env:CPL_CMD; CurrentDirectory = $env:CPL_DIR }; '
                     '"$($r.ReturnValue) $($r.ProcessId)"',
                     env=dict(os.environ, CPL_CMD=shell, CPL_DIR=folder))
    parts = out.split()
    if len(parts) != 2 or parts[0] != '0':
        fail(t('still_packaged'))
    if not wait:
        return 0
    kernel32 = ctypes.windll.kernel32
    kernel32.OpenProcess.restype = ctypes.c_void_p
    handle = kernel32.OpenProcess(0x00100000 | 0x1000, False, int(parts[1]))  # SYNCHRONIZE, QUERY_LIMITED
    if not handle:
        fail(t('still_packaged'))
    try:
        kernel32.WaitForSingleObject(handle, 0xFFFFFFFF)
        code = ctypes.c_uint32(1)
        kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
    finally:
        kernel32.CloseHandle(handle)
    try:
        with open(log, encoding='utf8', errors='replace') as f:
            sys.stdout.write(f.read())
        os.remove(log)
    except OSError:
        pass
    return code.value


def child_environment():
    """This process's environment without what the PyInstaller setup program adds to it.

    The bootloader sets _PYI_* and points TCL_LIBRARY/TK_LIBRARY into its temporary
    folder, which is deleted on exit. Passed on to Claude, they would reach every
    terminal and tool in it, break tkinter there and confuse other PyInstaller programs.
    """
    env = dict(os.environ)
    bundle = os.path.normcase(getattr(sys, '_MEIPASS', '') or '')
    for key in list(env):
        if key.upper().startswith('_PYI_') or key.upper() == '_MEIPASS2':
            del env[key]
        elif key.upper() in ('TCL_LIBRARY', 'TK_LIBRARY') and (
                (bundle and os.path.normcase(env[key]).startswith(bundle)) or not os.path.isdir(env[key])):
            del env[key]
    return env


def start_official(official, extra=()):
    if official and official.startswith('shell:'):
        subprocess.Popen(['explorer.exe', official], env=child_environment())
    elif official:
        subprocess.Popen([official] + list(extra), creationflags=0x00000008, env=child_environment())


def windows_launch(base, extra):
    """--main on Windows: rebuild the copy if Claude changed, then start it (or the official app)."""
    import contextlib
    import msvcrt
    base = os.path.abspath(base)
    detached = 0x00000008  # DETACHED_PROCESS
    try:
        with open(os.path.join(base, '.update.lock'), 'a+') as lock:
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            with open(os.path.join(base, 'update.log'), 'w', encoding='utf8') as log,                     contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                try:
                    main(['--main', '--if-changed', '--base', base])
                except SystemExit:
                    pass
    except Exception:
        pass
    info = {}
    try:
        with open(os.path.join(base, 'installation.json'), encoding='utf8') as f:
            info = json.load(f)
        with open(os.path.join(base, 'source-stamp'), encoding='utf8') as f:
            saved = f.read().strip()
        exe = os.path.join(info['copy'], 'claude.exe')
        if source_stamp(find_source(None)) == saved and os.path.isfile(exe):
            subprocess.Popen([exe, '--user-data-dir=' + info['profile']] + list(extra), creationflags=detached,
                             env=child_environment())
            return
    except (Exception, SystemExit):
        pass
    start_official(info.get('official'), extra)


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
    if WINDOWS and args.install_claude and not args.source and not detect_source():
        install_official_claude()
    source = find_source(args.source)
    base = os.path.abspath(os.path.expanduser(args.base))
    stamp_file = os.path.join(base, 'source-stamp')
    launcher = os.path.join(base, 'claude-pl.pyw' if WINDOWS else 'claude-pl')
    installed = os.path.join(base, 'installation.json') if WINDOWS else launcher
    if args.if_changed and os.path.isfile(installed):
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
        asar = os.path.join(target, 'resources', 'app.asar')
        old_hash = asar_header_hash(asar)
        main, changed = patch_asar(asar)
        if WINDOWS and changed:
            update_exe_integrity(os.path.join(target, 'claude.exe'), old_hash, asar_header_hash(asar))
        extension = os.path.join(target, 'resources', 'claude-pl-extension')
        os.makedirs(extension, exist_ok=True)
        for name in EXTENSION_FILES:
            with open(os.path.join(extension, name), 'wb') as f:
                f.write(extension_file(name))
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    print(t('hooked', main=main))
    if WINDOWS:
        finish_windows(args, base, source, version, target, stamp, launcher, stamp_file, versions)
        return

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

    remove_old_copies(versions, target)

    if args.main:
        print(t('main_done'))
        print(t('main_path', wrapper=wrapper))
    else:
        print(t('done'))
        print(f'  {launcher}')
        print(t('quit_first'))
    print(t('language'))


def finish_windows(args, base, source, version, target, stamp, launcher, stamp_file, versions):
    profile = windows_main_profile() if args.main else os.path.join(base, 'profile')
    preferences = os.path.join(base, 'preferences.json')
    if not os.path.exists(preferences):
        write_file(preferences, json.dumps({'mode': 'pl'}) + '\n')
    write_file(os.path.join(base, 'installation.json'), json.dumps({
        'source': source, 'source_version': version, 'copy': target, 'profile': profile,
        'official': windows_official_launch(source), 'addon_version': ADDON_VERSION,
        'installed': stamp, 'main': bool(args.main), 'format': 2}, indent=2) + '\n')
    write_file(stamp_file, source_stamp(source) + '\n')
    exe = os.path.join(target, 'claude.exe')
    shortcut = start_menu_shortcut()
    launcher_exe = os.path.join(base, LAUNCHER_EXE)
    if args.main and frozen():
        # The setup program doubles as the launcher: no Python needed.
        if os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(launcher_exe):
            shutil.copy2(sys.executable, launcher_exe + '.tmp')
            os.replace(launcher_exe + '.tmp', launcher_exe)
        for stale in (launcher, os.path.join(base, 'installer.py')):
            if os.path.exists(stale):
                os.remove(stale)
        if not args.no_desktop:
            write_shortcut(shortcut, launcher_exe, '--launch', exe, MESSAGES[LANG]['comment'])
    elif args.main:
        write_file(os.path.join(base, 'installer.py'), standalone_installer())
        write_file(launcher, WINDOWS_LAUNCHER)
        pythonw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
        if not os.path.isfile(pythonw):
            pythonw = sys.executable
        if not args.no_desktop:
            write_shortcut(shortcut, pythonw, f'"{launcher}"', exe, MESSAGES[LANG]['comment'])
    else:
        if os.path.exists(launcher):
            os.remove(launcher)
        os.makedirs(profile, exist_ok=True)
        if not args.no_desktop:
            write_shortcut(shortcut, exe, f'"--user-data-dir={profile}"', exe, MESSAGES[LANG]['comment'])
    remove_old_copies(versions, target)
    if args.main:
        print(t('win_main_done'))
    else:
        print(t('win_done'))
        print(t('win_quit_first'))
    print(t('language'))


def remove_copy(path):
    """Delete a copy of the app, but on Windows never one that is running.

    Windows cannot delete files in use, so rmtree would remove everything else and leave
    the running Claude PL broken. Renaming the folder fails while any file in it is open,
    so the folder is renamed first and deleted only if that worked. Returns False if kept.
    """
    if not WINDOWS:
        shutil.rmtree(path, ignore_errors=True)
        return True
    doomed = f'{path}.delete-{os.getpid()}'
    try:
        os.rename(path, doomed)
    except OSError:
        return False
    shutil.rmtree(doomed, ignore_errors=True)
    return True


def remove_old_copies(versions, target):
    """Keep only the newest copies (and never the one just made, nor one in use)."""
    for name in os.listdir(versions):
        if '.delete-' in name:  # left over from an earlier, interrupted removal
            shutil.rmtree(os.path.join(versions, name), ignore_errors=True)
    # Newest first, by the install time in the name (<version>-<YYYYmmddHHMMSS>): a folder's
    # mtime changes when files in it are removed, so it cannot be trusted.
    copies = sorted((d for d in os.listdir(versions)
                     if os.path.isdir(os.path.join(versions, d)) and '.delete-' not in d),
                    key=lambda d: d.rsplit('-', 1)[-1], reverse=True)
    for old in copies[KEEP_VERSIONS:]:
        if os.path.join(versions, old) != target:
            remove_copy(os.path.join(versions, old))


def uninstall(args):
    base = os.path.abspath(os.path.expanduser(args.base))
    if WINDOWS:
        if os.path.exists(start_menu_shortcut()):
            os.remove(start_menu_shortcut())
    desktop = os.path.expanduser('~/.local/share/applications/claude-pl.desktop')
    if os.path.exists(desktop):
        os.remove(desktop)
    if our_wrapper(os.path.expanduser(WRAPPER)):
        os.remove(os.path.expanduser(WRAPPER))
    versions = os.path.join(base, 'versions')
    kept = [d for d in (os.listdir(versions) if os.path.isdir(versions) else [])
            if not remove_copy(os.path.join(versions, d))]
    if kept:
        print(t('in_use', path=os.path.join(versions, kept[0])))
    elif os.path.isdir(versions):
        shutil.rmtree(versions, ignore_errors=True)
    for name in ['claude-pl', 'claude-pl.pyw', 'installation.json', 'installer.py', 'source-stamp',
                 'update.log', '.update.lock', LAUNCHER_EXE]:
        if os.path.exists(os.path.join(base, name)):
            try:
                os.remove(os.path.join(base, name))
            except OSError:  # Windows: the launcher may be running
                pass
    if args.purge and kept:
        return  # never rmtree a running copy; in_use already says what to do
    if args.purge:
        shutil.rmtree(base, ignore_errors=True)
        print(t('removed_all'))
    else:
        print(t('removed', path=base))
        print(t('purge_hint'))


def main(argv=None):
    global LANG
    argv = sys.argv[1:] if argv is None else list(argv)
    if '--lang' in argv[:-1]:
        requested = argv[argv.index('--lang') + 1]
        if requested in MESSAGES:
            LANG = requested
    parser = argparse.ArgumentParser(description=t('help'))
    parser.add_argument('--source', help=t('h_source'))
    default_base = os.path.join(os.environ.get('LOCALAPPDATA', '~'), 'claude-pl') if WINDOWS         else '~/.local/share/claude-pl'
    parser.add_argument('--base', default=default_base, help=t('h_base'))
    parser.add_argument('--no-desktop', action='store_true', help=t('h_no_desktop'))
    parser.add_argument('--uninstall', action='store_true', help=t('h_uninstall'))
    parser.add_argument('--purge', action='store_true', help=t('h_purge'))
    parser.add_argument('--lang', choices=sorted(MESSAGES), help=t('h_lang'))
    parser.add_argument('--main', action='store_true', help=t('h_main'))
    parser.add_argument('--if-changed', action='store_true', help=t('h_if_changed'))
    parser.add_argument('--install-claude', action='store_true', help=t('h_install_claude'))
    args = parser.parse_args(argv)
    if sys.platform not in ('linux', 'win32'):
        fail(t('linux_only'))
    if not WINDOWS and os.geteuid() == 0:
        fail(t('no_root'))
    if packaged():
        if os.environ.get(OUTSIDE_ENV):
            fail(t('still_packaged'))
        print(t('outside'))
        sys.exit(run_outside_package(argv))
    uninstall(args) if args.uninstall else install(args)


if __name__ == '__main__':
    main()
