"""Claude PL — Windows setup program (built into claude-pl-setup.exe by windows/build_exe.py).

Double-click: a window that installs, updates or removes Claude PL and starts it.
`--launch [args]`: the Start menu shortcut of an --main install; rebuilds the
copy after a Claude update and starts it, with no window of its own.
Any other arguments are passed to the installer as on the command line.
"""
import os
import queue
import subprocess
import sys
import threading

import claude_pl_install as installer  # dist/claude-pl-install.py, add-on embedded


def official_processes(source):
    """PIDs of the official Claude (started from its own folder), not of the copy."""
    script = ("Get-Process claude -ErrorAction SilentlyContinue | "
              "Where-Object { $_.Path -and $_.Path.StartsWith($env:CPL_SOURCE, "
              "[StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { $_.Id }")
    out = installer.powershell(script, env=dict(os.environ, CPL_SOURCE=source))
    return [int(line) for line in out.split() if line.strip().isdigit()]


def installed_info():
    import json
    try:
        with open(os.path.join(default_base(), 'installation.json'), encoding='utf8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def default_base():
    return os.path.join(os.environ.get('LOCALAPPDATA', ''), 'claude-pl')


class Writer:
    def __init__(self, sink):
        self.sink = sink

    def write(self, text):
        self.sink.put(text)

    def flush(self):
        pass


def gui():
    import tkinter as tk
    from tkinter import messagebox, ttk

    root = tk.Tk()
    root.title('Claude PL — instalator')
    root.geometry('620x470')
    root.minsize(520, 400)
    frame = ttk.Frame(root, padding=16)
    frame.pack(fill='both', expand=True)

    ttk.Label(frame, text='Claude PL', font=('Segoe UI', 16, 'bold')).pack(anchor='w')
    ttk.Label(frame, wraplength=580, justify='left', text=(
        'Nieoficjalne polskie tłumaczenie aplikacji Claude Desktop (wersja ' + installer.ADDON_VERSION + '). '
        'Instalator robi kopię Twojej aplikacji Claude z polskim dodatkiem i dodaje do menu Start skrót '
        '„Claude PL”. Oficjalna aplikacja zostaje bez zmian. To nie jest produkt Anthropic.')).pack(anchor='w', pady=(4, 10))

    # Not root.busy: since Python 3.13 that is Tk's own busy() method, always true.
    state = {'source': installer.detect_source(), 'installed_claude': False, 'busy': False}

    def source_text():
        if state['source']:
            return f'Znaleziony Claude: {installer.app_version(state["source"])}'
        return ('Nie znaleziono oficjalnej aplikacji Claude. Instalator najpierw ją zainstaluje '
                '(pakiet od Anthropic przez winget albo Microsoft Store), a potem Claude PL.')
    status = ttk.Label(frame, text=source_text(), wraplength=580, justify='left')
    status.pack(anchor='w')

    info = installed_info()
    mode = tk.StringVar(value='separate' if info and not info.get('main') else 'main')
    box = ttk.LabelFrame(frame, text='Tryb', padding=8)
    box.pack(fill='x', pady=8)
    ttk.Radiobutton(box, variable=mode, value='main', text=(
        'Ten sam profil co Claude (zalecane): jedno logowanie, te same czaty i sesje')).pack(anchor='w')
    ttk.Radiobutton(box, variable=mode, value='separate', text=(
        'Osobna aplikacja z własnym profilem (trzeba zalogować się osobno)')).pack(anchor='w')

    log = tk.Text(frame, height=9, wrap='word', state='disabled', font=('Consolas', 9))
    log.pack(fill='both', expand=True, pady=(4, 8))
    buttons = ttk.Frame(frame)
    buttons.pack(fill='x')
    install_button = ttk.Button(buttons, text='Zaktualizuj' if info else 'Zainstaluj')
    launch_button = ttk.Button(buttons, text='Uruchom Claude PL')
    uninstall_button = ttk.Button(buttons, text='Odinstaluj')
    install_button.pack(side='left')
    launch_button.pack(side='left', padx=8)
    uninstall_button.pack(side='left')
    ttk.Button(buttons, text='Zamknij', command=root.destroy).pack(side='right')

    output = queue.Queue()

    def refresh():
        present = installed_info() is not None
        busy = state['busy']
        label = 'Zaktualizuj' if present else 'Zainstaluj'
        if not state['source']:
            label = 'Zainstaluj Claude i Claude PL'
        install_button.configure(text=label, state='disabled' if busy else 'normal')
        launch_button.configure(state='normal' if present and not busy else 'disabled')
        uninstall_button.configure(state='normal' if present and not busy else 'disabled')

    def pump():
        try:
            while True:
                text = output.get_nowait()
                log.configure(state='normal')
                log.insert('end', text)
                log.see('end')
                log.configure(state='disabled')
        except queue.Empty:
            pass
        root.after(100, pump)

    def run(argv, done=None):
        state['busy'] = True
        refresh()

        def work():
            ok = True
            old = sys.stdout, sys.stderr
            sys.stdout = sys.stderr = Writer(output)
            try:
                installer.main(argv)
            except SystemExit as error:
                ok = not error.code
            except Exception as error:  # show it rather than vanish
                ok = False
                output.put(f'\nBłąd: {error}\n')
            finally:
                sys.stdout, sys.stderr = old
            root.after(0, lambda: finished(ok, done))
        threading.Thread(target=work, daemon=True).start()

    def finished(ok, done):
        state['busy'] = False
        if not state['source']:
            state['source'] = installer.detect_source()
            state['installed_claude'] = bool(state['source'])
            status.configure(text=source_text())
        refresh()
        if ok and done:
            done()
        elif not ok:
            messagebox.showerror('Claude PL', 'Coś poszło nie tak. Szczegóły są w oknie powyżej.')

    def do_install():
        argv = ['--lang', 'pl', '--install-claude'] + (['--main'] if mode.get() == 'main' else [])
        if state['source']:
            output.put('Kopiowanie aplikacji Claude (około 800 MB), to może potrwać minutę...\n')
        run(argv, done=lambda: messagebox.askyesno(
            'Claude PL', 'Gotowe. Uruchomić teraz Claude PL?') and do_launch())

    def do_launch():
        current = installed_info()
        if not current:
            messagebox.showerror('Claude PL', 'Claude PL nie jest zainstalowany.')
            return
        source = state['source']
        if current.get('main') and source:
            # Only the shared profile needs the official app closed. A Claude the installer
            # has just installed (and its installer started) is closed without asking.
            running = official_processes(source)
            if running:
                if not state['installed_claude'] and not messagebox.askyesno('Claude PL', (
                        'Oficjalny Claude jest teraz uruchomiony. Na tym samym profilu może działać tylko '
                        'jeden z nich.\n\nZamknąć oficjalnego Claude i uruchomić Claude PL? Trwające '
                        'odpowiedzi i zadania w Claude zostaną przerwane.')):
                    return
                for pid in running:
                    subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True,
                                   creationflags=0x08000000)
        output.put('Uruchamianie Claude PL...\n')
        if current.get('main'):
            # What the Start menu shortcut does, with a clean environment for Claude.
            threading.Thread(target=installer.windows_launch, args=(default_base(), []), daemon=True).start()
        else:
            subprocess.Popen([os.path.join(current['copy'], 'claude.exe'), '--user-data-dir=' + current['profile']],
                             creationflags=0x00000008, env=installer.child_environment())

    def do_uninstall():
        if not messagebox.askyesno('Claude PL', (
                'Usunąć Claude PL? Oficjalna aplikacja Claude i Twoje dane logowania zostaną.')):
            return
        run(['--lang', 'pl', '--uninstall'])

    install_button.configure(command=do_install)
    launch_button.configure(command=do_launch)
    uninstall_button.configure(command=do_uninstall)
    refresh()
    pump()
    root.mainloop()


