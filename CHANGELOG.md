# Changelog

## 1.4.4 — 2026-12-11

Windows setup program:

- One download is enough: if the official Claude app is not installed, `claude-pl-setup.exe` installs it first (Anthropic's `Anthropic.Claude` package through winget; without winget it opens the Claude page in the Microsoft Store and waits), then installs Claude PL. The button reads "Zainstaluj Claude i Claude PL". From the command line: `--install-claude`.
- Claude installed from claude.com or winget (package family `Claude_pzs8sxrjxfjjc`) is now found; only the Microsoft Store package was looked for before. The shared profile is its `%LOCALAPPDATA%\Claude-Data` folder, also before Claude's first start.
- Fix: every button in the setup window started disabled. Since Python 3.13, which builds the exe, `root.busy` is Tk's own `busy()` method, so the window always looked busy.

## 1.4.3 — 2026-12-11

More translations, about 560 new strings (4485 in total):

- Settings → Notifications descriptions, the account menu usage line ("45% · resets Wed" → "45% · odnowienie: śr.", with Polish day abbreviations) and the "Ctrl+Enter to send now" placeholder.
- Transcript: "6 minutes ago" and other relative times with Polish plural forms, "Ran 5 commands", "Session was interrupted · worked on the next try", "Sent for you: …".
- Strings from the most visible parts of the Code tab and settings found by scanning the app: the file and browser panes, side chats, session and connection messages, cloud environments, settings.json editor, worktree and simulator storage, memory, Dispatch and project messages.

## 1.4.2 — 2026-12-11

Translation fixes in the Code tab and settings:

- Tool rows in the transcript are translated ("Writing karta.py" → "Zapisywanie karta.py", "Failed", "Ran a command", "Used 3 tools"), including grouped headers such as "Ran a command, ran skill". Claude's and your message text stays untouched.
- The autocompact banner ("Autocompact now defaults to 400K tokens", its body and buttons) and the "Yesterday"/"Today" message dates.
- Settings: Code (your setup, personal instructions, auto memory, sessions with no folder, folders), Account (personalized greetings, two-step verification) and Usage ("Heads up" pace warning, "Now: …" markers, upgrade button), plus the weekly limit tooltip.
- New strings in file pane menus, sidebar filters and session menus, the privacy banner and the microphone tooltip. About 200 new translations, 3927 in total.

## 1.4.1 — 2026-12-08

Windows fixes:

- Started from inside a Store app (for example when Claude itself runs the installer), Windows redirected AppData into that app's private storage, so Claude PL was installed where nothing else could see it. The installer now detects this and runs again outside the app.
- Updating no longer breaks a running Claude PL. Windows cannot delete files in use, so removing an old copy that was still running deleted all its other files. A copy in use is now kept and removed on a later update.
- The Start menu launcher passed PyInstaller's temporary variables (`TCL_LIBRARY`, `TK_LIBRARY`, `_PYI_*`) on to Claude PL, and from there to every terminal in it, which broke tkinter. Claude now starts with a clean environment.
- The setup program writes errors to `%TEMP%\claude-pl-setup-error.log` instead of closing silently, and only offers to quit the official Claude when Claude PL shares its profile.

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
