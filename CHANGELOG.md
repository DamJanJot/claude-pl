# Changelog

## 1.4.0 — 2026-12-08

- Windows setup program, `claude-pl-setup.exe`: no Python needed. A window installs, updates or removes Claude PL, lets you pick the mode (the official app's profile, recommended, or a separate app) and starts Claude PL, offering to quit the official Claude first. With the shared profile it also serves as the Start menu launcher: it rebuilds the copy after a Claude update and falls back to the official app if that fails.
- Fix: on Windows, `--if-changed` rebuilt the copy on every start when the launcher was not the `.pyw` script.
- `windows/build_exe.py` builds the setup program (PyInstaller).

## 1.3.0 — 2026-12-08

- Windows support. The installer finds Claude from the Microsoft Store (or the per-user install), copies it to `%LOCALAPPDATA%\claude-pl` and adds a "Claude PL" shortcut to the Start menu. The copy's `claude.exe` gets the checksum of the patched `app.asar`, so Electron's integrity check keeps working; the official app is not changed.
- `--main` on Windows: "Claude PL" uses the official app's profile (same sign-in, chats and sessions), rebuilds the copy after a Claude update and falls back to the official app if that fails. The Store "Claude" tile and `claude://` links still start the official app.
- The installer speaks Polish when the Windows locale is Polish.
- README: Windows installation.

## 1.2.0 — 2026-11-30

- `install.py --main`: one app instead of two. The regular "Claude" menu entry and `claude://` links start Claude with the Polish add-on, on the official app's profile (same sign-in, chats and sessions). A `~/.local/bin/claude-desktop` script rebuilds the translated copy on the first start after a Claude update and falls back to the official app if that fails. `--uninstall` removes it.

## 1.1.0 — 2026-11-30

- English README and installer messages, with Polish available (`README.pl.md`, `--lang pl`, or a Polish system language).
- About 170 more translations: question cards, background tasks, built-in browser, cookie import, annotations, Artifacts and Scheduled pages, Learn (Claude Academy), command palette, plugin directory, terminal.
- New patterns: "6 of 6 selected", "Ran a command (1 failed)", "Weekdays at 7:18 AM", "470K until auto-compact", and more.
- Issue templates and contributing guide.

## 1.0.0 — 2026-11-30

- First release: installer for Linux and about 3,550 translated strings (Code tab, Settings, menus, dialogs).
- Number and date patterns with the 24-hour time format.
- The "Polski" tile in the language picker.
