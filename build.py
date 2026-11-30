#!/usr/bin/env python3
"""Buduje dodatek Claude PL ze źródeł w src/.

  extension/                 — gotowe pliki dodatku (używane przez install.py z repozytorium)
  dist/claude-pl-install.py  — instalator w jednym pliku, z wbudowanym dodatkiem (do Releases)

Słownik tłumaczeń: src/code-dict.json (angielski tekst → polski).
"""
import base64
import json
import os
import shutil
import subprocess
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
EXT = os.path.join(HERE, 'extension')
DIST = os.path.join(HERE, 'dist')


def read(name):
    with open(os.path.join(SRC, name), encoding='utf8') as f:
        return f.read()


def build_preload():
    base = read('addon-preload.base.cjs')
    dictionary = json.loads(read('code-dict.json'))
    # 1. Polish language tile in Claude's language grid.
    start = base.index('  function renderLanguagePickers() {')
    end = base.index('  let sidebar = null;')
    base = base[:start] + read('langpicker.js') + '\n' + base[end:]
    # 2. Dictionary as the second line.
    first = base.index('\n') + 1
    line = 'globalThis.__claudePLCode = Object.freeze(' + \
        json.dumps(dictionary, ensure_ascii=False, separators=(',', ':'), sort_keys=True) + ');\n'
    base = base[:first] + line + base[first:]
    # 3. Translator for the rest of the interface.
    anchor = "  console.info('ClaudePL:UI:ready');"
    if base.count(anchor) != 1:
        raise SystemExit('Nie znaleziono miejsca wstawienia w addon-preload.base.cjs')
    return base.replace(anchor, read('codeui.js') + anchor), len(dictionary)


def main():
    os.makedirs(EXT, exist_ok=True)
    preload, count = build_preload()
    with open(os.path.join(EXT, 'addon-preload.cjs'), 'w', encoding='utf8') as f:
        f.write(preload)
    for name in ['loader.cjs', 'native-menu.cjs', 'native-labels.json']:
        shutil.copyfile(os.path.join(SRC, name), os.path.join(EXT, name))
    if shutil.which('node'):
        for name in ['addon-preload.cjs', 'loader.cjs', 'native-menu.cjs']:
            subprocess.run(['node', '--check', os.path.join(EXT, name)], check=True)
    # Single-file installer with the add-on embedded.
    files = {}
    for name in sorted(os.listdir(EXT)):
        with open(os.path.join(EXT, name), 'rb') as f:
            files[name] = base64.b64encode(zlib.compress(f.read(), 9)).decode('ascii')
    with open(os.path.join(HERE, 'install.py'), encoding='utf8') as f:
        installer = f.read()
    marker = 'EMBEDDED = {}'
    if installer.count(marker) != 1:
        raise SystemExit('install.py nie zawiera znacznika EMBEDDED = {}')
    installer = installer.replace(marker, 'EMBEDDED = ' + json.dumps(files, indent=0))
    os.makedirs(DIST, exist_ok=True)
    target = os.path.join(DIST, 'claude-pl-install.py')
    with open(target, 'w', encoding='utf8') as f:
        f.write(installer)
    os.chmod(target, 0o755)
    print(f'Zbudowano dodatek ({count} tłumaczeń) i {os.path.relpath(target, HERE)}')


if __name__ == '__main__':
    main()
