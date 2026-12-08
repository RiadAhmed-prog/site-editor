import { h } from '../dom.js';
import { site, state } from '../store.js';
import { changed } from '../save.js';
import { field, textInput, itemTools, addButton } from '../fields.js';
import { richField } from '../rich.js';

export function renderExperience() {
  var list = h('div', { class: 'items' });
  site.experience.forEach(function (x, i) {
    var isNew = x === state.newItem;
    list.append(h('div', { class: 'item' + (isNew ? ' new' : ''), 'data-new': isNew ? '1' : null },
      h('div', { class: 'item-head' },
        h('div', { class: 'item-title' + (x.role ? '' : ' empty'), text: x.role || 'New position' }),
        itemTools(site.experience, i, 'Position')),
      h('div', { class: 'item-body' },
        h('div', { class: 'grid3' },
          field('Job title (bold)', textInput(x, 'role', { placeholder: 'Research Intern' })),
          field('Where', textInput(x, 'place', { placeholder: 'Team, Company, City' })),
          field('Dates', textInput(x, 'when', { placeholder: 'May – Aug 2027' }))),
        richField('What you did (optional)', x, 'details', null, { rows: 1 }))));
  });
  return h('div', {},
    h('h2', { text: 'Experience' }),
    h('p', { class: 'intro-note', text: 'Jobs and positions, newest first.' }),
    addButton('Add a position', function () {
      var x = { role: '', place: '', when: '', details: '' };
      site.experience.unshift(x);
      state.newItem = x;
      changed(true);
    }),
    list);
}

export default { id: 'experience', label: 'Experience', anchor: '#experience', render: renderExperience };
