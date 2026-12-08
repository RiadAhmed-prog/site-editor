// Text boxes that show real bold, italic and links.
import { h, fill, nextId, plain } from './dom.js';
import { site } from './store.js';
import { changed } from './save.js';
import { field } from './fields.js';

// The page text is stored with a tiny syntax (**bold**, *italic*, [words](address), x_{sub}), the same
// one build.py reads. These boxes show real bold, italic and links instead, so nobody sees that syntax.
export function esc(s) {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

export function emphasisHTML(s) {
  return s.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
    .replace(/(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])/g, '<i>$1</i>')
    .replace(/_\{([^}]*)\}/g, '<sub>$1</sub>');
}

export function toHTML(text) {
  var links = [];
  var s = esc((text || '').replace(/\s+/g, ' ').trim()).replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, function (_, label, url) {
    links.push('<a href="' + url + '">' + emphasisHTML(label) + '</a>');
    return '\u0000' + (links.length - 1) + '\u0000';
  });
  return emphasisHTML(s).replace(/\u0000(\d+)\u0000/g, function (_, i) { return links[+i]; });
}

export function fromDOM(node) {
  var out = '';
  node.childNodes.forEach(function (n) {
    if (n.nodeType === 3) { out += n.nodeValue.replace(/ /g, ' '); return; }
    if (n.nodeType !== 1) return;
    var tag = n.tagName, inner = fromDOM(n), st = n.style || {};
    if (tag === 'BR' || tag === 'DIV' || tag === 'P') { out += ' ' + inner; return; }
    var core = inner.trim();
    if (!core) { out += inner; return; }
    var lead = inner.match(/^\s*/)[0], trail = inner.match(/\s*$/)[0], wrapped = core;
    if (tag === 'A' && n.getAttribute('href')) wrapped = '[' + core.replace(/[[\]]/g, '') + '](' + n.getAttribute('href').replace(/ /g, '%20') + ')';
    else if (tag === 'B' || tag === 'STRONG' || parseInt(st.fontWeight, 10) >= 600 || st.fontWeight === 'bold') wrapped = '**' + core + '**';
    else if (tag === 'I' || tag === 'EM' || st.fontStyle === 'italic') wrapped = '*' + core + '*';
    else if (tag === 'SUB') wrapped = '_{' + core + '}';
    out += lead + wrapped + trail;
  });
  return out;
}

