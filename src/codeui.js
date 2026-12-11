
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
  const codeDays = { Monday: 'w poniedziałek', Tuesday: 'we wtorek', Wednesday: 'w środę', Thursday: 'w czwartek',
                     Friday: 'w piątek', Saturday: 'w sobotę', Sunday: 'w niedzielę', today: 'dziś', tomorrow: 'jutro' };
  const codeDayParts = { morning: 'rano', afternoon: 'po południu', evening: 'wieczorem', night: 'w nocy' };
  function codeWhen(text) {
    const [day, part] = text.split(' ');
    if (!Object.hasOwn(codeDays, day) || (part && !Object.hasOwn(codeDayParts, part))) return text;
    return codeDays[day] + (part ? ' ' + codeDayParts[part] : '');
  }
  const codePatterns = [
    [/^(\d+(?:[.,]\d+)?)% used$/, (_, n) => 'Wykorzystano ' + n + '%'],
    [/^(\d+(?:[.,]\d+)?)% of your weekly limit used\.?$/, (_, n) => 'Wykorzystano ' + n + '% limitu tygodniowego.'],
    [/^Fresh week\. (\d+(?:[.,]\d+)?)% of your weekly limit used\.?$/, (_, n) => 'Nowy tydzień. Wykorzystano ' + n + '% limitu tygodniowego.'],
    [/^(\d+(?:[.,]\d+)?)% of your (session|5-hour) limit used\.?$/, (_, n) => 'Wykorzystano ' + n + '% limitu sesji.'],
    [/^(\d+%) · [Rr]esets in (.+)$/, (_, p, t) => p + ' · odnowienie za ' + plDuration(t)],
    [/^(\d+%) · [Rr]esets (.+)$/, (_, p, t) => p + ' · odnowienie: ' + plWhen(t)],
    [/^(\d+%) used, resets (.+)$/, (_, p, t) => 'Wykorzystano ' + p + ', odnowienie: ' + plWhen(t)],
    [/^resets in (.+)$/, (_, t) => 'odnowienie za ' + plDuration(t)],
    [/^(.+?) to send now$/, (_, k) => k + ', aby wysłać teraz'],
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
    // Autocompact announcement (text comes from the server, with numbers and model names).
    [/^Weekly · (all|All) models(: \d+%)?$/, (_, a, p) => 'Tydzień · wszystkie modele' + (p || '')],
    [/^Folders \((\d+)\)$/, (_, n) => 'Foldery (' + n + ')'],
    [/^Now: day (\d+) of (\d+)$/, (_, a, b) => 'Teraz: dzień ' + a + ' z ' + b],
    [/^Now: (?:(\d+) hr)? ?(?:(\d+) min)? of (\d+) hr$/, (_, h, m, t) =>
      'Teraz: ' + [h && h + ' godz.', m && m + ' min'].filter(Boolean).join(' ') + ' z ' + t + ' godz.'],
    [/^Heads up\. At this pace you[’']ll run out (.+?)(?:, before (today|tomorrow|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)[’']s reset)?\.$/,
      (_, when, reset) => 'Uwaga: w tym tempie limit skończy się ' + codeWhen(when) +
        (reset ? ', przed odnowieniem ' + codeWhen(reset) : '') + '.'],
    [/^Autocompact now defaults to (\S+) tokens$/, (_, n) => 'Automatyczne kompaktowanie domyślnie przy ' + n + ' tokenów'],
    [/^Auto will now compact near (\S+) tokens instead of (\S+)\. Quality should stay the same for most tasks at lower usage and cost, especially on long sessions\. You can change your model[’']s compaction threshold at any time with( \/autocompact\.)?$/,
      (_, a, b, cmd) => 'Tryb automatyczny będzie teraz kompaktować kontekst przy około ' + a + ' tokenów zamiast ' + b + '. W większości zadań jakość powinna zostać taka sama przy mniejszym zużyciu i koszcie, zwłaszcza w długich sesjach. Próg kompaktowania dla swojego modelu zmienisz w każdej chwili poleceniem' + (cmd ? ' /autocompact.' : '')],
    [/^Apply \(all models\)$/, () => 'Zastosuj (wszystkie modele)'],
    [/^Apply \((.+) only\)$/, (_, m) => 'Zastosuj (tylko ' + m + ')'],
    [/^Keep (\d+(?:\.\d+)?[KM])$/, (_, n) => 'Zostaw ' + n],
  ];
  function codePattern(value) {
    if (value.length > 400) return undefined;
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
  // Code tab transcript: every entry, tool rows included, sits inside [data-message-id],
  // so the whole transcript is protected. Only the app's own fixed tool-row labels and
  // statuses are translated there (exact strings from the app, or a verb + file name),
  // never message text: Claude's text is .standard-markdown / .progressive-markdown (the
  // .font-claude-response wrapper holds the whole turn, tool rows too), yours is
  // [data-transcript-words].
  const codeTranscriptStrong = 'script, style, noscript, svg, [data-claude-pl], [contenteditable], textarea, input, pre, code, iframe, ' +
    '[role="textbox"], [data-message-author-role], [data-testid="user-message"], [data-testid="assistant-message"], ' +
    '.font-claude-message, .standard-markdown, .progressive-markdown, .prose, [data-testid="artifact-content"], ' +
    '[data-transcript-words], .xterm, .monaco-editor, .cm-editor, [data-testid="chat-input"], [data-testid="session-row"], a[href]';
  const codeTranscriptLabels = new Set(["Setup", "Updating the plan", "Updated the plan", "Running an agent", "Ran an agent", "Reading a file", "Read a file", "Creating a file", "Created a file", "Editing a file", "Edited a file", "Editing files", "Edited files", "Editing a notebook", "Edited a notebook", "Opening file", "Opened file", "Updating file", "Updated file", "Closing file", "Closed file", "Deleting file", "Deleted file", "Searching files", "Searched files", "Sharing files", "Shared files", "Running code", "Ran code", "Looking for files", "Looked for files", "Searching past chats", "Searched past chats", "Searching project knowledge", "Searched project knowledge", "Reading memory", "Read memory", "Updating memory", "Updated memory", "Searching Google Drive", "Searched Google Drive", "Reading a page", "Read a page", "Searching the web", "Searched the web", "Stopping a command", "Stopped a command", "Running terminal", "Ran terminal", "Asking a question", "Asked a question", "Checking command output", "Checked command output", "Starting a plan", "Started a plan", "Listing files", "Listed files", "Marking chapter", "Marked chapter", "Suggesting skills", "Suggested skills", "Sending notification", "Sent notification", "Sending message", "Sent message", "Proposing a plan", "Proposed a plan", "Running skill", "Ran skill", "Loading tools", "Loaded tools", "Listing resources", "Listed resources", "Reading resource", "Read resource", "Starting preview", "Started preview", "Taking preview screenshot", "Taked preview screenshot", "Clicking preview element", "Clicked preview element", "Typing in preview", "Typed in preview", "Scrolling preview", "Scrolled preview", "Selecting preview element", "Selected preview element", "Running preview script", "Ran preview script", "Resizing preview", "Resized preview", "Stopping preview", "Stopped preview", "Listing previews", "Listed previews", "Taking preview snapshot", "Taked preview snapshot", "Filling preview field", "Filled preview field", "Viewing preview logs", "Viewed preview logs", "Viewing console logs", "Viewed console logs", "Viewing network activity", "Viewed network activity", "Inspecting preview element", "Inspected preview element", "Reading widget context", "Read widget context", "Running a command", "Ran a command", "Updating an artifact", "Updated an artifact", "Using an app", "Used an app", "Using artifacts", "Used artifacts", "Using artifact data", "Used artifact data", "Using artifact comments", "Used artifact comments", "Reading task", "Read task", "Listing tasks", "Listed tasks", "Stopping task", "Stopped task", "Reading project info", "Read project info", "Searching project", "Searched project", "Taking screenshot", "Taked screenshot", "Clicking", "Clicked", "Dragging", "Dragged", "Moving mouse", "Moved mouse", "Typing", "Typed", "Pressing key", "Pressed key", "Scrolling", "Scrolled", "Browser action", "Stopped reading file", "Stopped creating file", "Stopped editing file", "Stopped searching past chats", "Stopped searching project knowledge", "Stopped loading tools", "Stopped running the command", "Completed task", "Started task", "Reset task to pending", "Removed task", "Added task", "Updated task status", "Renamed task", "Updated task", "Failed", "Command failed", "Stopped", "Denied", "Blocked", "Needs approval", "Done", "Running", "Completed", "Queued", "Skipped", "Passed", "Starting…", "Today", "Yesterday", "Session was interrupted", "Just now", "just now"]);
  // A file name: no spaces, with a dot or a path separator, so a sentence never matches.
  const codeFileName = String.raw`([^\s]*[./\\][^\s]*)`;
  function codePlural(n, one, few, many) {
    n = Number(n);
    if (n === 1) return one;
    const tens = n % 100, units = n % 10;
    return units >= 2 && units <= 4 && (tens < 12 || tens > 14) ? few : many;
  }
  const codeAgo = { second: ['sekundę', 'sekundy', 'sekund'], minute: ['minutę', 'minuty', 'minut'],
                    hour: ['godzinę', 'godziny', 'godzin'], day: ['dzień', 'dni', 'dni'],
                    week: ['tydzień', 'tygodnie', 'tygodni'], month: ['miesiąc', 'miesiące', 'miesięcy'],
                    year: ['rok', 'lata', 'lat'] };
  const codeTranscriptPatterns = [
    [/^(\d+|a|an) (second|minute|hour|day|week|month|year)s? ago$/, (_, n, unit) => {
      const count = /^\d+$/.test(n) ? Number(n) : 1;
      return (count === 1 ? '' : count + ' ') + codePlural(count, ...codeAgo[unit]) + ' temu';
    }],
    [/^Ran (\d+) commands$/, (_, n) => 'Uruchomiono ' + n + ' ' + codePlural(n, 'polecenie', 'polecenia', 'poleceń')],
    [/^Ran (\d+) agents$/, (_, n) => 'Uruchomiono ' + n + ' ' + codePlural(n, 'agenta', 'agentów', 'agentów')],
    [/^Session was interrupted · worked on the next try$/, () => 'Sesja została przerwana · udało się za następnym razem'],
    [/^Sent for you: “Something went wrong while you were working\. Please continue from where you left off\.”$/,
      () => 'Wysłano za Ciebie: „Coś poszło nie tak podczas pracy. Kontynuuj od miejsca, w którym przerwano.”'],
    [/^Sent for you: “(.+)”$/s, (_, t) => 'Wysłano za Ciebie: „' + t + '”'],
    [new RegExp('^Writing ' + codeFileName + '$'), (_, f) => 'Zapisywanie ' + f],
    [new RegExp('^Editing ' + codeFileName + '$'), (_, f) => 'Edytowanie ' + f],
    [new RegExp('^Reading ' + codeFileName + '$'), (_, f) => 'Czytanie ' + f],
    [new RegExp('^Deleting ' + codeFileName + '$'), (_, f) => 'Usuwanie ' + f],
    [/^Writing project file (.+)$/, (_, f) => 'Zapisywanie pliku projektu ' + f],
    [/^Reading project file (.+)$/, (_, f) => 'Czytanie pliku projektu ' + f],
    [/^Deleting project file (.+)$/, (_, f) => 'Usuwanie pliku projektu ' + f],
    [/^Added task: (.+)$/, (_, t) => 'Dodano zadanie: ' + t],
    [/^Running skill: (.+)$/, (_, t) => 'Uruchamianie umiejętności: ' + t],
    [/^Ran skill: (.+)$/, (_, t) => 'Uruchomiono umiejętność: ' + t],
    [/^Ran a command \((\d+) failed\)$/, (_, n) => 'Uruchomiono polecenie (nieudane: ' + n + ')'],
    [/^Used (\d+) tools?$/, (_, n) => 'Użyto narzędzi: ' + n],
  ];
  function codeTranscriptLabel(value) {
    if (codeTranscriptLabels.has(value)) return codeLookup(value);
    for (const [pattern, replace] of codeTranscriptPatterns) if (pattern.test(value)) return value.replace(pattern, replace);
    return undefined;
  }
  function codeTranscriptText(node) {
    const original = node.nodeValue, value = original && original.trim();
    if (!value || value.length > 300) return;
    let polish = codeTranscriptLabel(value);
    if (polish === undefined && value.includes(', ')) {
      // A group of tool rows: "Ran a command, ran skill". Each later label starts lower-case.
      const parts = value.split(', ').map((part, i) => {
        const label = i === 0 ? part : part.charAt(0).toUpperCase() + part.slice(1);
        const translated = codeTranscriptLabel(label);
        return translated === undefined || i === 0 ? translated : translated.charAt(0).toLowerCase() + translated.slice(1);
      });
      if (parts.every(part => part !== undefined)) polish = parts.join(', ');
    }
    if (polish !== undefined) writeText(node, original.replace(value, polish));
  }
  function codeTranscriptScan(root) {
    if (root.closest(codeTranscriptStrong)) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: node => node.nodeType === Node.ELEMENT_NODE && node.matches(codeTranscriptStrong) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.nodeType === Node.TEXT_NODE) codeTranscriptText(node);
    }
  }
  function codeInTranscript(element) {
    return !!element.closest('[data-message-id]') && !element.closest(codeTranscriptStrong);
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
      else if (parent && codeInTranscript(parent)) codeTranscriptText(root);
      return;
    }
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    if (root.closest(codeProtected)) { codeFieldAttrs(root); codeListScan(root); if (root.closest('[data-message-id]')) codeTranscriptScan(root); return; }
    codeAttrs(root);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: node => {
        if (node.nodeType === Node.ELEMENT_NODE && node.matches(codeProtected)) { codeFieldAttrs(node); codeListScan(node); if (node.closest('[data-message-id]')) codeTranscriptScan(node); return NodeFilter.FILTER_REJECT; }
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
