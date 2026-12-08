// Saving: every change is written to this computer a moment after you stop typing.
import { $ } from './dom.js';
import { postJSON } from './api.js';
import { site, state, openPapers, hooks } from './store.js';
import { refreshPreview } from './preview.js';

export function setSaveState(kind, message) {
  var el = $('#save-state');
  el.classList.toggle('error', kind === 'error');
  el.textContent = {
    dirty: 'Saving soon…',
    saving: 'Saving…',
    saved: 'All changes saved on this computer',
    error: 'Not saved'
  }[kind] || kind;
  var banner = $('#error-banner');
  if (kind === 'error') { banner.textContent = message; banner.hidden = false; }
  else banner.hidden = true;
}

export function changed(rerender) {
  if (rerender) hooks.renderPanel();
  setSaveState('dirty');
  clearTimeout(state.timer);
  state.timer = setTimeout(save, 700);
}

export function save() {
  clearTimeout(state.timer);
  state.timer = null;
  if (state.saving) { state.again = true; return Promise.resolve(); }
  state.saving = true;
  setSaveState('saving');
  return postJSON('/api/content', { site: site }).then(function (r) {
    adoptServerFields(r.site);
    state.status = r.status;
    renderStatus();
    setSaveState('saved');
    refreshPreview();
  }, function (err) {
    setSaveState('error', err.message);
  }).then(function () {
    state.saving = false;
    if (state.again) { state.again = false; return save(); }
  });
}

export function flushSave() {
  if (state.timer || state.saving) return save();
  return Promise.resolve();
}

// The server fills in a few things (paper short names, mailto: links, the date).
export function adoptServerFields(server) {
  site.updated = server.updated;
  (server.publications || []).forEach(function (p, i) {
    var mine = site.publications[i];
    // A new paper's short name follows its title until the paper is closed.
    if (mine && !mine.id && p.id && !openPapers.has(mine)) mine.id = p.id;
  });
  (server.links || []).forEach(function (l, i) {
    var mine = site.links[i];
    if (mine && l.url === 'mailto:' + mine.url) mine.url = l.url;
  });
}

// ------------------------------------------------------------ status, top bar
export function renderStatus() {
  var s = state.status || { changes: [] };
  var n = s.changes.length;
  var pending = $('#pending');
  pending.textContent = n ? n + (n === 1 ? ' change is' : ' changes are') + ' not on your website yet'
                          : 'Your website is up to date';
  pending.classList.toggle('has', n > 0);
  $('#discard-btn').hidden = n === 0;
  if (s.site_url) $('#live-btn').href = s.site_url;
}
