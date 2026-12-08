import { h } from '../dom.js';
import { site, state } from '../store.js';
import { changed } from '../save.js';
import { field, textInput, textArea, itemTools, addButton, linkRows } from '../fields.js';
import { richInput, richField, FORMAT_HINT } from '../rich.js';

export function renderAbout() {
  var paras = h('div', { class: 'items' });
  site.bio.forEach(function (_, i) {
    var holder = { v: site.bio[i] };
    var r = richInput(holder, 'v', { rows: 3, onInput: function (v) { site.bio[i] = v; }, onParagraphs: function (more) {
      site.bio.splice.apply(site.bio, [i + 1, 0].concat(more));
      state.newItem = 'bio-' + (i + 1);
      changed(true);
    } });
    paras.append(h('div', { class: 'item', 'data-new': state.newItem === 'bio-' + i ? '1' : null },
      h('div', { class: 'item-head' }, h('span', { class: 'item-sub', text: 'Paragraph ' + (i + 1) }), itemTools(site.bio, i, 'Paragraph')),
      h('div', { class: 'item-body' }, r)));
  });
  return h('div', {},
    h('h2', { text: 'About me' }),
    h('p', { class: 'intro-note', text: 'The top of your website: your name, a short introduction and your links. Press Enter in a paragraph to start a new one.' }),
    FORMAT_HINT(),
    field('Your name', textInput(site, 'name')),
    h('h3', { text: 'Introduction' }),
    paras,
    addButton('Add a paragraph', function () { site.bio.push(''); state.newItem = 'bio-' + (site.bio.length - 1); changed(true); }),
    h('h3', { text: 'Line under the introduction' }),
    richField(null, site, 'looking', 'One highlighted line, for example what you are looking for or offering right now. Leave it empty to hide it.'),
    h('h3', { text: 'Links under the introduction' }),
    h('p', { class: 'help muted', text: 'For email, just type the address. A link to your CV is added when you upload one in the "Photo & CV" tab.' }),
    linkRows(site.links, { labelPh: 'e.g. GitHub', urlPh: 'https://… or an email address' }),
    h('h3', { text: 'Description for Google' }),
    field(null, textArea(site, 'description', { rows: 3 }),
      'One or two sentences that Google and link previews (LinkedIn, Slack, WhatsApp) show under your name.'));
}

export default { id: 'about', label: 'About me', anchor: '.intro', render: renderAbout };
