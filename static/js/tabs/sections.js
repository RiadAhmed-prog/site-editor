// Parts of the page the person adds themselves ("Awards", "Teaching", "Talks", ...). Each one gets
// its own tab. A section is either a list of lines (like Education) or plain paragraphs.
import { h, toast, confirmBox } from '../dom.js';
import { site, state } from '../store.js';
import { changed } from '../save.js';
import { field, textInput, itemTools, addButton } from '../fields.js';
import { richInput, richField, FORMAT_HINT } from '../rich.js';

// The built-in parts, in their usual order. The names match site_editor/build.py.
export var BUILT_IN = [
  ['news', 'News'],
  ['publications', 'Selected publications'],
  ['experience', 'Experience'],
  ['education', 'Education and honors']
];

var EXAMPLES = ['Awards', 'Teaching', 'Talks', 'Service', 'Projects', 'Skills', 'Hobbies'];

export function tabId(sec) { return 'sec-' + sec.id; }

function blankRow() { return { bold: '', rest: '', when: '', details: '' }; }

// Ids of the parts of the page, top to bottom. Same rule as section_order() in build.py.
export function pageOrder() {
  var ids = BUILT_IN.map(function (b) { return b[0]; }).concat(site.sections.map(function (s) { return s.id; }));
  var out = [];
  (site.order || []).forEach(function (id) { if (ids.indexOf(id) !== -1 && out.indexOf(id) === -1) out.push(id); });
  ids.forEach(function (id) { if (out.indexOf(id) === -1) out.push(id); });
  return out;
}

// True when a part has nothing that would show on the page (it is then left off, like build.py does).
export function isEmptyPart(id) {
  function filled(list, keys) {
    return (list || []).some(function (x) { return keys.some(function (k) { return ((x && x[k]) || '').trim(); }); });
  }
  if (id === 'news') return !filled(site.news, ['text']);
  if (id === 'publications') return !filled(site.publications, ['title']) && !(site.current_work || '').trim();
  if (id === 'experience') return !filled(site.experience, ['role', 'place']);
  if (id === 'education') return !filled(site.education, ['bold', 'rest']);
  var sec = site.sections.filter(function (s) { return s.id === id; })[0];
  if (!sec || !(sec.title || '').trim()) return true;
  return sec.layout === 'text' ? !sec.paragraphs.some(function (p) { return (p || '').trim(); }) : !filled(sec.items, ['bold', 'rest']);
}

export function partName(id) {
  var sec = site.sections.filter(function (s) { return s.id === id; })[0];
  if (sec) return (sec.title || '').trim() || 'New section (no name yet)';
  var built = BUILT_IN.filter(function (b) { return b[0] === id; })[0];
  return ((site.headings || {})[id] || '').trim() || (built ? built[1] : id);
}

// Move a part of the page up (-1) or down (+1).
export function movePart(id, d) {
  var order = pageOrder();
  var i = order.indexOf(id), j = i + d;
  if (i === -1 || j < 0 || j >= order.length) return;
  var before = site.order ? site.order.slice() : null;
  order[i] = order[j];
  order[j] = id;
  site.order = order;
  changed(true);
  toast('Moved "' + partName(id) + '" ' + (d < 0 ? 'up.' : 'down.'), 'Undo', function () {
    if (before) site.order = before; else delete site.order;
    changed(true);
  });
}

export function addSection() {
  var id;
  do { id = 'section-' + Math.random().toString(36).slice(2, 7); } while (pageOrder().indexOf(id) !== -1);
  var sec = { id: id, title: '', layout: 'rows', items: [blankRow()], paragraphs: [''] };
  site.sections.push(sec);
  state.tab = tabId(sec);
  state.newItem = sec;
  changed(true);
}

function hasContent(sec) {
  return sec.items.some(function (x) { return (x.bold || x.rest || x.when || x.details || '').trim(); }) ||
         sec.paragraphs.some(function (p) { return (p || '').trim(); });
}

function removeSection(sec) {
  var name = partName(sec.id);
  var ask = hasContent(sec)
    ? confirmBox('Remove "' + name + '"?', 'The section and everything in it will be removed from your page.', 'Remove')
    : Promise.resolve(true);
  ask.then(function (yes) {
    if (!yes) return;
    var i = site.sections.indexOf(sec);
    var at = pageOrder().indexOf(sec.id);
    site.sections.splice(i, 1);
    if (site.order) site.order = site.order.filter(function (id) { return id !== sec.id; });
    state.tab = 'about';
    changed(true);
    toast('"' + name + '" removed.', 'Undo', function () {
      // Put it back in its old place, keeping any moves made since.
      site.sections.splice(Math.min(i, site.sections.length), 0, sec);
      var order = pageOrder().filter(function (id) { return id !== sec.id; });
      order.splice(Math.min(at, order.length), 0, sec.id);
      site.order = order;
      state.tab = tabId(sec);
      changed(true);
    });
  });
}

