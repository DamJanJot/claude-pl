'use strict';
// Only fixed application-menu branches. Never descend into recent files,
// projects or other user-generated submenus. No menu action is invoked.
module.exports = function installNativeMenu(Menu, dictionary, getMode) {
  const originals = new WeakMap();
  const roots = new Set(['File', 'Edit', 'View', 'Go', 'Help', 'Window']);
  const branches = new Set(['Split View', 'Troubleshooting']);
  const normalize = value => value.replace(/&/g, '').replace(/\.\.\./g, '…');
  function update(menu, top = true) {
    for (const item of menu?.items || []) {
      let original = originals.get(item);
      if (!original) {
        const label = item.label;
        if (typeof label !== 'string') continue;
        const key = normalize(label);
        if (top ? !roots.has(key) : !Object.hasOwn(dictionary, key)) continue;
        original = { label, key };
        originals.set(item, original);
      }
      item.label = getMode() === 'pl' ? dictionary[original.key] : original.label;
      if (top || branches.has(original.key)) update(item.submenu, false);
    }
  }
  const originalBuild = Menu.buildFromTemplate;
  Menu.buildFromTemplate = function (...args) {
    const menu = originalBuild.apply(this, args);
    update(menu);
    return menu;
  };
  const originalSet = Menu.setApplicationMenu;
  Menu.setApplicationMenu = function (menu) { update(menu); return originalSet.call(this, menu); };
  return () => {
    const menu = Menu.getApplicationMenu();
    if (menu) { update(menu); originalSet.call(Menu, menu); }
  };
};
