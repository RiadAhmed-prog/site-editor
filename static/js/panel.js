// The left side: the row of tabs and the form of whichever tab is open.
import { $, h, fill } from './dom.js';
import { state, hooks } from './store.js';
import { scrollPreviewTo } from './preview.js';
import { CONTENT_TABS, TOOL_TABS, tabById } from './tabs/index.js';
import { sectionTabs, addSection } from './tabs/sections.js';

function tabButton(t) {
  return h('button', { type: 'button', role: 'tab', 'data-tab': t.id, text: t.label, onclick: function () { showTab(t.id); } });
}

// Drawn again whenever the content changes, because added sections have tabs of their own.
export function buildTabs() {
  fill($('.tabs'),
    CONTENT_TABS.map(tabButton),
    sectionTabs().map(function (t) { var b = tabButton(t); b.classList.add('custom-tab'); return b; }),
    h('button', { type: 'button', class: 'add-tab', text: '+ New section', title: 'Add a part to your page, like Awards, Teaching or Talks',
      onclick: function () { addSection(); scrollPreviewTo('.footer'); } }),
    TOOL_TABS.map(tabButton));
}

export function renderPanel() {
  var pane = $('#editor-pane');
  var top = pane.scrollTop;
  var panel = $('#panel');
  var tab = tabById(state.tab);
  state.tab = tab.id;   // a removed section's tab falls back to the first tab
  buildTabs();
  fill(panel, tab.render());
  pane.scrollTop = top;
  document.querySelectorAll('.tabs button').forEach(function (b) {
    b.setAttribute('aria-selected', b.dataset.tab === state.tab ? 'true' : 'false');
  });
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
