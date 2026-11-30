  // Polish appears as one more tile in Claude's own language grid. Claude
  // still runs in English (United States); the add-on translates on top.
  let switchingBase = false;
  function languageItem(group, button) {
    let item = button;
    while (item.parentElement && item.parentElement !== group) item = item.parentElement;
    return item.parentElement === group ? item : null;
  }
  function englishName(item) {
    // Claude sorts by the English name, shown in the second line.
    const description = item.querySelector('span[lang]');
    const label = item.querySelector('span span') || item;
    return (description?.textContent || label.textContent || '').trim();
  }
  const collator = new Intl.Collator('en');
  async function selectPolish(picker) {
    const english = picker.querySelector('[role="radiogroup"] button[role="radio"][lang="en-US"]');
    if (english && english.getAttribute('aria-checked') !== 'true') {
      switchingBase = true;
      try { english.click(); } finally { switchingBase = false; }
    }
    await chooseMode('pl');
  }
  function ensureLanguageStyle() {
    if (document.getElementById('claude-pl-language-style')) return;
    const style = document.createElement('style');
    style.id = 'claude-pl-language-style';
    // The selected-language check is the button's second child (an icon
    // component), so hide that instead of looking for an <svg>.
    style.textContent = 'button[data-claude-pl-dim]{background:transparent!important;box-shadow:none!important}' +
      'button[data-claude-pl-dim]>:not(:first-child){visibility:hidden!important}';
    (document.head || document.documentElement).append(style);
  }
  function buildPolishTile(group, source, active, picker) {
    const sourceItem = languageItem(group, source);
    if (!sourceItem) return null;
    const tile = sourceItem.cloneNode(true);
    tile.dataset.claudePl = 'language';
    tile.dataset.claudePlActive = String(active);
    for (const el of [tile, ...tile.querySelectorAll('[id]')]) el.removeAttribute('id');
    const button = tile.matches('button') ? tile : tile.querySelector('button[role="radio"]');
    button.setAttribute('lang', 'pl');
    button.setAttribute('aria-checked', String(active));
    button.setAttribute('tabindex', '0');
    button.title = 'Nieoficjalne tłumaczenie Claude PL (wersja testowa). Brakujące teksty pozostają po angielsku.';
    const walker = document.createTreeWalker(button, NodeFilter.SHOW_TEXT);
    const texts = [];
    while (walker.nextNode()) if (walker.currentNode.nodeValue.trim()) texts.push(walker.currentNode);
    texts.forEach((node, index) => { node.nodeValue = index === 0 ? 'Polski' : index === 1 ? 'Polish · wersja testowa' : ''; });
    // Icons may live in a shadow root that cloneNode leaves out, so draw our
    // own check in the same slot, styled like Claude's.
    const sourceIcon = source.children[1];
    for (const extra of [...button.children].slice(1)) extra.remove();
    if (active) {
      const icon = document.createElement('span');
      icon.setAttribute('aria-hidden', 'true');
      const size = sourceIcon?.getBoundingClientRect().width || 16;
      icon.className = sourceIcon?.getAttribute('class') || '';
      icon.style.cssText = `display:inline-flex;width:${size}px;height:${size}px;flex-shrink:0;color:${sourceIcon ? getComputedStyle(sourceIcon).color : 'currentColor'}`;
      icon.innerHTML = '<svg viewBox="0 0 16 16" width="100%" height="100%" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 8.5l3 3 6-7"/></svg>';
      button.append(icon);
    }
    tile.addEventListener('click', event => {
      event.preventDefault();
      event.stopPropagation();
      selectPolish(picker);
    });
    return tile;
  }
  function renderLanguagePickers() {
    for (const [picker, tile] of panels) if (!picker.isConnected) { tile.remove(); panels.delete(picker); }
    for (const picker of findLanguagePickers()) {
      const group = picker.querySelector('[role="radiogroup"]');
      if (!group || !group.querySelector('button[role="radio"][lang]') || picker.closest('[data-message-author-role], .prose, [contenteditable], iframe')) continue;
      // If Claude ever ships an official Polish option, step aside.
      if (group.querySelector('button[role="radio"][lang^="pl"]:not([data-claude-pl] *):not([data-claude-pl])')) continue;
      if (!picker.dataset.claudePlWatch) {
        picker.dataset.claudePlWatch = '1';
        // Picking any other language turns the add-on off.
        picker.addEventListener('click', event => {
          const radio = event.target.closest('[role="radiogroup"] button[role="radio"][lang]');
          if (radio && !radio.closest('[data-claude-pl]') && !switchingBase) chooseMode('en');
        }, true);
      }
      ensureLanguageStyle();
      const english = group.querySelector('button[role="radio"][lang="en-US"]');
      const active = mode === 'pl' && english?.getAttribute('aria-checked') === 'true';
      let tile = panels.get(picker);
      if (!tile || tile.dataset.claudePlActive !== String(active) || tile.parentElement !== group) {
        const source = active ? english : group.querySelector('button[role="radio"][lang][aria-checked="false"]');
        const fresh = source && buildPolishTile(group, source, active, picker);
        if (!fresh) continue;
        tile?.remove();
        tile = fresh;
        panels.set(picker, tile);
      }
      if (saveFailed) tile.title = 'Nie zapisano wyboru. Ustawienie może zniknąć po ponownym uruchomieniu.';
      // Alphabetical by English name, like Claude's own list.
      const items = [...group.children].filter(item => item !== tile && (item.matches('button[role="radio"]') || item.querySelector('button[role="radio"]')));
      const next = items.find(item => item !== tile && collator.compare(englishName(item), 'Polish') > 0) || null;
      if (next ? tile.nextElementSibling !== next : group.lastElementChild !== tile) group.insertBefore(tile, next);
      const search = picker.querySelector('input[type="search"], input[placeholder="Search languages"], input[placeholder="Szukaj języka"]');
      const term = (search?.value || '').trim().toLowerCase();
      const hide = !!term && !['polski', 'polish', 'pl'].some(word => word.startsWith(term));
      if (tile.hidden !== hide) tile.hidden = hide;
      if (english) {
        if (active && !english.hasAttribute('data-claude-pl-dim')) english.setAttribute('data-claude-pl-dim', '');
        if (!active && english.hasAttribute('data-claude-pl-dim')) english.removeAttribute('data-claude-pl-dim');
      }
      if (mode !== 'pl') continue;
      if (search) for (const name of ['placeholder', 'aria-label']) if (search.getAttribute(name) === 'Search languages') writeAttribute(search, name, 'Szukaj języka');
      const dialog = picker.closest('[role="dialog"]');
      if (dialog) {
        const headings = [...dialog.querySelectorAll('h1,h2,h3,[role="heading"],[data-cds="DialogTitle"]')];
        const labelled = document.getElementById(dialog.getAttribute('aria-labelledby'));
        if (labelled && dialog.contains(labelled)) headings.push(labelled);
        for (const heading of headings) translateControl(heading, { 'Choose your language': 'Wybierz język' });
      }
    }
  }
