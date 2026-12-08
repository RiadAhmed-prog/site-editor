import { h } from '../dom.js';
import { site, state } from '../store.js';
import { changed } from '../save.js';
import { field, textInput, itemTools, addButton } from '../fields.js';

export function renderEducation() {
  var list = h('div', { class: 'items' });
  site.education.forEach(function (x, i) {
    var isNew = x === state.newItem;
    list.append(h('div', { class: 'item' + (isNew ? ' new' : ''), 'data-new': isNew ? '1' : null },
      h('div', { class: 'item-head' },
        h('div', { class: 'item-title', text: (x.bold || x.rest || 'New line') }),
        itemTools(site.education, i, 'Line')),
      h('div', { class: 'item-body grid3' },
        field('Bold part (optional)', textInput(x, 'bold', { placeholder: 'Ph.D. in Computer Science' })),
        field('Rest of the line', textInput(x, 'rest', { placeholder: 'University, or award details' })),
        field('Date', textInput(x, 'when', { placeholder: '2027' })))));
  });
  return h('div', {},
    h('h2', { text: 'Education and honors' }),
    h('p', { class: 'intro-note', text: 'Degrees usually have the degree name in the bold part. Awards usually leave the bold part empty.' }),
    addButton('Add a line', function () {
      var x = { bold: '', rest: '', when: '' };
      site.education.unshift(x);
      state.newItem = x;
      changed(true);
    }),
    list);
}

export default { id: 'education', label: 'Education', anchor: '#education', render: renderEducation };
