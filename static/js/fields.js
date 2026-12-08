// Form building blocks: labelled fields, text boxes, and the Up / Down / Remove tools on list items.
import { h, nextId, toast } from './dom.js';
import { changed } from './save.js';

export function field(labelText, control, help, id) {
  return h('div', { class: 'field' },
    labelText ? h('label', { for: id || control.id || null, text: labelText }) : null,
    control,
    help ? h('div', { class: 'help', text: help }) : null);
}

export function textInput(obj, key, opts) {
  opts = opts || {};
  var input = h('input', {
    type: 'text', id: nextId(), value: obj[key] || '', placeholder: opts.placeholder || null,
    class: opts.short ? 'short' : null,
    oninput: function () {
      obj[key] = input.value;
      if (opts.required) input.classList.toggle('invalid', !input.value.trim());
      if (opts.onInput) opts.onInput(input.value);
      changed();
    }
  });
  if (opts.required && !input.value.trim()) input.classList.add('invalid');
  return input;
}

export function autoGrow(ta) {
  ta.style.height = 'auto';
  ta.style.height = (ta.scrollHeight + 2) + 'px';
}

export function textArea(obj, key, opts) {
  opts = opts || {};
  var ta = h('textarea', {
    id: nextId(), rows: opts.rows || 2, placeholder: opts.placeholder || null,
    oninput: function () { obj[key] = ta.value; autoGrow(ta); if (opts.onInput) opts.onInput(ta.value); changed(); }
  });
  ta.value = obj[key] || '';
  requestAnimationFrame(function () { autoGrow(ta); });
  return ta;
}

export function moveItem(list, i, d) {
  var j = i + d;
  if (j < 0 || j >= list.length) return;
  var t = list[i]; list[i] = list[j]; list[j] = t;
  changed(true);
}

export function removeItem(list, i, what) {
  var item = list.splice(i, 1)[0];
  changed(true);
  toast(what + ' removed.', 'Undo', function () { list.splice(i, 0, item); changed(true); });
}

export function itemTools(list, i, what, extra) {
  return h('div', { class: 'item-tools' },
    extra || null,
    h('button', { type: 'button', text: '↑ Up', title: 'Move up', disabled: i === 0, onclick: function () { moveItem(list, i, -1); } }),
    h('button', { type: 'button', text: '↓ Down', title: 'Move down', disabled: i === list.length - 1, onclick: function () { moveItem(list, i, 1); } }),
    h('button', { type: 'button', class: 'remove', text: 'Remove', onclick: function () { removeItem(list, i, what); } }));
}

export function addButton(label, onclick) {
  return h('button', { type: 'button', class: 'btn add', text: '+ ' + label, onclick: onclick });
}

var EMAIL = /^[^@\s/:]+@[^@\s/]+\.[a-z]{2,}$/i;

export function linkRows(list, opts) {
  opts = opts || {};
  var rows = h('div', { class: 'mini-rows' });
  if (list.length) {
    rows.append(h('div', { class: 'mini-row mini-head', 'aria-hidden': 'true' },
      h('span', { text: 'Text shown' }), h('span', { text: 'Goes to (web address or e-mail)' }), h('span', {})));
  }
  list.forEach(function (link, i) {
    var before = (link.label || '').trim();
    var url = textInput(link, 'url', { placeholder: opts.urlPh || 'https://…' });
    url.setAttribute('aria-label', 'Where link ' + (i + 1) + ' goes');
    var label = textInput(link, 'label', { placeholder: opts.labelPh || 'Label', onInput: function (v) {
      // Typing an e-mail address as the text: send the link there too, unless it already goes somewhere else.
      var address = (link.url || '').replace(/^mailto:/, '').trim();
      if (EMAIL.test(v.trim()) && (!address || address === before || /example\.com$/.test(address))) {
        link.url = 'mailto:' + v.trim();
        url.value = link.url;
      }
      before = v.trim();
    } });
    label.setAttribute('aria-label', 'Text shown for link ' + (i + 1));
    rows.append(h('div', { class: 'mini-row' }, label, url,
      h('button', { type: 'button', class: 'x', title: 'Remove this link', 'aria-label': 'Remove this link', text: '✕',
        onclick: function () { removeItem(list, i, 'Link'); } })));
  });
  rows.append(h('div', {}, addButton('Add a link', function () {
    list.push({ label: '', url: '' });
    changed(true);
  })));
  return rows;
}

export function monthLabel() {
  var d = new Date();
  return d.toLocaleString('en-US', { month: 'short' }) + ' ' + d.getFullYear();
}
