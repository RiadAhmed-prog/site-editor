import { h, plain } from '../dom.js';
import { site, state, openPapers, hooks } from '../store.js';
import { changed } from '../save.js';
import { field, textInput, itemTools, addButton, linkRows } from '../fields.js';
import { richField, FORMAT_HINT } from '../rich.js';
import { scrollPreviewTo, currentAnchor } from '../preview.js';
import { mediaEditor } from './media.js';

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
      h('div', { class: 'item-title' + (title ? '' : ' empty'), text: title || 'Untitled paper (it will not show until it has a title)' }),
      h('div', { class: 'item-sub', text: plain(pub.venue) || ' ' })),
    itemTools(site.publications, i, 'Paper', toggle));
  var card = h('div', { class: 'item' + (isNew ? ' new' : ''), 'data-new': isNew ? '1' : null }, head);
  if (!isOpen) return card;

  pub.links = pub.links || [];
  var body = h('div', { class: 'item-body' },
    field('Title', textInput(pub, 'title', { required: true })),
    field('Where the title links to (optional)', textInput(pub, 'title_url', { placeholder: 'https://arxiv.org/abs/…' }),
      'Usually the arXiv or paper page. Leave it empty if there is none yet.'),
    richField('Authors', pub, 'authors', 'Put your own name in bold: select it and press Bold.', { rows: 1 }),
    richField('Where it appeared', pub, 'venue', 'For example "ICRA 2027" or "Under review at ICLR 2027". Conference names are usually in italic.', { rows: 1 }),
    h('div', { class: 'field' },
      h('div', { class: 'label', text: 'Links under the paper' }),
      linkRows(pub.links, { labelPh: 'paper, arXiv, code…', urlPh: 'https://…' }),
      h('div', { class: 'help', text: 'Common labels: paper, arXiv, code, video. A link to an .mp4 video opens in the video player.' })),
    richField('Short summary', pub, 'summary', 'Two or three plain sentences: the problem, what you did, the main result.', { rows: 4 }),
    mediaEditor(pub));
  card.append(body);
  card.addEventListener('focusin', function () { if (pub.id && currentAnchor() !== '#p-' + pub.id) scrollPreviewTo('#p-' + pub.id); });
  return card;
}

export function renderPapers() {
  var list = h('div', { class: 'items' });
  site.publications.forEach(function (pub, i) { list.append(paperCard(pub, i)); });
  return h('div', {},
    h('h2', { text: 'Papers' }),
    h('p', { class: 'intro-note', text: 'Press Edit on a paper to change it. The order here is the order on the website.' }),
    richField('Line under the "Selected publications" heading', site, 'publications_note', null, { rows: 1 }),
    addButton('Add a paper', function () {
      var pub = { id: '', title: '', title_url: '', authors: '**' + (site.name || '') + '**', venue: '', links: [], summary: '', media: { kind: 'none' } };
      site.publications.unshift(pub);
      openPapers.add(pub);
      state.newItem = pub;
      changed(true);
    }),
    list,
    h('h3', { text: 'Note about work in progress' }),
    richField(null, site, 'current_work', 'Shown under your papers. Good for a paper you are still writing. Leave it empty to hide it.', { rows: 3 }),
    FORMAT_HINT());
}

export default { id: 'papers', label: 'Papers', anchor: '#publications', render: renderPapers };
