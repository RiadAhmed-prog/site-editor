// Entry point: wire up the top bar, then either open the editor or ask to connect a repository.
import { $, undoLast, toast } from './dom.js';
import { api } from './api.js';
import { state, hooks, replaceSite } from './store.js';
import { save, setSaveState, renderStatus } from './save.js';
import { refreshPreview, resizePreview } from './preview.js';
import { renderPanel } from './panel.js';
import { openPublish, discardChanges } from './publish.js';
import { showSetup, hideSetup } from './setup.js';
import { guardWindowDrops } from './dropzone.js';
import { wireHelp, helpOnFirstVisit } from './help.js';

function ready() { return !!(state.setup && state.setup.linked); }

// Ask the editor program what is connected, then load the website (or show the setup page).
function boot() {
  return api('/api/setup').then(function (info) {
    state.setup = info;
    state.caps = info.capabilities || state.caps;
    if (!info.linked) {
      setSaveState('Not connected yet');
      showSetup(info, { onDone: boot });
      return null;
    }
    hideSetup();
    return api('/api/content').then(function (r) {
      replaceSite(r.site);
      state.status = r.status;
      renderStatus();
      setSaveState('saved');
      renderPanel();
      refreshPreview();
      helpOnFirstVisit();
    });
  }).catch(function (err) { setSaveState('error', err.message); });
}

function start() {
  hooks.boot = boot;
  document.querySelectorAll('.seg button').forEach(function (b) {
    b.addEventListener('click', function () {
      state.mode = b.dataset.mode;
      document.querySelectorAll('.seg button').forEach(function (x) { x.classList.toggle('on', x === b); });
      resizePreview();
    });
  });
  $('#publish-btn').addEventListener('click', openPublish);
  $('#discard-btn').addEventListener('click', discardChanges);
  window.addEventListener('resize', resizePreview);
  window.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); if (ready()) save(); }
    // Ctrl+Z inside a text box undoes typing as usual; elsewhere it undoes the last removal or design change.
    var typing = e.target.closest && e.target.closest('input[type=text], input:not([type]), textarea, [contenteditable]');
    if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'z' && !typing && ready()) {
      e.preventDefault();
      if (!undoLast()) toast('Nothing to undo.');
    }
  });
  window.addEventListener('beforeunload', function (e) {
    if (state.timer || state.saving) { save(); e.preventDefault(); e.returnValue = ''; }
  });
  guardWindowDrops();
  wireHelp();

  setInterval(function () { fetch('/api/ping').catch(function () {}); }, 60000);  // keeps the editor program running

  boot();
}

start();
