# Claude PL

![Claude PL — Claude Desktop in Polish](.github/social-preview.png)

**English** | [Polski](README.pl.md)

An unofficial Polish translation of the **Claude Desktop** app for Linux and Windows, including Claude Code (the Code tab) and Settings.

[![Latest release](https://img.shields.io/github/v/release/DamJanJot/claude-pl)](https://github.com/DamJanJot/claude-pl/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> **This is not an Anthropic product.** It is not affiliated with or endorsed by Anthropic. The repository contains no Claude app files; the installer works on your own official Claude Desktop installation.

## How it works

The installer makes a **separate copy** of your installed Claude Desktop app in `~/.local/share/claude-pl` (on Windows: `%LOCALAPPDATA%\claude-pl`) and adds a **Claude PL** entry to your application menu (on Windows: the Start menu). Your original Claude stays untouched and keeps working as before.

Inside the copy, a small add-on replaces the English interface text with Polish, right on screen:

- about 3,700 strings: menus, dialogs, buttons, the Code tab, Settings, tooltips,
- text with numbers and dates, e.g. "Resets at 4:00 PM" → "Odnowienie o 16:00",
- the app's native menu (File, Edit, View, Go, Help).

Content is never translated or read. The add-on does not touch your messages, Claude's replies, code, the terminal, text fields or session titles. It runs locally and sends nothing anywhere.

You can switch between Polish and the original English at any time in **Settings → Language**.

## Install

### Linux

Requirements: Linux, the official Claude Desktop app (for example the `claude-desktop` package), and Python 3.

1. Download **`claude-pl-install.py`** from [Releases](https://github.com/DamJanJot/claude-pl/releases/latest).
2. Run it (without `sudo`):

   ```bash
   python3 claude-pl-install.py
   ```

3. Start **Claude PL** from the application menu, sign in, and pick the **Polski** tile in **Settings → Language**.

Or install from the repository:

```bash
git clone https://github.com/DamJanJot/claude-pl.git
python3 claude-pl/install.py
```

The installer speaks Polish if your system language is Polish. Use `--lang en` or `--lang pl` to choose.

### Windows

Requirements: Windows 10 (version 2004 or later) or 11. You do not need to install Claude first: if the official Claude app is missing, the setup program installs it (Anthropic's own package, through winget, or from the Microsoft Store page it opens), then installs Claude PL. The button then reads **Zainstaluj Claude i Claude PL** (Install Claude and Claude PL).

1. Download **`claude-pl-setup.exe`** from [Releases](https://github.com/DamJanJot/claude-pl/releases/latest) and run it. It is not signed, so Windows SmartScreen may warn you: click **More info → Run anyway**. No administrator rights are needed.
2. Pick the mode (**the same profile as Claude** is recommended) and click **Zainstaluj** (Install). The window is in Polish. It copies Claude (about 800 MB), which takes a minute.
3. Click **Uruchom Claude PL** (Start Claude PL) and sign in, if this is a new Claude installation. If the official Claude is running, the setup program offers to quit it first: only one of them can run on the same profile. Later, start **Claude PL** from the Start menu.
4. The interface is in Polish right away. You can switch it in **Settings → Language** (the **Polski** tile).

Run `claude-pl-setup.exe` again to update or remove Claude PL.

With Python 3 you can also use the script, from [Releases](https://github.com/DamJanJot/claude-pl/releases/latest) (`python claude-pl-install.py`, add `--install-claude` to install the official Claude first when it is missing) or from the repository:

```powershell
git clone https://github.com/DamJanJot/claude-pl.git
python claude-pl\install.py
```

The copy lives in `%LOCALAPPDATA%\claude-pl` and takes about 800 MB. Claude on Windows checks its `app.asar` against a checksum stored in `claude.exe`, so the installer updates that checksum in the copy's `claude.exe`. The official app is not changed.

**`--main` on Windows** (`python install.py --main`): "Claude PL" in the Start menu then uses the same profile as the official app (`%LOCALAPPDATA%\Claude-Data`): one sign-in, the same chats and sessions. It rebuilds the copy by itself after a Claude update and starts the official Claude if anything fails. Unlike on Linux, the regular **Claude** tile and `claude://` links still start the official app; start the Polish one from the "Claude PL" shortcut. Quit the official Claude first (tray icon → Quit): only one of them can run at a time.

### One app instead of two (`--main`, Linux)

```bash
python3 install.py --main
```

The regular **Claude** menu entry (and `claude://` links) then starts Claude with the Polish add-on, on the same profile as the official app: one sign-in, the same chats and sessions. The separate "Claude PL" entry goes away. The installer adds a `~/.local/bin/claude-desktop` script that rebuilds the copy on the next start after a Claude update, and starts the official Claude if anything fails. Turn Polish on and off in **Settings → Language**. `--uninstall` removes the script too.

### After a Claude update

Claude PL is a copy of the app as it was when you installed it. After the official Claude updates, run the installer again: it makes a fresh copy from the current version and keeps your sign-in and settings.

### Uninstall

```bash
python3 claude-pl-install.py --uninstall          # keeps the profile (sign-in)
python3 claude-pl-install.py --uninstall --purge  # removes everything
```

On Windows, run the same with `python` instead of `python3`. It also removes the Start menu shortcut.

## Found English text?

[Open an issue](https://github.com/DamJanJot/claude-pl/issues/new/choose) with the English text or a screenshot, or add the translation to `src/code-dict.json` and send a pull request. See [CONTRIBUTING.md](CONTRIBUTING.md).

## For developers

```
src/code-dict.json          dictionary: English text → Polish
src/codeui.js               interface translator, number/date patterns, content protection
src/langpicker.js           the "Polski" tile in the language picker
src/addon-preload.base.cjs  base add-on script (PL/EN switch, sidebar)
src/loader.cjs              loads the add-on in the app's main process
src/native-labels.json      native menu translations
install.py                  installer
build.py                    builds extension/ and dist/claude-pl-install.py
windows/setup_gui.py        Windows setup program (window, Start menu launcher)
windows/build_exe.py        builds dist/claude-pl-setup.exe (needs PyInstaller)
```

After changing anything in `src/`, run `python3 build.py`, then `python3 install.py`.

---

<img width="539" height="380" alt="image" src="https://github.com/user-attachments/assets/d22dde7b-feae-4f7e-97d5-afd1654dac76" />


---


## License

[MIT](LICENSE). Claude and Anthropic are trademarks of Anthropic PBC.
