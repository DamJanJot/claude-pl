"""Build dist/claude-pl-setup.exe, the Windows setup program.

Needs Windows and PyInstaller (pip install pyinstaller). Runs build.py first,
so the add-on embedded in the setup program is current.

  python windows/build_exe.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(ROOT, 'dist')


def clean_environment():
    """Without TCL_LIBRARY/TK_LIBRARY/_PYI_* left over from another PyInstaller program:
    with a stale TCL_LIBRARY, PyInstaller decides tkinter is broken and leaves it out."""
    return {k: v for k, v in os.environ.items()
            if k.upper() not in ('TCL_LIBRARY', 'TK_LIBRARY') and not k.upper().startswith('_PYI_')}


def main():
    if sys.platform != 'win32':
        sys.exit('Build the setup program on Windows.')
    subprocess.run([sys.executable, os.path.join(ROOT, 'build.py')], check=True)
    with tempfile.TemporaryDirectory() as work:
        shutil.copy(os.path.join(DIST, 'claude-pl-install.py'), os.path.join(work, 'claude_pl_install.py'))
        subprocess.run([
            sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--windowed',
            '--name', 'claude-pl-setup', '--paths', work, '--hidden-import', 'claude_pl_install',
            '--distpath', DIST, '--workpath', os.path.join(work, 'build'), '--specpath', work,
            os.path.join(HERE, 'setup_gui.py'),
        ], check=True, env=clean_environment())
    print('Built', os.path.join(DIST, 'claude-pl-setup.exe'))


if __name__ == '__main__':
    main()
