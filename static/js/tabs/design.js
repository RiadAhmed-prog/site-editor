// Design: how the website looks. Layout, ready-made looks, colors, fonts, sizes, the photo,
// which parts show and in what order, the menu, and the footer. Every choice is stored under
// "theme" (and a few top-level keys) in site.json; site_editor/themes.py turns them into CSS.
import { h, toast } from '../dom.js';
import { site } from '../store.js';
import { changed } from '../save.js';
import { field, textInput } from '../fields.js';
import { richField } from '../rich.js';
import { pageOrder, partName, movePart, BUILT_IN, tabId } from './sections.js';

var DEFAULT_ACCENT = '#1667c4';

// Small drawings of each layout (100 x 66), so people can see the difference before choosing.
var BAR = '<rect x="0" y="0" width="100" height="9" fill="#e9edf2"/><rect x="5" y="3" width="18" height="3" rx="1" fill="#59626d"/>';
var LINES = function (x, y, w, n) {
  var out = '';
  for (var i = 0; i < n; i++) out += '<rect x="' + x + '" y="' + (y + i * 6) + '" width="' + (i === n - 1 ? w * 0.6 : w) + '" height="2.4" rx="1" fill="#c3c9d1"/>';
  return out;
};
var PHOTO = function (x, y, s) { return '<rect x="' + x + '" y="' + y + '" width="' + s + '" height="' + s + '" rx="1.5" fill="#9db8d9"/>'; };
var HEAD = function (x, y) { return '<rect x="' + x + '" y="' + y + '" width="26" height="4" rx="1" fill="#3a4452"/>'; };
var MENU = function (active) {
  var out = '';
  for (var i = 0; i < 4; i++) out += '<rect x="' + (52 + i * 11.5) + '" y="3.3" width="8" height="2.4" rx="1" fill="' + (i === active ? '#1667c4' : '#9aa3ad') + '"/>';
  return out;
};
var DRAWINGS = {
  classic: HEAD(6, 7) + LINES(6, 15, 52, 3) + PHOTO(70, 7, 24) + HEAD(6, 38) + LINES(6, 46, 82, 3),
  menu: BAR + MENU(-1) + HEAD(6, 15) + LINES(6, 23, 52, 3) + PHOTO(70, 15, 22) + HEAD(6, 44) + LINES(6, 52, 82, 2),
  pages: BAR + MENU(1) + HEAD(6, 16) + LINES(6, 25, 88, 5),
  sidebar: PHOTO(6, 6, 20) + '<rect x="6" y="30" width="20" height="3" rx="1" fill="#3a4452"/>' + LINES(6, 37, 18, 4) +
           '<rect x="32" y="4" width="0.6" height="58" fill="#dfe2e6"/>' + HEAD(38, 6) + LINES(38, 14, 56, 3) + HEAD(38, 34) + LINES(38, 42, 56, 3)
};

var LAYOUTS = [
  ['classic', 'One page', 'Everything on one page, top to bottom. Simple and classic.'],
  ['menu', 'One page with a menu', 'A menu bar at the top jumps to each part. On phones it folds into a "Menu" drop-down.'],
  ['pages', 'Separate pages', 'The menu at the top shows one part at a time, like separate pages. Drop-down menu on phones.'],
  ['sidebar', 'Sidebar', 'Photo, name, links and the menu stay in a column on the left while the rest scrolls.']
];

// Ready-made looks: one click sets the choices in LOOK_KEYS at once (a key not listed goes back to
// its default). Everything stays changeable afterwards.
var LOOK_KEYS = ['layout', 'font', 'mode', 'photo_shape', 'accent'];
var LOOKS = [
  ['Classic', 'Original style', {}],
  ['Modern', 'Menu bar, clean font, teal', { layout: 'menu', font: 'modern', photo_shape: 'rounded', accent: '#0f766e' }],
  ['Elegant', 'Separate pages, serif, round photo', { layout: 'pages', font: 'elegant', photo_shape: 'circle', accent: '#7c3aed' }],
  ['Academic', 'Sidebar, book font', { layout: 'sidebar', font: 'book', accent: '#9f1239' }],
  ['Night', 'Menu bar, dark background', { layout: 'menu', font: 'modern', mode: 'dark', photo_shape: 'rounded', accent: '#60a5fa' }]
];

