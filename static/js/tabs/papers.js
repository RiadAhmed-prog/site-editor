import { h, plain } from '../dom.js';
import { site, state, openPapers, hooks } from '../store.js';
import { changed } from '../save.js';
import { field, textInput, itemTools, addButton, linkRows } from '../fields.js';
import { richField, FORMAT_HINT } from '../rich.js';
import { scrollPreviewTo, currentAnchor } from '../preview.js';
import { mediaEditor } from './media.js';
import { partName } from './sections.js';

export function paperCard(pub, i) {
  var isOpen = openPapers.has(pub);
  var isNew = pub === state.newItem;
  var title = plain(pub.title).trim();
  var toggle = h('button', { type: 'button', text: isOpen ? 'Close' : 'Edit', onclick: function () {
    var closing = openPapers.has(pub);
    if (closing) openPapers.delete(pub); else openPapers.add(pub);
    hooks.renderPanel();
    if (closing && !pub.id) changed();
    if (openPapers.has(pub) && pub.id) scrollPreviewTo('#p-' + pub.id);
  } });
  var head = h('div', { class: 'item-head' },
    h('div', { style: 'min-width:0' },
      h('div', { class: 'item-title' + (title ? '' : ' empty'), text: title || 'No title yet (it will not show until it has one)' }),
      h('div', { class: 'item-sub', text: plain(pub.venue) || ' ' })),
    itemTools(site.publications, i, 'Entry', toggle));
  var card = h('div', { class: 'item' + (isNew ? ' new' : ''), 'data-new': isNew ? '1' : null }, head);
  if (!isOpen) return card;

  pub.links = pub.links || [];
  var body = h('div', { class: 'item-body' },
    field('Title', textInput(pub, 'title', { required: true })),
    field('Where the title links to (optional)', textInput(pub, 'title_url', { placeholder: 'https://…' }),
      'For example the paper, project or article page. Leave it empty if there is none.'),
    richField('People (authors, team)', pub, 'authors', 'Optional. Put your own name in bold: select it and press Bold.', { rows: 1 }),
    richField('Where and when', pub, 'venue', 'For example a journal or conference, a school, an event or a year.', { rows: 1 }),
    h('div', { class: 'field' },
      h('div', { class: 'label', text: 'Links under it' }),
      linkRows(pub.links, { labelPh: 'paper, arXiv, code…', urlPh: 'https://…' }),
      h('div', { class: 'help', text: 'For example: paper, slides, code, video. A link to an .mp4 video opens in the video player.' })),
    richField('Short description', pub, 'summary', 'Two or three plain sentences: what it is about, what you did, how it turned out.', { rows: 4 }),
    mediaEditor(pub));
  card.append(body);
  card.addEventListener('focusin', function () { if (pub.id && currentAnchor() !== '#p-' + pub.id) scrollPreviewTo('#p-' + pub.id); });
  return card;
}

export function renderPapers() {
  var list = h('div', { class: 'items' });
  site.publications.forEach(function (pub, i) { list.append(paperCard(pub, i)); });
  var name = partName('publications');
  return h('div', {},
    h('h2', { text: name === 'Selected publications' ? 'Papers' : name }),
    h('p', { class: 'intro-note', text: 'Papers, projects or other work, each with an optional picture or video. Press Edit on an entry to change it; the order here is the order on the website.' }),
    richField('Line under the "' + name + '" heading (optional)', site, 'publications_note', null, { rows: 1 }),
    addButton('Add an entry', function () {
      var pub = { id: '', title: '', title_url: '', authors: '**' + (site.name || '') + '**', venue: '', links: [], summary: '', media: { kind: 'none' } };
      site.publications.unshift(pub);
      openPapers.add(pub);
      state.newItem = pub;
      changed(true);
    }),
    list,
    h('h3', { text: 'Note at the end (optional)' }),
    richField(null, site, 'current_work', 'Shown after the last entry, for example work still in progress. Leave it empty to hide it.', { rows: 3 }),
    FORMAT_HINT());
}

export default { id: 'papers', label: 'Papers', anchor: '#publications', render: renderPapers };
