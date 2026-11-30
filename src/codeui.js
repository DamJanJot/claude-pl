
  // ---- Claude PL: Code mode and other fixed UI text (added 2026-11-30) ----
  // Exact-match lookups only. Messages, transcripts, editors, terminals,
  // inputs and session/chat titles are protected and never rewritten.
  const codeDictionary = Object.assign(Object.create(null), uiDictionary, globalThis.__claudePLCode || {});
  const codeAttributes = ['aria-label', 'title', 'placeholder', 'aria-placeholder', 'data-placeholder'];
  const codeProtected = protectedAreas + ', script, style, noscript, svg, [data-claude-pl], ' +
    '[data-testid="session-row"], [data-message-id], [data-message-uuid], [data-transcript-words], ' +
    '[data-turn-title], [data-testid="user-message-page-quotes"], .xterm, .monaco-editor, .cm-editor, ' +
    '[data-testid="chat-input"], [role="log"] [data-message-box]';
  const codePending = new Set();
  let codeScheduled = false;
  function codeLookup(value) {
    return value && value.length <= 400 && Object.hasOwn(codeDictionary, value) ? codeDictionary[value] : undefined;
  }
  function codeAttrs(element) {
    for (const name of codeAttributes) {
      const current = element.getAttribute(name);
      if (!current) continue;
      const polish = codeLookup(current.trim());
      if (polish !== undefined) writeAttribute(element, name, current.replace(current.trim(), polish));
      else { const patternedAttr = codePattern(current.trim()); if (patternedAttr !== undefined) writeAttribute(element, name, current.replace(current.trim(), patternedAttr)); }
    }
  }
  // Phrases with numbers, times or dates inside. Only the fixed words are
  // replaced; the values are kept (times are shown in 24-hour format).
  const plDays = { Monday: 'poniedziałek', Tuesday: 'wtorek', Wednesday: 'środa', Thursday: 'czwartek', Friday: 'piątek', Saturday: 'sobota', Sunday: 'niedziela',
    Mon: 'pon.', Tue: 'wt.', Wed: 'śr.', Thu: 'czw.', Fri: 'pt.', Sat: 'sob.', Sun: 'niedz.', Today: 'dziś', Tomorrow: 'jutro', today: 'dziś', tomorrow: 'jutro' };
  const plMonths = { Jan: 'sty', Feb: 'lut', Mar: 'mar', Apr: 'kwi', May: 'maj', Jun: 'cze', Jul: 'lip', Aug: 'sie', Sep: 'wrz', Oct: 'paź', Nov: 'lis', Dec: 'gru',
    January: 'stycznia', February: 'lutego', March: 'marca', April: 'kwietnia', June: 'czerwca', July: 'lipca', August: 'sierpnia', September: 'września', October: 'października', November: 'listopada', December: 'grudnia' };
  function plTime(text) {
    return text.replace(/\b(\d{1,2}):(\d{2})\s?(AM|PM|am|pm)\b/g, (_, h, m, p) => {
      let hour = Number(h) % 12;
      if (/pm/i.test(p)) hour += 12;
      return hour + ':' + m;
    }).replace(/\b(\d{1,2})\s?(AM|PM|am|pm)\b/g, (_, h, p) => {
      let hour = Number(h) % 12;
      if (/pm/i.test(p)) hour += 12;
      return hour + ':00';
    });
  }
  function plWhen(text) {
    let out = plTime(text).replace(/\bat\b/g, 'o');
    out = out.replace(/\b(January|February|March|April|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.? (\d{1,2})\b/g, (_, mon, day) => day + ' ' + plMonths[mon]);
    out = out.replace(/(\d{1,2} [a-ząćęłńóśźż]+), (\d{4})/g, '$1 $2');
    return out.replace(/\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Mon|Tue|Wed|Thu|Fri|Sat|Sun|Today|Tomorrow|today|tomorrow)\b/g, day => plDays[day]);
  }
  function plDuration(text) {
    return text.replace(/\b(\d+)\s?(?:hr|hrs|hours?|h)\b/g, '$1 godz.').replace(/\b(\d+)\s?(?:min|mins|minutes?|m)\b/g, '$1 min')
      .replace(/\b(\d+)\s?(?:days?|d)\b/g, (_, n) => n + (n === '1' ? ' dzień' : ' dni')).replace(/\b(\d+)\s?(?:sec|secs|seconds?|s)\b/g, '$1 s')
      .replace(/\bless than a minute\b/g, 'mniej niż minutę').replace(/\ba minute\b/g, 'minutę').replace(/\ban hour\b/g, 'godzinę');
  }
  const codePatterns = [
    [/^(\d+(?:[.,]\d+)?)% used$/, (_, n) => 'Wykorzystano ' + n + '%'],
    [/^(\d+(?:[.,]\d+)?)% of your weekly limit used\.?$/, (_, n) => 'Wykorzystano ' + n + '% limitu tygodniowego.'],
    [/^Fresh week\. (\d+(?:[.,]\d+)?)% of your weekly limit used\.?$/, (_, n) => 'Nowy tydzień. Wykorzystano ' + n + '% limitu tygodniowego.'],
    [/^(\d+(?:[.,]\d+)?)% of your (session|5-hour) limit used\.?$/, (_, n) => 'Wykorzystano ' + n + '% limitu sesji.'],
    [/^Resets in (.+)$/, (_, t) => 'Odnowienie za ' + plDuration(t)],
    [/^Resets at (.+)$/, (_, t) => 'Odnowienie o ' + plWhen(t)],
    [/^Resets (.+)$/, (_, t) => 'Odnowienie: ' + plWhen(t)],
    [/^Last updated:? (.+) ago$/, (_, t) => 'Ostatnia aktualizacja: ' + plDuration(t) + ' temu'],
    [/^Last updated:? just now$/, () => 'Ostatnia aktualizacja: przed chwilą'],
    [/^Up to (\d+)% off$/, (_, n) => 'Do ' + n + '% taniej'],
    [/^· Up to (\d+)% off$/, (_, n) => '· do ' + n + '% taniej'],
    [/^(\d+) min ago$/, (_, n) => n + ' min temu'],
    [/^(\d+) (?:hr|hours?) ago$/, (_, n) => n + ' godz. temu'],
    [/^(\d+) days? ago$/, (_, n) => n + (n === '1' ? ' dzień' : ' dni') + ' temu'],
    [/^Just now$/, () => 'Przed chwilą'], [/^just now$/, () => 'przed chwilą'],
    [/^(\d+) files? changed$/, (_, n) => 'Zmienione pliki: ' + n],
    [/^(\d+) sessions?$/, (_, n) => 'Sesje: ' + n],
    [/^(\d+)m ago$/, (_, n) => n + ' min temu'], [/^(\d+)h ago$/, (_, n) => n + ' godz. temu'], [/^(\d+)d ago$/, (_, n) => n + ' d temu'],
    [/^(\d+) minutes? ago$/, (_, n) => n + ' min temu'], [/^(\d+) hours? ago$/, (_, n) => n + ' godz. temu'],
    [/^(\d+) (weeks?|months?|years?) ago$/, (_, n, u) => n + ' ' + ({ week: 'tydz.', weeks: 'tyg.', month: 'mies.', months: 'mies.', year: 'rok', years: 'lata' })[u] + ' temu'],
    [/^Showing (\d+)\s?[–-]\s?(\d+) of (\d+)$/, (_, a, b, c) => 'Wyświetlono ' + a + '–' + b + ' z ' + c],
    [/^Page (\d+) of (\d+)$/, (_, a, b) => 'Strona ' + a + ' z ' + b],
    [/^Message (\d+)$/, (_, n) => 'Wiadomość ' + n],
    [/^Expires (\d{2}\/\d{2,4})$/, (_, d) => 'Wygasa ' + d],
    [/^Your subscription will auto renew on (.+)\.$/, (_, d) => 'Subskrypcja odnowi się automatycznie ' + plWhen(d) + '.'],
    [/^(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.? \d{1,2}(, \d{4})?(,? \d{1,2}:\d{2}\s?(AM|PM))?$/, m => plWhen(m).replace(/^(\d+ \S+), (\d{4})/, '$1 $2')],
    [/^Usage: (\d+)% of 5-hour limit, Resets at (.+)$/, (_, n, t) => 'Wykorzystanie: ' + n + '% limitu 5-godzinnego, odnowienie o ' + plWhen(t)],
    [/^Usage: (\d+)% of weekly limit, Resets (.+)$/, (_, n, t) => 'Wykorzystanie: ' + n + '% limitu tygodniowego, odnowienie: ' + plWhen(t)],
    [/^(Environment|Folder|Model|Permissions|Effort|Branch|Mode): (.+)$/, (_, k, v) => ({ Environment: 'Środowisko', Folder: 'Folder', Model: 'Model', Permissions: 'Uprawnienia', Effort: 'Wysiłek', Branch: 'Gałąź', Mode: 'Tryb' })[k] + ': ' + (codeDictionary[v] ?? v)],
    [/^(.+), rename session$/, (_, n) => n + ', zmień nazwę sesji'],
    [/^(.+), rename chat$/, (_, n) => n + ', zmień nazwę czatu'],
    [/^More options for (.+)$/, (_, n) => 'Więcej opcji: ' + n],
    [/^More actions for (.+)$/, (_, n) => 'Więcej akcji: ' + n],
    [/^Actions for (.+)$/, (_, n) => 'Akcje: ' + n],
    [/^Session actions for (.+)$/, (_, n) => 'Akcje sesji: ' + n.replace(/ \(current session\)$/, ' (bieżąca sesja)').replace(/ created (.+)$/, (_, d) => ', utworzona ' + plWhen(d))],
    [/^Sign-in actions for (.+), last active (.+)$/, (_, n, d) => 'Akcje logowania: ' + n + ', ostatnia aktywność ' + plWhen(d)],
    [/^(\d+(?:[.,]\d+)?[KM]?) tokens?$/, (_, n) => n + ' tokenów'],
    [/^Hours: None$/, () => 'Godziny: brak'], [/^Minutes: None$/, () => 'Minuty: brak'],
    [/^(Hours|Minutes): (\d+)$/, (_, k, n) => (k === 'Hours' ? 'Godziny: ' : 'Minuty: ') + n],
    [/^(.+) and (\d+) more$/, (_, a, n) => a + ' i ' + n + ' więcej'],
    [/^Context window: (.+)$/, (_, rest) => 'Okno kontekstu: ' + rest.replace(/Messages:/g, 'Wiadomości:').replace(/System tools:/g, 'Narzędzia systemowe:').replace(/MCP tools:/g, 'Narzędzia MCP:').replace(/Other:/g, 'Inne:').replace(/Since last update:/g, 'Od ostatniej aktualizacji:').replace(/Autocompact buffer:/g, 'Bufor autokompaktowania:').replace(/System prompt:/g, 'Prompt systemowy:').replace(/Memory files:/g, 'Pliki pamięci:').replace(/Free space:/g, 'Wolne miejsce:')],
    [/^By (.+)$/, (_, n) => 'Od: ' + n],
    [/^Add (.+) to Claude$/, (_, n) => 'Dodaj ' + n + ' do Claude'],
    [/^View (.+)$/, (_, n) => 'Zobacz: ' + n],
    [/^Show all: (.+)$/, (_, n) => 'Pokaż wszystko: ' + (codeDictionary[n] ?? n)],
    [/^Tools for (.+)$/, (_, n) => 'Narzędzia: ' + n],
    [/^Connected to (.+)\.$/, (_, n) => 'Połączono z ' + n + '.'],
    [/^Remove (.+)\?$/, (_, n) => 'Usunąć ' + n + '?'],
    [/^Removed (.+)$/, (_, n) => 'Usunięto ' + n],
    [/^Added (.+)$/, (_, n) => 'Dodano ' + n],
    [/^Remove (.+\.\w{2,5})$/, (_, n) => 'Usuń ' + n],
    [/^Can send data to (.+)$/, (_, n) => 'Może wysyłać dane do ' + n],
    [/^Applies to every repository under (.+)\.$/, (_, n) => 'Dotyczy każdego repozytorium konta ' + n + '.'],
    [/^Attached image (\d+)$/, (_, n) => 'Załączony obraz ' + n],
    [/^(.+) - Claude$/, (_, n) => (codeDictionary[n] ?? n) + ' – Claude'],
    [/^(\d+) of (\d+) selected$/, (_, a, b) => 'Zaznaczono ' + a + ' z ' + b],
    [/^(\d+) of (\d+)$/, (_, a, b) => a + ' z ' + b],
    [/^Ran a command$/, () => 'Uruchomiono polecenie'],
    [/^Ran a command \((\d+) failed\)$/, (_, n) => 'Uruchomiono polecenie (nieudane: ' + n + ')'],
    [/^Ran (\d+) commands$/, (_, n) => 'Uruchomiono polecenia: ' + n],
    [/^Ran (\d+) commands \((\d+) failed\)$/, (_, n, f) => 'Uruchomiono polecenia: ' + n + ' (nieudane: ' + f + ')'],
    [/^You said: ([\s\S]+)$/, (_, t) => 'Napisałeś: ' + t],
    [/^(.+) \(Recommended\)$/, (_, t) => t + ' (zalecane)'],
    [/^(\d+) running$/, (_, n) => 'Działa: ' + n], [/^(\d+) finished$/, (_, n) => 'Ukończone: ' + n], [/^(\d+) failed$/, (_, n) => 'Nieudane: ' + n],
    [/^([\d.,]+[KM]?) until auto-compact$/, (_, n) => n + ' do autokompaktowania'],
    [/^Imported cookies and site data for (\d+) sites?\.$/, (_, n) => 'Zaimportowano ciasteczka i dane witryn: ' + n + '.'],
    [/^Weekdays at (.+)$/, (_, t) => 'W dni robocze o ' + plTime(t)],
    [/^Daily at (.+)$/, (_, t) => 'Codziennie o ' + plTime(t)],
    [/^Every (Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) at (.+)$/, (_, d, t) => 'W każdy ' + ({ Monday: 'poniedziałek', Tuesday: 'wtorek', Wednesday: 'środę', Thursday: 'czwartek', Friday: 'piątek', Saturday: 'sobotę', Sunday: 'niedzielę' })[d] + ' o ' + plTime(t)],
    [/^Claude is asking (\d+) questions\. First question: ([\s\S]+) Choose an option to respond\.$/, (_, n, q) => 'Claude ma pytania (' + n + '). Pierwsze pytanie: ' + q + ' Wybierz opcję, aby odpowiedzieć.'],
    [/^Show all (\d+)$/, (_, n) => 'Pokaż wszystkie (' + n + ')'],
    [/^Open (.+) in background tasks$/, (_, n) => 'Otwórz „' + n + '” w zadaniach w tle'],
    [/^Showing (.+)$/, (_, n) => 'Wyświetlane: ' + (codeDictionary[n] ?? n)],
    [/^No results in (.+)$/, (_, n) => 'Brak wyników: ' + (codeDictionary[n] ?? n)],
    [/^Department: (.+)$/, (_, n) => 'Dział: ' + n], [/^Industry: (.+)$/, (_, n) => 'Branża: ' + n],
    [/^Resize ((?:Chat|Terminal|Browser|Files|Changes)(?:(?:, | and )(?:Chat|Terminal|Browser|Files|Changes))*)$/, (_, list) => 'Zmień rozmiar: ' + list.replace(/Chat/g, 'czat').replace(/Terminal/g, 'terminal').replace(/Browser/g, 'przeglądarka').replace(/Files/g, 'pliki').replace(/Changes/g, 'zmiany').replace(/ and /g, ' i ')],
    [/^(.+)\. Running$/, (_, n) => n + '. Działa'],
  ];
  function codePattern(value) {
    if (value.length > 200) return undefined;
    for (const [pattern, replace] of codePatterns) if (pattern.test(value)) return value.replace(pattern, replace);
    return undefined;
  }
  function codeText(node) {
    const original = node.nodeValue;
    if (!original) return;
    const value = original.trim();
    const polish = codeLookup(value);
    if (polish !== undefined) writeText(node, original.replace(value, polish));
    else {
      const patterned = codePattern(value);
      if (patterned !== undefined) writeText(node, original.replace(value, patterned));
      else if (value.length <= 80 && /^[A-Z]/.test(value)) codeGreeting(node);
    }
  }
  const codeFields = 'input, textarea, [contenteditable], [role="textbox"]';
  function codeFieldAttrs(element) {
    // Hint attributes of a field only; never its value or editable contents.
    if (element.matches(codeFields) && !element.parentElement?.closest(codeProtected)) codeAttrs(element);
  }
  // Never touched, even for allowlisted labels: content and editors.
  const codeStrong = 'script, style, noscript, svg, [data-claude-pl], [contenteditable], textarea, input, pre, code, iframe, ' +
    '[role="textbox"], [data-message-author-role], [data-testid="user-message"], [data-testid="assistant-message"], ' +
    '.font-claude-message, .prose, [data-testid="artifact-content"], [data-message-id], [data-message-uuid], ' +
    '[data-transcript-words], .xterm, .monaco-editor, .cm-editor, [data-testid="chat-input"], ' +
    '[data-testid="session-row"], a[href]';
  // Fixed group/section labels that sit inside otherwise protected lists.
  const codeListLabels = new Set(['No folder', 'New section', 'Edit sidebar…', 'Edit sidebar', 'Recents', 'Pinned',
    'Today', 'Yesterday', 'Older', 'This week', 'Earlier', 'Sessions', 'Scheduled', 'Archived']);
  function codeListScan(root) {
    if (root.closest(codeStrong)) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: node => node.nodeType === Node.ELEMENT_NODE && node.matches(codeStrong) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.nodeType === Node.TEXT_NODE && codeListLabels.has(node.nodeValue.trim())) codeText(node);
    }
  }
  // Start-page greetings keep the user's name and only swap the phrase.
  const codeGreetings = [
    [/^Up late, (.+)\?$/, 'Jeszcze nie śpisz, $1?'], [/^Hello, night owl!?$/, 'Witaj, nocny marku!'],
    [/^Good morning, (.+)$/, 'Dzień dobry, $1'], [/^Good afternoon, (.+)$/, 'Dzień dobry, $1'],
    [/^Good evening, (.+)$/, 'Dobry wieczór, $1'], [/^Welcome back, (.+)$/, 'Witaj ponownie, $1'],
    [/^Welcome, (.+)$/, 'Witaj, $1'], [/^Hello, (.+)$/, 'Witaj, $1'], [/^Hi (.+?)\.$/, 'Cześć, $1.'],
    [/^What’s up next, (.+)\?$/, 'Co dalej, $1?'], [/^Back at it, (.+)$/, 'Wracamy do pracy, $1'],
  ];
  function codeGreeting(node) {
    const heading = node.parentElement?.closest('h1, h2');
    if (!heading || heading.closest('[role="dialog"]') || heading.closest(codeProtected)) return;
    const original = node.nodeValue, value = original.trim();
    for (const [pattern, polish] of codeGreetings) {
      if (pattern.test(value)) { writeText(node, original.replace(value, value.replace(pattern, polish))); return; }
    }
  }
  function codeTranslate(root) {
    if (!root || !root.isConnected) return;
    if (root.nodeType === Node.TEXT_NODE) {
      const parent = root.parentElement;
      if (parent && !parent.closest(codeProtected)) codeText(root);
      else if (parent && !parent.closest(codeStrong) && codeListLabels.has(root.nodeValue.trim())) codeText(root);
      return;
    }
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    if (root.closest(codeProtected)) { codeFieldAttrs(root); codeListScan(root); return; }
    codeAttrs(root);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: node => {
        if (node.nodeType === Node.ELEMENT_NODE && node.matches(codeProtected)) { codeFieldAttrs(node); codeListScan(node); return NodeFilter.FILTER_REJECT; }
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.nodeType === Node.TEXT_NODE) codeText(node); else codeAttrs(node);
    }
  }
  function codeFlush() {
    codeScheduled = false;
    const batch = new Set(codePending);
    codePending.clear();
    if (mode !== 'pl') return;
    for (const node of batch) {
      // A node inside another queued element is covered by that walk.
      let parent = node.parentNode, nested = false;
      while (parent) { if (batch.has(parent)) { nested = true; break; } parent = parent.parentNode; }
      if (!nested) codeTranslate(node);
    }
  }
  function codeQueue(node) {
    if (!node) return;
    codePending.add(node);
    if (!codeScheduled) { codeScheduled = true; requestAnimationFrame(codeFlush); }
  }
  const codeObserver = new MutationObserver(records => {
    if (mode !== 'pl') return;
    for (const record of records) {
      if (record.type === 'childList') for (const node of record.addedNodes) codeQueue(node);
      else codeQueue(record.target);
    }
  });
  codeObserver.observe(document.documentElement, { childList: true, subtree: true, characterData: true,
                                                   attributes: true, attributeFilter: codeAttributes });
  adapter.subscribe(value => { if (value === 'pl' && document.body) codeQueue(document.body); });
  if (document.body) codeQueue(document.body);