def main():
    args = sys.argv[1:]
    if installer.packaged() and not os.environ.get(installer.OUTSIDE_ENV):
        # Started from inside a Store app (e.g. by Claude itself): Windows would redirect
        # AppData into that app's storage. Start again outside it, without waiting.
        import tempfile
        log = os.path.join(tempfile.gettempdir(), 'claude-pl-setup-error.log')
        with open(log, 'w', encoding='utf8') as sys.stdout:
            sys.stderr = sys.stdout
            print(f'argv: {sys.argv}; inside a Store app container, starting again outside it')
            installer.run_outside_package(args, wait=False)
            print('started outside')
        return
    if args[:1] == ['--launch']:
        installer.windows_launch(os.path.dirname(os.path.abspath(sys.executable)), args[1:])
    elif args:
        installer.main(args)
    else:
        gui()


def report_crash():
    """The setup program has no console: keep the error in %TEMP%\\claude-pl-setup-error.log."""
    import tempfile
    import traceback
    path = os.path.join(tempfile.gettempdir(), 'claude-pl-setup-error.log')
    try:
        with open(path, 'w', encoding='utf8') as f:
            f.write(f'argv: {sys.argv}\n')
            traceback.print_exc(file=f)
    except OSError:
        pass
    return path


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        path = report_crash()
        if not sys.argv[1:]:
            try:
                from tkinter import messagebox
                messagebox.showerror('Claude PL', f'Instalator napotkał błąd. Szczegóły: {path}')
            except Exception:
                pass
        sys.exit(1)
