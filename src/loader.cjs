'use strict';
const { app, session, ipcMain, Menu } = require('electron');
const path = require('node:path');
const fs = require('node:fs');
function diagnostic(event) {
  if (process.env.CLAUDE_PL_TEST_STATUS) {
    try { fs.appendFileSync(process.env.CLAUDE_PL_TEST_STATUS, event + '\n', { mode: 0o600 }); } catch (_) {}
  }
}
diagnostic('loader-start');
const addon = path.join(process.resourcesPath, 'claude-pl-extension');
const settings = path.resolve(process.resourcesPath, '..', '..', '..', 'preferences.json');
let mode = 'pl';
try {
  if (!fs.lstatSync(settings).isSymbolicLink()) {
    const saved = JSON.parse(fs.readFileSync(settings, 'utf8'));
    if (saved.mode === 'pl' || saved.mode === 'en') mode = saved.mode;
  }
} catch (_) {}
const updateMenu = require(path.join(addon, 'native-menu.cjs'))(Menu,
  JSON.parse(fs.readFileSync(path.join(addon, 'native-labels.json'), 'utf8')), () => mode);
const installed = new WeakSet();
const contents = new Set();
function allowedUrl(url) {
  try { const u = new URL(url); return u.protocol === 'https:' && ['claude.ai', 'claude.com'].includes(u.hostname); }
  catch (_) { return false; }
}
function checkSender(event) {
  if (!contents.has(event.sender) || !event.senderFrame || event.senderFrame !== event.sender.mainFrame || !allowedUrl(event.senderFrame.url)) {
    throw new Error('Claude PL: unavailable on this page');
  }
}
ipcMain.handle('claude-pl:locale:get', event => { checkSender(event); diagnostic('renderer-ready'); return { mode, saved: true }; });
ipcMain.handle('claude-pl:locale:set', (event, requested) => {
  checkSender(event);
  if (requested !== 'pl' && requested !== 'en') throw new Error('Claude PL: invalid locale');
  const temporary = settings + '.' + process.pid + '.tmp';
  let saved = false;
  try {
    fs.writeFileSync(temporary, JSON.stringify({ mode: requested }) + '\n', { mode: 0o600, flag: 'wx' });
    fs.renameSync(temporary, settings);
    saved = true;
  } catch (_) {
    try { fs.unlinkSync(temporary); } catch (_) {}
  }
  mode = requested;
  updateMenu();
  for (const target of contents) {
    if (!target.isDestroyed() && allowedUrl(target.getURL())) target.send('claude-pl:locale:changed', mode);
  }
  return { mode, saved };
});
function installForSession(target) {
  if (!target || installed.has(target)) return;
  target.registerPreloadScript({ type: 'frame', id: 'claude-pl-ui', filePath: path.join(addon, 'addon-preload.cjs'),
    matches: ['https://claude.ai/*', 'https://claude.com/*'] });
  installed.add(target);
  diagnostic('preload-registered');
}
app.on('web-contents-created', (_event, target) => {
  contents.add(target);
  target.once('destroyed', () => contents.delete(target));
  installForSession(target.session);
  if (process.env.CLAUDE_PL_TEST_STATUS) target.on('console-message', (event, _level, oldMessage) => {
    const message = event.message || oldMessage;
    if (message === 'ClaudePL:UI:ready' || /^ClaudePL:UI:(TypeError|ReferenceError|SyntaxError|Error):\d+$/.test(message)) diagnostic(message);
  });

});
app.whenReady().then(() => installForSession(session.defaultSession)).catch(() => {
  console.warn('Claude PL: nie udało się załadować lokalnego dodatku.');
});


