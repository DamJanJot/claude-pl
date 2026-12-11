# Claude PL

![Claude PL — Claude Desktop po polsku](.github/social-preview.png)

[English](README.md) | **Polski**

[![Najnowsze wydanie](https://img.shields.io/github/v/release/DamJanJot/claude-pl)](https://github.com/DamJanJot/claude-pl/releases/latest)
[![Licencja: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Nieoficjalne polskie tłumaczenie aplikacji **Claude Desktop** na Linuksa i Windows, razem z trybem Code i Ustawieniami.

> **To nie jest produkt Anthropic.** Projekt nie jest powiązany z Anthropic ani przez nią wspierany. Repozytorium nie zawiera żadnych plików aplikacji Claude. Instalator działa na Twojej własnej, oficjalnej instalacji Claude Desktop.

## Jak to działa

Instalator tworzy **osobną kopię** zainstalowanej aplikacji Claude Desktop w `~/.local/share/claude-pl` (na Windows: `%LOCALAPPDATA%\claude-pl`) i dodaje do menu aplikacji (na Windows: do menu Start) skrót **Claude PL**. Oryginalny Claude zostaje nietknięty i działa jak wcześniej.

W kopii działa niewielki dodatek, który podmienia angielskie teksty interfejsu na polskie, bezpośrednio na ekranie:

- około 3700 tekstów: menu, okna, przyciski, tryb Code, Ustawienia, podpowiedzi,
- teksty z liczbami i datami, np. „Resets at 4:00 PM” → „Odnowienie o 16:00”,
- menu systemowe aplikacji (Plik, Edytuj, Widok, Przejdź, Pomoc).

Treści nie są tłumaczone ani czytane. Dodatek nie dotyka Twoich wiadomości, odpowiedzi Claude, kodu, terminala, pól tekstowych ani nazw sesji. Działa wyłącznie lokalnie i niczego nie wysyła.

## Instalacja

### Linux

Wymagania: Linux, oficjalna aplikacja Claude Desktop (np. pakiet `claude-desktop`) i Python 3.

1. Pobierz plik **`claude-pl-install.py`** z zakładki [Releases](https://github.com/DamJanJot/claude-pl/releases/latest).
2. Uruchom go (bez `sudo`):

   ```bash
   python3 claude-pl-install.py
   ```

3. Uruchom **Claude PL** z menu aplikacji, zaloguj się i wybierz w **Settings → Language** kafelek **Polski**.

Instalacja z repozytorium działa tak samo:

```bash
git clone https://github.com/DamJanJot/claude-pl.git
python3 claude-pl/install.py
```

Instalator mówi po polsku, gdy system jest po polsku. Język wybierzesz też ręcznie: `--lang pl` lub `--lang en`.

### Windows

Wymagania: Windows 10 (wersja 2004 lub nowsza) albo 11. Nie musisz wcześniej instalować Claude: jeśli brakuje oficjalnej aplikacji, instalator sam ją zainstaluje (pakiet od Anthropic przez winget albo ze strony w Microsoft Store, którą otworzy), a potem zainstaluje Claude PL. Przycisk ma wtedy napis **Zainstaluj Claude i Claude PL**.

1. Pobierz **`claude-pl-setup.exe`** z zakładki [Releases](https://github.com/DamJanJot/claude-pl/releases/latest) i uruchom go. Plik nie jest podpisany, więc Windows SmartScreen może ostrzec: kliknij **Więcej informacji → Uruchom mimo to**. Uprawnienia administratora nie są potrzebne.
2. Wybierz tryb (zalecany: **ten sam profil co Claude**) i kliknij **Zainstaluj**. Instalator kopiuje Claude (około 800 MB), to trwa chwilę.
3. Kliknij **Uruchom Claude PL** i zaloguj się, jeśli to nowa instalacja Claude. Jeśli działa oficjalny Claude, instalator zaproponuje, że go zamknie: na tym samym profilu może działać tylko jeden z nich. Później uruchamiaj **Claude PL** z menu Start.
4. Interfejs od razu jest po polsku. Przełączysz go w **Ustawienia → Język** (kafelek **Polski**).

Aby zaktualizować lub usunąć Claude PL, uruchom ponownie `claude-pl-setup.exe`.

Mając Pythona 3, możesz też użyć skryptu: z zakładki [Releases](https://github.com/DamJanJot/claude-pl/releases/latest) (`python claude-pl-install.py`; z `--install-claude` najpierw zainstaluje brakującego Claude) albo z repozytorium:

```powershell
git clone https://github.com/DamJanJot/claude-pl.git
python claude-pl\install.py
```

Kopia trafia do `%LOCALAPPDATA%\claude-pl` i zajmuje około 800 MB. Claude na Windows sprawdza `app.asar` z sumą kontrolną zapisaną w `claude.exe`, więc instalator aktualizuje tę sumę w `claude.exe` kopii. Oficjalna aplikacja się nie zmienia.

**`--main` na Windows** (`python install.py --main`): „Claude PL” w menu Start korzysta wtedy z tego samego profilu co oficjalna aplikacja (`%LOCALAPPDATA%\Claude-Data`): jedno logowanie, te same rozmowy i sesje. Po aktualizacji Claude sam przebudowuje kopię, a gdy coś się nie uda, startuje oficjalny Claude. Inaczej niż na Linuksie zwykły kafelek **Claude** i linki `claude://` nadal otwierają oficjalną aplikację; polską wersję uruchamiasz skrótem „Claude PL”. Najpierw zamknij oficjalnego Claude (ikona w zasobniku → Zakończ): naraz może działać tylko jeden z nich.

### Jedna aplikacja zamiast dwóch (`--main`, Linux)

```bash
python3 install.py --main
```

Zwykły skrót **Claude** w menu (i linki `claude://`) uruchamia wtedy Claude z polskim dodatkiem, na tym samym profilu co oficjalna aplikacja: jedno logowanie, te same rozmowy i sesje. Osobny skrót „Claude PL” znika. Instalator dodaje skrypt `~/.local/bin/claude-desktop`, który po aktualizacji Claude sam przebudowuje kopię przy następnym uruchomieniu, a gdy coś się nie uda, startuje oficjalny Claude. Polski włączasz i wyłączasz w **Ustawienia → Język**. `--uninstall` usuwa także ten skrypt.

### Po aktualizacji Claude

Claude PL to kopia aplikacji z chwili instalacji. Po aktualizacji oficjalnego Claude uruchom instalator ponownie. Zrobi nową kopię z aktualnej wersji, a Twoje logowanie i ustawienia zostaną.

### Przełączanie języka

W **Ustawienia → Język** kafelek **Polski** włącza tłumaczenie, a wybór innego języka je wyłącza. Brakujące tłumaczenia pozostają po angielsku.

### Odinstalowanie

```bash
python3 claude-pl-install.py --uninstall          # profil (logowanie) zostaje
python3 claude-pl-install.py --uninstall --purge  # usuwa wszystko
```

Na Windows uruchom to samo z `python` zamiast `python3`. Usuwa to też skrót z menu Start.

## Znalazłeś tekst po angielsku?

[Otwórz zgłoszenie](https://github.com/DamJanJot/claude-pl/issues/new/choose) z angielskim tekstem albo zrzutem ekranu. Możesz też od razu dodać tłumaczenie do `src/code-dict.json` i wysłać pull request. Szczegóły: [CONTRIBUTING.md](CONTRIBUTING.md).

## Dla programistów

```
src/code-dict.json         słownik: angielski tekst → polski
src/codeui.js              tłumaczenie interfejsu, wzorce dla liczb i dat, ochrona treści
src/langpicker.js          kafelek „Polski” w oknie wyboru języka
src/addon-preload.base.cjs bazowy skrypt dodatku (przełącznik PL/EN, pasek boczny)
src/loader.cjs             ładowanie dodatku w procesie głównym aplikacji
src/native-labels.json     tłumaczenia menu systemowego
install.py                 instalator
build.py                   buduje extension/ oraz dist/claude-pl-install.py
windows/setup_gui.py       instalator dla Windows (okno, launcher w menu Start)
windows/build_exe.py       buduje dist/claude-pl-setup.exe (wymaga PyInstallera)
```

Po zmianach w `src/` uruchom `python3 build.py`, a potem `python3 install.py`.

## Licencja

[MIT](LICENSE). Claude i Anthropic są znakami towarowymi Anthropic PBC.