var COLORS = [
  ['', 'Blue (standard)', DEFAULT_ACCENT], ['#0f766e', 'Teal'], ['#15803d', 'Green'], ['#7c3aed', 'Purple'],
  ['#9f1239', 'Crimson'], ['#c2410c', 'Orange'], ['#334155', 'Slate'], ['#111111', 'Black']
];

var FONTS = [
  ['classic', 'Classic', 'Clean text, serif headings', "'Source Sans 3', 'Segoe UI', sans-serif", "Georgia, serif"],
  ['modern', 'Modern', 'One crisp font, bold headings', "Inter, 'Segoe UI', Roboto, sans-serif", "Inter, 'Segoe UI', Roboto, sans-serif"],
  ['book', 'Book', 'Serif everywhere, like a printed page', "'Source Serif 4', Georgia, serif", "'Source Serif 4', Georgia, serif"],
  ['elegant', 'Elegant', 'Soft text, stylish headings', "Lato, 'Segoe UI', sans-serif", "'Playfair Display', Georgia, serif"]
];

function theme() {
  if (!site.theme || typeof site.theme !== 'object') site.theme = {};
  return site.theme;
}
function get(key, dflt) { return (site.theme && site.theme[key]) || dflt; }
function set(key, value) {
  var t = theme();
  if (value === '' || value === false || value === null) delete t[key]; else t[key] = value;
  changed(true);
}
function hasMenu() { return ['menu', 'pages', 'sidebar'].indexOf(get('layout', 'classic')) !== -1; }

// A row of buttons where one is chosen.
function choice(key, options, dflt, label) {
  var now = get(key, dflt);
  return h('div', { class: 'seg-choice', role: 'radiogroup', 'aria-label': label || key }, options.map(function (o) {
    return h('button', { type: 'button', role: 'radio', class: now === o[0] ? 'on' : null, 'aria-checked': now === o[0] ? 'true' : 'false',
      title: o[2] || null, text: o[1], onclick: function () { set(key, o[0] === dflt ? '' : o[0]); } });
  }));
}

function layoutCards() {
  var now = get('layout', 'classic');
  return h('div', { class: 'layout-cards', role: 'radiogroup', 'aria-label': 'Layout' }, LAYOUTS.map(function (l) {
    var pic = h('div', { class: 'layout-pic' });
    pic.innerHTML = '<svg viewBox="0 0 100 66" aria-hidden="true"><rect width="100" height="66" fill="#fff"/>' + DRAWINGS[l[0]] + '</svg>';
    return h('button', { type: 'button', role: 'radio', class: 'layout-card' + (now === l[0] ? ' on' : ''), 'aria-checked': now === l[0] ? 'true' : 'false',
      onclick: function () { set('layout', l[0] === 'classic' ? '' : l[0]); } },
      pic, h('strong', { text: l[1] }), h('span', { text: l[2] }));
  }));
}

function looks() {
  return h('div', { class: 'looks' }, LOOKS.map(function (l) {
    return h('button', { type: 'button', class: 'look', onclick: function () {
      var before = JSON.stringify(site.theme || {});
      var t = theme();
      LOOK_KEYS.forEach(function (k) { if (l[2][k]) t[k] = l[2][k]; else delete t[k]; });
      changed(true);
      toast('"' + l[0] + '" look applied. Change any detail below.', 'Undo', function () { site.theme = JSON.parse(before); changed(true); });
    } }, h('span', { class: 'look-dot', style: 'background:' + (l[2].accent || DEFAULT_ACCENT) + (l[2].mode === 'dark' ? ';box-shadow:inset 0 0 0 5px #131518' : '') }),
      h('strong', { text: l[0] }), h('span', { text: l[1] }));
  }));
}