function rowsEditor(sec) {
  var list = h('div', { class: 'items' });
  sec.items.forEach(function (x, i) {
    var cardTitle = h('div', { class: 'item-title', text: x.bold || x.rest || 'New line' });
    function retitle() { cardTitle.textContent = (x.bold || '').trim() || (x.rest || '').trim() || 'New line'; }
    list.append(h('div', { class: 'item', 'data-new': x === state.newItem ? '1' : null },
      h('div', { class: 'item-head' }, cardTitle, itemTools(sec.items, i, 'Line')),
      h('div', { class: 'item-body' },
        h('div', { class: 'grid3' },
          field('Bold part (optional)', textInput(x, 'bold', { placeholder: 'Best Teacher Award', onInput: retitle })),
          field('Rest of the line', textInput(x, 'rest', { placeholder: 'School, place or details', onInput: retitle })),
          field('Date (optional)', textInput(x, 'when', { placeholder: '2026' }))),
        richField('More detail (optional)', x, 'details', null, { rows: 1 }))));
  });
  return [
    addButton('Add a line', function () { var x = blankRow(); sec.items.unshift(x); state.newItem = x; changed(true); }),
    list
  ];
}

function textEditor(sec) {
  var paras = h('div', { class: 'items' });
  sec.paragraphs.forEach(function (_, i) {
    var holder = { v: sec.paragraphs[i] };
    paras.append(h('div', { class: 'item', 'data-new': state.newItem === sec.id + '-p-' + i ? '1' : null },
      h('div', { class: 'item-head' }, h('span', { class: 'item-sub', text: 'Paragraph ' + (i + 1) }), itemTools(sec.paragraphs, i, 'Paragraph')),
      h('div', { class: 'item-body' }, richInput(holder, 'v', { rows: 3, onInput: function (v) { sec.paragraphs[i] = v; },
        onParagraphs: function (more) {
          sec.paragraphs.splice.apply(sec.paragraphs, [i + 1, 0].concat(more));
          state.newItem = sec.id + '-p-' + (i + 1);
          changed(true);
        } }))));
  });
  return [
    paras,
    addButton('Add a paragraph', function () { sec.paragraphs.push(''); state.newItem = sec.id + '-p-' + (sec.paragraphs.length - 1); changed(true); })
  ];
}

function renderSection(sec) {
  var isNew = sec === state.newItem;
  var heading = h('h2', { text: (sec.title || '').trim() || 'New section' });
  var title = textInput(sec, 'title', {
    placeholder: 'e.g. ' + EXAMPLES.join(', '),
    onInput: function (v) {
      var b = document.querySelector('.tabs button[data-tab="' + tabId(sec) + '"]');
      if (b) b.textContent = v.trim() || 'New section';
      heading.textContent = v.trim() || 'New section';
    }
  });
  var layout = h('div', { class: 'choices' });
  [['rows', 'A list of lines, like Education'], ['text', 'Paragraphs of text, like the introduction']].forEach(function (c) {
    layout.append(h('label', {},
      h('input', { type: 'radio', name: 'layout-' + sec.id, value: c[0], 'data-focus': 'holds-' + c[0], checked: sec.layout === c[0], onchange: function () {
        sec.layout = c[0];
        if (c[0] === 'rows' && !sec.items.length) sec.items.push(blankRow());
        if (c[0] === 'text' && !sec.paragraphs.length) sec.paragraphs.push('');
        changed(true);
      } }),
      c[1]));
  });
  var order = pageOrder(), at = order.indexOf(sec.id);

  return h('div', {},
    heading,
    h('p', { class: 'intro-note', text: 'A part of the page you added. It appears on your website once it has a name and at least one line or paragraph.' }),
    h('div', { 'data-new': isNew ? '1' : null }, field('Name of this section (its heading on the page)', title)),
    h('div', { class: 'field' }, h('div', { class: 'label', text: 'What it holds' }), layout),
    h('div', { class: 'field' },
      h('div', { class: 'label', text: 'Place on the page' }),
      h('div', { class: 'inline' },
        h('span', { class: 'help', text: 'Part ' + (at + 1) + ' of ' + order.length + (at > 0 ? ', after "' + partName(order[at - 1]) + '"' : ', right after the introduction') + '.' }),
        h('button', { type: 'button', class: 'btn small', 'data-focus': 'up-' + sec.id, text: '↑ Move up', disabled: at === 0, onclick: function () { movePart(sec.id, -1); } }),
        h('button', { type: 'button', class: 'btn small', 'data-focus': 'down-' + sec.id, text: '↓ Move down', disabled: at === order.length - 1, onclick: function () { movePart(sec.id, 1); } }))),
    h('h3', { text: sec.layout === 'text' ? 'Text' : 'Lines' }),
    sec.layout === 'text' ? textEditor(sec) : rowsEditor(sec),
    FORMAT_HINT(),
    h('div', { class: 'danger-zone' },
      h('button', { type: 'button', class: 'btn', text: 'Remove this section', onclick: function () { removeSection(sec); } })));
}

// One editor tab per added section, made fresh each time the tab bar is drawn.
export function sectionTabs() {
  return site.sections.map(function (sec) {
    return { id: tabId(sec), label: (sec.title || '').trim() || 'New section', anchor: '#s-' + sec.id,
             render: function () { return renderSection(sec); } };
  });
}
