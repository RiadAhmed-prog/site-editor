// Saving: every change is written to this computer a moment after you stop typing.
import { $, h, fill } from './dom.js';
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
  var theirs = server.sections || [];
  var renamed = site.sections.length === theirs.length && site.sections.some(function (sec, i) { return sec.id !== theirs[i].id; });
  if (renamed) {
    site.sections.forEach(function (sec, i) {
      if (state.tab === 'sec-' + sec.id) state.tab = 'sec-' + theirs[i].id;
      sec.id = theirs[i].id;
    });
    ['order', 'hidden', 'menu_labels'].forEach(function (k) { if (server[k]) site[k] = server[k]; else delete site[k]; });
    hooks.renderPanel();
  }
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
  // The long text, with a shorter one that narrow windows show instead (see editor.css).
  // Counts kinds of files (page text, photo, ...), not single edits: say "changes", not a number.
  fill(pending, s.never_published ? [h('span', { class: 'long', text: 'Not published yet: press Publish to put your website online' }),
                                     h('span', { class: 'short', text: 'Not published yet' })]
              : n ? [h('span', { class: 'long', text: 'You have changes that are not on your website yet' }),
                     h('span', { class: 'short', text: 'Unpublished changes' })]
                  : [h('span', { class: 'long', text: 'Your website is up to date' }), h('span', { class: 'short', text: 'Up to date' })]);
  pending.classList.toggle('has', n > 0);
  $('#discard-btn').hidden = n === 0 || !!s.never_published;   // nothing published yet to go back to
  var live = $('#live-btn');
  live.hidden = !s.site_url || !!s.never_published;
  if (s.site_url) live.href = s.site_url;
}