function colorPicker() {
  var now = (get('accent', '') || '').toLowerCase();
  var custom = h('input', { type: 'color', value: now || DEFAULT_ACCENT, 'aria-label': 'Any color', title: 'Pick any color',
    oninput: function () { theme().accent = custom.value; changed(); markSwatches(custom.value); },
    onchange: function () { changed(true); } });
  var swatches = COLORS.map(function (c) {
    return h('button', { type: 'button', class: 'swatch', 'data-color': c[0], title: c[1], 'aria-label': c[1],
      style: 'background:' + (c[2] || c[0]), onclick: function () { set('accent', c[0]); } });
  });
  function markSwatches(value) {
    swatches.forEach(function (s) { s.classList.toggle('on', s.dataset.color === value); });
  }
  markSwatches(now);
  return h('div', { class: 'swatches' }, swatches, h('label', { class: 'swatch-custom', title: 'Pick any color' }, custom, 'Any color…'));
}

function fontCards() {
  var now = get('font', 'classic');
  return h('div', { class: 'font-cards', role: 'radiogroup', 'aria-label': 'Fonts' }, FONTS.map(function (f) {
    return h('button', { type: 'button', role: 'radio', class: 'font-card' + (now === f[0] ? ' on' : ''), 'aria-checked': now === f[0] ? 'true' : 'false',
      onclick: function () { set('font', f[0] === 'classic' ? '' : f[0]); } },
      h('span', { class: 'font-sample', style: 'font-family:' + f[4], text: 'Aa' }),
      h('strong', { text: f[1] }), h('span', { text: f[2] }));
  }));
}

// Every part of the page: its heading, whether it shows, its menu name, and its place.
function partsEditor() {
  site.headings = site.headings || {};
  var hidden = site.hidden || [];
  var labels = site.menu_labels || {};
  var menu = hasMenu();
  var order = pageOrder();

  function labelBox(id, placeholder) {
    var box = h('input', { type: 'text', class: 'menu-label', value: labels[id] || '', placeholder: placeholder,
      'aria-label': 'Name in the menu', title: 'A shorter name for the menu (optional)',
      oninput: function () {
        site.menu_labels = site.menu_labels || {};
        if (box.value.trim()) site.menu_labels[id] = box.value; else delete site.menu_labels[id];
        changed();
      } });
    return box;
  }

  var rows = order.map(function (id, i) {
    var sec = (site.sections || []).filter(function (s) { return s.id === id; })[0];
    var built = BUILT_IN.filter(function (b) { return b[0] === id; })[0];
    var name = sec ? textInput(sec, 'title', { placeholder: 'Name of this section', onInput: function (v) {
      var b = document.querySelector('.tabs button[data-tab="' + tabId(sec) + '"]');
      if (b) b.textContent = v.trim() || 'New section';
    } }) : textInput(site.headings, id, { placeholder: built[1] });
    name.setAttribute('aria-label', 'Heading of part ' + (i + 1));
    var show = h('input', { type: 'checkbox', checked: hidden.indexOf(id) === -1, onchange: function () {
      var list = (site.hidden || []).filter(function (x) { return x !== id; });
      if (!show.checked) list.push(id);
      if (list.length) site.hidden = list; else delete site.hidden;
      changed(true);
    } });
    return h('div', { class: 'part-row' + (show.checked ? '' : ' off') },
      h('span', { class: 'order-num', text: String(i + 1) }),
      h('div', { class: 'part-names' }, name, menu ? labelBox(id, 'Menu name: ' + partName(id)) : null),
      h('label', { class: 'part-show', title: 'Show this part on the website' }, show, 'Show'),
      h('div', { class: 'item-tools' },
        h('button', { type: 'button', text: '↑', title: 'Move up', 'aria-label': 'Move up', disabled: i === 0, onclick: function () { movePart(id, -1); } }),
        h('button', { type: 'button', text: '↓', title: 'Move down', 'aria-label': 'Move down', disabled: i === order.length - 1, onclick: function () { movePart(id, 1); } })));
  });

  var intro = h('div', { class: 'part-row fixed' },
    h('span', { class: 'order-num', text: '·' }),
    h('div', { class: 'part-names' }, h('span', { class: 'part-fixed', text: 'Introduction (name, photo, about you): always first' }),
      menu ? labelBox('intro', 'Menu name: ' + (get('layout') === 'pages' ? 'Home' : 'About')) : null));
  return h('div', { class: 'parts' }, intro, rows);
}

