// The left side: the row of tabs and the form of whichever tab is open.
import { $, h, fill } from './dom.js';
import { site, state, hooks } from './store.js';
import { scrollPreviewTo } from './preview.js';
import { changed } from './save.js';
import { CONTENT_TABS, TOOL_TABS, tabById } from './tabs/index.js';
import { sectionTabs, addSection, partName } from './tabs/sections.js';

// Which part of the page each content tab edits (for the "this part is hidden" notice).
var PART_OF_TAB = { news: 'news', papers: 'publications', experience: 'experience', education: 'education' };

function partOfTab(id) {
  if (PART_OF_TAB[id]) return PART_OF_TAB[id];
  return id.indexOf('sec-') === 0 ? id.slice(4) : null;
}

function tabButton(t) {
  return h('button', { type: 'button', role: 'tab', 'data-tab': t.id, text: t.label, onclick: function () { showTab(t.id); } });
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
  fill(panel, hiddenNotice(tab.id), tab.render());
  pane.scrollTop = top;
  document.querySelectorAll('.tabs button[role=tab]').forEach(function (b) {
    b.setAttribute('aria-selected', b.dataset.tab === state.tab ? 'true' : 'false');
  });
  if (focusKey) {
    var again = panel.querySelector('[data-focus="' + CSS.escape(focusKey) + '"]');
    if (again && !again.disabled) again.focus({ preventScroll: true });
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
