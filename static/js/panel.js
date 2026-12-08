// The left side: the row of tabs and the form of whichever tab is open.
import { $, h, fill } from './dom.js';
import { state, hooks } from './store.js';
import { scrollPreviewTo } from './preview.js';
import { TABS, tabById } from './tabs/index.js';

export function buildTabs() {
  fill($('.tabs'), TABS.map(function (t) {
    return h('button', { type: 'button', role: 'tab', 'data-tab': t.id, text: t.label, onclick: function () { showTab(t.id); } });
  }));
}

export function renderPanel() {
  var pane = $('#editor-pane');
  var top = pane.scrollTop;
  var panel = $('#panel');
  fill(panel, tabById(state.tab).render());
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
