// The left side: the row of tabs and the form of whichever tab is open.
import { $, h, fill } from './dom.js';
import { site, state, hooks } from './store.js';
import { scrollPreviewTo } from './preview.js';
import { changed } from './save.js';
import { CONTENT_TABS, TOOL_TABS, tabById } from './tabs/index.js';
import { sectionTabs, addSection, partName, BUILT_IN } from './tabs/sections.js';
import { undoable } from './tabs/design.js';

// Which part of the page each content tab edits (for the "this part is hidden" notice).
var PART_OF_TAB = { news: 'news', papers: 'publications', experience: 'experience', education: 'education' };

function partOfTab(id) {
  if (PART_OF_TAB[id]) return PART_OF_TAB[id];
  return id.indexOf('sec-') === 0 ? id.slice(4) : null;
}

function tabButton(t) {
  // A built-in part renamed in the page (e.g. "Selected publications" to "Projects") shows that name on its tab.
  var part = PART_OF_TAB[t.id];
  var custom = part && site.headings && (site.headings[part] || '').trim();
  return h('button', { type: 'button', role: 'tab', 'data-tab': t.id, text: custom || t.label, onclick: function () { showTab(t.id); } });
}

function partBar(tabId) {
  var part = partOfTab(tabId);
  if (!part || (site.hidden || []).indexOf(part) !== -1) return null;
  var built = BUILT_IN.filter(function (b) { return b[0] === part; })[0];
  var heading = null;
  if (built) {
    site.headings = site.headings || {};
    var box = h('input', { type: 'text', value: (site.headings[part] || '').trim() || built[1], placeholder: built[1],
      'aria-label': 'Heading of this part on your page', oninput: function () {
        var v = box.value.trim();
        if (!v || v === built[1]) delete site.headings[part]; else site.headings[part] = box.value;
        var b = document.querySelector('.tabs button[data-tab="' + tabId + '"]');
        if (b) b.textContent = (v && v !== built[1]) ? v : tabById(tabId).label;
        changed();
      } });
    heading = h('label', { class: 'part-heading' }, h('span', { text: 'Heading on your page' }), box);
  }
  return h('div', { class: 'part-bar' }, heading,
    h('button', { type: 'button', class: 'btn small quiet', 'data-focus': 'hide-part', text: 'Hide this part',
      title: 'Leave this part off your website without deleting it', onclick: function () {
        var name = partName(part);
        undoable(['hidden'], '"' + name + '" is now hidden on your website.', function () {
          site.hidden = (site.hidden || []).concat([part]);
        });
      } }));
}

// Drawn again whenever the content changes, because added sections have tabs of their own.
// Content tabs (and "+ New section") come first; the tools (Design, Photo & CV, Settings) sit apart.
export function buildTabs() {
  fill($('.tabs'),
    h('div', { class: 'tab-group' },
      CONTENT_TABS.map(tabButton),
      sectionTabs().map(function (t) { var b = tabButton(t); b.classList.add('custom-tab'); return b; }),
      h('button', { type: 'button', class: 'add-tab', text: '+ New section', title: 'Add a part to your page, like Awards, Teaching or Talks',
        onclick: function () { addSection(); scrollPreviewTo(tabById(state.tab).anchor); } })),
    h('div', { class: 'tab-group tools' }, TOOL_TABS.map(tabButton)));
}

// A notice at the top of a tab whose part of the page is hidden in Design.
function hiddenNotice(tabId) {
  var part = partOfTab(tabId);
  if (!part || (site.hidden || []).indexOf(part) === -1) return null;
  return h('div', { class: 'notice' },
    h('span', { text: '"' + partName(part) + '" is hidden: it is not shown on your website.' }),
    h('button', { type: 'button', class: 'btn small', 'data-focus': 'unhide', text: 'Show it again', onclick: function () {
      site.hidden = site.hidden.filter(function (x) { return x !== part; });
      if (!site.hidden.length) delete site.hidden;
      changed(true);
      scrollPreviewTo(tabById(state.tab).anchor);
    } }));
}

export function renderPanel() {
  var pane = $('#editor-pane');
  var top = pane.scrollTop;
  var panel = $('#panel');
  // Remember which control had the keyboard focus, so it keeps it after the panel is redrawn.
  var active = document.activeElement;
  var focusKey = active && panel.contains(active) ? active.getAttribute('data-focus') : null;
  var tab = tabById(state.tab);
  state.tab = tab.id;   // a removed section's tab falls back to the first tab
  buildTabs();
  var content = tab.render();
  // The part bar goes right under the tab's heading and its one-line explanation.
  var bar = partBar(tab.id);
  var note = bar && content.querySelector('.intro-note');
  if (note) note.after(bar);
  fill(panel, hiddenNotice(tab.id), content);
  pane.scrollTop = top;
  document.querySelectorAll('.tabs button[role=tab]').forEach(function (b) {
    b.setAttribute('aria-selected', b.dataset.tab === state.tab ? 'true' : 'false');
  });
  if (focusKey) {
    var again = panel.querySelector('[data-focus="' + CSS.escape(focusKey) + '"]');
    // A move button that became disabled (the part reached the top or bottom): its partner instead.
    if (again && again.disabled && /^(up|down)-/.test(focusKey)) {
      again = panel.querySelector('[data-focus="' + CSS.escape(focusKey.replace(/^(up|down)/, function (m) { return m === 'up' ? 'down' : 'up'; })) + '"]');
    }
    if (!again || again.disabled) {
      // The control is gone (e.g. "Show it again" after showing it): the tab's heading keeps the place.
      again = panel.querySelector('h2');
      if (again) again.setAttribute('tabindex', '-1');
    }
    if (again) {
      again.focus({ preventScroll: true });
      // A moved part's arrows travel with it: keep them in view.
      if (/^(up|down)-/.test(focusKey)) again.scrollIntoView({ block: 'nearest' });
    }
  }
  if (state.newItem) {
    var el = panel.querySelector('[data-new="1"]');
    state.newItem = null;
    if (el) {
      el.scrollIntoView({ block: 'center' });
      var first = el.querySelector('.news-text .rich-box') || el.querySelector('input[type="text"], .rich-box');
      if (first) first.focus();
    }
  }
}

export function showTab(name) {
  state.tab = name;
  renderPanel();
  $('#editor-pane').scrollTop = 0;
  scrollPreviewTo(tabById(name).anchor);
}

hooks.renderPanel = renderPanel;
hooks.buildTabs = function () {
  buildTabs();
  document.querySelectorAll('.tabs button[role=tab]').forEach(function (b) {
    b.setAttribute('aria-selected', b.dataset.tab === state.tab ? 'true' : 'false');
  });
};