function renderDesign() {
  var layout = get('layout', 'classic');
  return h('div', {},
    h('h2', { text: 'Design' }),
    h('p', { class: 'intro-note', text: 'How your website looks. Every change shows in the preview right away; try things freely, the Undo in each message puts it back.' }),

    h('h3', { text: 'Ready-made looks' }),
    h('p', { class: 'help muted', text: 'A quick start: one click sets the layout, font and colors together. You can still change each detail below.' }),
    looks(),

    h('h3', { text: 'Layout' }),
    layoutCards(),

    h('h3', { text: 'Colors' }),
    h('div', { class: 'label', text: 'Color of links and highlights' }),
    colorPicker(),
    h('div', { class: 'field' }, h('div', { class: 'label', text: 'Background' }),
      choice('mode', [['light', 'Light'], ['dark', 'Dark'], ['auto', 'Automatic', "Follows each visitor's device setting"]], 'light', 'Background'),
      get('mode') === 'auto' ? h('div', { class: 'help', text: 'Light or dark, following the setting on each visitor\'s phone or computer.' }) : null),

    h('h3', { text: 'Fonts and sizes' }),
    fontCards(),
    h('div', { class: 'grid-half' },
      h('div', { class: 'field' }, h('div', { class: 'label', text: 'Text size' }),
        choice('size', [['small', 'Smaller'], ['normal', 'Normal'], ['large', 'Larger']], 'normal', 'Text size')),
      h('div', { class: 'field' }, h('div', { class: 'label', text: 'Page width' }),
        choice('width', [['narrow', 'Narrow'], ['normal', 'Normal'], ['wide', 'Wide']], 'normal', 'Page width'))),

    h('h3', { text: 'Photo' }),
    h('div', { class: 'grid-half' },
      h('div', { class: 'field' }, h('div', { class: 'label', text: 'Shape' }),
        choice('photo_shape', [['square', 'Square'], ['rounded', 'Rounded'], ['circle', 'Circle']], 'square', 'Photo shape')),
      layout === 'sidebar' ? null : h('div', { class: 'field' }, h('div', { class: 'label', text: 'Side' }),
        choice('photo_side', [['left', 'Left'], ['right', 'Right']], 'right', 'Photo side'))),
    h('label', { class: 'check' },
      h('input', { type: 'checkbox', checked: !get('hide_paper_media', false), onchange: function (e) { set('hide_paper_media', !e.target.checked); } }),
      'Show pictures and videos next to papers'),

    h('h3', { text: 'Parts of the page' }),
    h('p', { class: 'help muted' }, 'Rename a heading, hide a part without deleting it, or move it up and down. ',
      hasMenu() ? 'The small box under each name is an optional shorter name for the menu. ' : '',
      'To add a part, press ', h('b', { text: '+ New section' }), ' in the row of tabs.'),
    partsEditor(),

    h('h3', { text: 'Bottom of the page and browser tab' }),
    richField('Footer text (optional)', site, 'footer', 'For example: © 2026 Your Name, or a line about how to reach you.', { rows: 1 }),
    h('label', { class: 'check' },
      h('input', { type: 'checkbox', checked: !get('hide_updated', false), onchange: function (e) { set('hide_updated', !e.target.checked); } }),
      'Show "Last updated" with the month at the bottom'),
    field('Title in the browser tab (optional)', textInput(site, 'page_title', { placeholder: site.name || 'Your name' }),
      'What shows on the browser tab and in search results. Leave empty to use your name.'),

    h('div', { class: 'danger-zone' },
      h('button', { type: 'button', class: 'btn', text: 'Back to the standard look', onclick: function () {
        var before = site.theme;
        delete site.theme;
        changed(true);
        toast('Standard look restored. Your text, order and headings are unchanged.', 'Undo', function () { site.theme = before; changed(true); });
      } }),
      h('span', { class: 'help', text: ' Resets layout, colors, fonts and sizes. Your text stays.' })));
}

export default { id: 'design', label: 'Design', anchor: '.intro', render: renderDesign };