export function cleanURL(url) {
  url = url.trim();
  if (/^[^@\s/:]+@[^@\s/]+\.[a-z]{2,}$/i.test(url)) return 'mailto:' + url;
  if (!/^(https?:|mailto:|#|\/)/i.test(url) && /^[\w-]+(\.[\w-]+)+(\/|$)/.test(url) && !/\.(pdf|mp4|jpg|png)$/i.test(url)) return 'https://' + url;
  return url;
}

export function richInput(obj, key, opts) {
  opts = opts || {};
  var box = h('div', {
    class: 'rich-box' + ((opts.rows || 2) > 2 ? ' tall' : ''), contenteditable: 'true', role: 'textbox',
    'aria-multiline': 'true', id: nextId(), 'data-placeholder': opts.placeholder || '', spellcheck: 'true'
  });
  box.innerHTML = toHTML(obj[key]);
  var pop = h('div', { class: 'link-pop', hidden: true });

  function sync() {
    if (!box.textContent.trim() && box.innerHTML) box.innerHTML = '';  // shows the grey hint again
    var v = fromDOM(box).replace(/\s+/g, ' ').replace(/^ /, '');
    obj[key] = v;
    if (opts.onInput) opts.onInput(v);
    changed();
  }

  function rangeInBox() {
    var sel = window.getSelection();
    if (sel.rangeCount && box.contains(sel.getRangeAt(0).commonAncestorContainer)) return sel.getRangeAt(0).cloneRange();
    var r = document.createRange();
    r.selectNodeContents(box);
    r.collapse(false);
    return r;
  }

  function linkAround(range) {
    for (var n = range.commonAncestorContainer; n && n !== box; n = n.parentNode) {
      if (n.tagName === 'A') return n;
    }
    return null;
  }

  function format(command) {
    box.focus();
    document.execCommand('styleWithCSS', false, false);
    document.execCommand(command);
    sync();
  }

  function openLink() {
    var range = rangeInBox();
    var existing = linkAround(range);
    var textIn = h('input', { type: 'text', value: existing ? existing.textContent : range.toString().trim(), placeholder: 'Words people click on' });
    var urlIn = h('input', { type: 'text', value: existing ? existing.getAttribute('href') : '', placeholder: 'https://…   or an email address' });
    var papers = h('select', { 'aria-label': 'Link to one of your papers' },
      h('option', { value: '', text: '…or link to one of your papers on this page' }),
      site.publications.filter(function (p) { return p.id && (p.title || '').trim(); }).map(function (p) {
        return h('option', { value: '#p-' + p.id, text: plain(p.title).slice(0, 70) });
      }));
    papers.addEventListener('change', function () {
      if (!papers.value) return;
      urlIn.value = papers.value;
      if (!textIn.value.trim()) textIn.value = papers.options[papers.selectedIndex].text.split(':')[0];
    });
    function close() { pop.hidden = true; box.focus(); }
    function apply() {
      var text = textIn.value.trim(), url = cleanURL(urlIn.value);
      if (!text || !url) { (text ? urlIn : textIn).focus(); return; }
      box.focus();
      var a = existing;
      if (a) {
        a.setAttribute('href', url);
        if (a.textContent !== text) a.textContent = text;
      } else {
        a = document.createElement('a');
        a.setAttribute('href', url);
        a.textContent = text;
        range.deleteContents();
        range.insertNode(a);
      }
      var after = document.createRange();
      after.setStartAfter(a);
      after.collapse(true);
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(after);
      pop.hidden = true;
      sync();
    }
    [textIn, urlIn].forEach(function (el) {
      el.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { e.preventDefault(); apply(); }
        if (e.key === 'Escape') { e.preventDefault(); close(); }
      });
    });
    fill(pop,
      h('div', {}, h('label', { text: 'Words people click on' }), textIn),
      h('div', {}, h('label', { text: 'Web address' }), urlIn),
      papers,
      h('div', { class: 'row' },
        existing ? h('button', { type: 'button', class: 'btn small quiet', text: 'Remove link', onclick: function () {
          existing.replaceWith(document.createTextNode(existing.textContent));
          pop.hidden = true;
          box.focus();
          sync();
        } }) : null,
        h('button', { type: 'button', class: 'btn small', text: 'Cancel', onclick: close }),
        h('button', { type: 'button', class: 'btn small primary', text: existing ? 'Save link' : 'Add link', onclick: apply })));
    pop.hidden = false;
    (textIn.value ? urlIn : textIn).focus();
  }

  box.addEventListener('input', sync);
  // In a list of paragraphs, Enter moves the words after the cursor into a new paragraph below.
  function splitAtCursor() {
    var sel = window.getSelection();
    if (!sel.rangeCount || !box.contains(sel.anchorNode)) return;
    var r = sel.getRangeAt(0);
    r.deleteContents();
    var tail = document.createRange();
    tail.setStart(r.endContainer, r.endOffset);
    tail.setEnd(box, box.childNodes.length);
    var holder = document.createElement('div');
    holder.appendChild(tail.extractContents());
    sync();
    opts.onParagraphs([fromDOM(holder).replace(/\s+/g, ' ').trim()]);
  }

  box.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') {
      e.preventDefault();  // each box is one paragraph
      if (opts.onParagraphs && !e.shiftKey) splitAtCursor();
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openLink(); }
  });
  box.addEventListener('paste', function (e) {
    e.preventDefault();  // paste words only, never someone else's fonts and colors
    var raw = (e.clipboardData || window.clipboardData).getData('text/plain');
    var paras = opts.onParagraphs ? raw.split(/\n\s*\n/).map(function (p) { return p.replace(/\s+/g, ' ').trim(); }).filter(Boolean) : [];
    if (paras.length > 1) {
      document.execCommand('insertText', false, paras[0]);
      sync();
      opts.onParagraphs(paras.slice(1));
      return;
    }
    document.execCommand('insertText', false, raw.replace(/\s+/g, ' '));
  });
  box.addEventListener('drop', function (e) { e.preventDefault(); });
  box.addEventListener('dblclick', function (e) {
    if (e.target.closest && e.target.closest('a') && box.contains(e.target)) openLink();
  });

  var keep = function (e) { e.preventDefault(); };  // keep the selected words selected
  var tools = h('div', { class: 'rich-tools' },
    h('button', { type: 'button', class: 'b', text: 'Bold', title: 'Make the selected words bold (Ctrl+B)', onmousedown: keep, onclick: function () { format('bold'); } }),
    h('button', { type: 'button', class: 'i', text: 'Italic', title: 'Make the selected words italic (Ctrl+I)', onmousedown: keep, onclick: function () { format('italic'); } }),
    h('button', { type: 'button', text: 'Link', title: 'Add a link, or change the link under the cursor (Ctrl+K)', onmousedown: keep, onclick: openLink }));
  var wrap = h('div', { class: 'rich' }, tools, box, pop);
  wrap.input = box;
  return wrap;
}

window.EditorFormat = { toHTML: toHTML, fromDOM: fromDOM };  // used by the automated tests

export function richField(labelText, obj, key, help, opts) {
  var r = richInput(obj, key, opts);
  var f = field(labelText, r, help);
  var label = f.querySelector('label');
  if (label) {
    label.addEventListener('click', function () { r.input.focus(); });
    r.input.setAttribute('aria-label', labelText);
  }
  return f;
}

export var FORMAT_HINT = function () {
  return h('p', { class: 'hint' },
    'To format words, select them and press ', h('b', { text: 'Bold' }), ', ', h('i', { text: 'Italic' }),
    ' or Link. To change or remove a link, click on it and press Link.');
};
