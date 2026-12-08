import { h, withClass } from '../dom.js';
import { site, state } from '../store.js';
import { changed } from '../save.js';
import { field, textInput, itemTools, addButton, monthLabel } from '../fields.js';
import { richField, FORMAT_HINT } from '../rich.js';

export function renderNews() {
  var list = h('div', { class: 'items' });
  site.news.forEach(function (item, i) {
    var isNew = item === state.newItem;
    var date = textInput(item, 'date', { placeholder: monthLabel(), required: true });
    list.append(h('div', { class: 'item' + (isNew ? ' new' : ''), 'data-new': isNew ? '1' : null },
      h('div', { class: 'item-head' },
        h('span', { class: 'item-sub', text: (i === 0 ? 'Newest · ' : '') + 'News item ' + (i + 1) }),
        itemTools(site.news, i, 'News item')),
      h('div', { class: 'item-body grid2' },
        field('Date', date, null, date.id),
        withClass(richField('What happened', item, 'text', null, { rows: 1, placeholder: 'e.g. Our paper was accepted to CoRL 2027.' }), 'news-text'))));
  });
  return h('div', {},
    h('h2', { text: 'News' }),
    h('p', { class: 'intro-note', text: 'Short, dated updates. The newest goes first. One sentence each is plenty.' }),
    addButton('Add a news item', function () {
      var item = { date: monthLabel(), text: '' };
      site.news.unshift(item);
      state.newItem = item;
      changed(true);
    }),
    list,
    FORMAT_HINT());
}

export default { id: 'news', label: 'News', anchor: '#news', render: renderNews };
