# Claude PL

![Claude PL — Claude Desktop po polsku](.github/social-preview.png)

[English](README.md) | **Polski**

[![Najnowsze wydanie](https://img.shields.io/github/v/release/DamJanJot/claude-pl)](https://github.com/DamJanJot/claude-pl/releases/latest)
[![Licencja: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Nieoficjalne polskie tłumaczenie aplikacji **Claude Desktop** na Linuksa, razem z trybem Code i Ustawieniami.

> **To nie jest produkt Anthropic.** Projekt nie jest powiązany z Anthropic ani przez nią wspierany. Repozytorium nie zawiera żadnych plików aplikacji Claude. Instalator działa na Twojej własnej, oficjalnej instalacji Claude Desktop.

## Jak to działa

Instalator tworzy **osobną kopię** zainstalowanej aplikacji Claude Desktop w `~/.local/share/claude-pl` i dodaje do menu aplikacji skrót **Claude PL**. Oryginalny Claude zostaje nietknięty i działa jak wcześniej.

W kopii działa niewielki dodatek, który podmienia angielskie teksty interfejsu na polskie, bezpośrednio na ekranie:

- około 3700 tekstów: menu, okna, przyciski, tryb Code, Ustawienia, podpowiedzi,
- teksty z liczbami i datami, np. „Resets at 4:00 PM” → „Odnowienie o 16:00”,
- menu systemowe aplikacji (Plik, Edytuj, Widok, Przejdź, Pomoc).

Treści nie są tłumaczone ani czytane. Dodatek nie dotyka Twoich wiadomości, odpowiedzi Claude, kodu, terminala, pól tekstowych ani nazw sesji. Działa wyłącznie lokalnie i niczego nie wysyła.

## Instalacja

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

### Jedna aplikacja zamiast dwóch (`--main`)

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
```

Po zmianach w `src/` uruchom `python3 build.py`, a potem `python3 install.py`.

## Licencja

[MIT](LICENSE). Claude i Anthropic są znakami towarowymi Anthropic PBC.
