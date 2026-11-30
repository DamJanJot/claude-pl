# Contributing

**English** | [Polski](#polski)

Thanks for helping translate Claude Desktop into Polish!

## Report missing or wrong translations

[Open an issue](https://github.com/DamJanJot/claude-pl/issues/new/choose) using the **Missing translation** template. Include the exact English text (or a screenshot) and where you saw it. Please do not include personal data in screenshots.

## Add translations yourself

1. Add entries to `src/code-dict.json`, keeping keys sorted. The key is the **exact** English text as shown in the app, and the value is the Polish translation:

   ```json
   "Create PR": "Utwórz PR",
   ```

2. For text that contains numbers, dates or names, add a pattern to the `codePatterns` list in `src/codeui.js` instead.
3. Build and try it:

   ```bash
   python3 build.py
   python3 install.py
   ```

4. Send a pull request.

### Style

- Use the informal "Ty" form (e.g. "Twoje ustawienia"), like the rest of the translation.
- Keep product names in English: Claude, Claude Code, Cowork, Claude in Chrome ("Claude w Chrome").
- Common terms: worktree → worktree, pull request → pull request, connector → integracja, skill → umiejętność, plugin → wtyczka, artifact → artefakt, session → sesja, permission mode → tryb uprawnień.
- Times use the 24-hour format.

---

## Polski

Dziękujemy za pomoc w tłumaczeniu!

- **Brakujące lub błędne tłumaczenie:** [otwórz zgłoszenie](https://github.com/DamJanJot/claude-pl/issues/new/choose) z szablonu **Missing translation**. Dodaj dokładny angielski tekst lub zrzut ekranu (bez danych osobowych) i napisz, gdzie go widać.
- **Własne tłumaczenia:** dopisz je do `src/code-dict.json` (klucz to dokładny angielski tekst z aplikacji), uruchom `python3 build.py` i `python3 install.py`, a potem wyślij pull request. Teksty z liczbami i datami obsługują wzorce w `src/codeui.js`.
- **Styl:** forma „Ty”, nazwy produktów po angielsku, godziny w formacie 24-godzinnym. Słowniczek terminów jest powyżej.
