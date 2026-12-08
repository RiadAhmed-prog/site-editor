// A dashed box you can drag a file onto. Clicking it (or pressing Enter) opens the usual file chooser.
import { h, toast } from './dom.js';

// Some systems do not report a type for every file, so the file name's ending counts too.
var ENDINGS = {
  'image/*': ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tif', '.tiff', '.heic', '.avif'],
  'video/*': ['.mp4', '.mov', '.m4v', '.webm', '.mkv', '.avi'],
  'application/pdf': ['.pdf']
};

export function fileMatches(file, accept) {
  var type = (file.type || '').toLowerCase();
  var name = (file.name || '').toLowerCase();
  function endsWith(ending) { return name.slice(-ending.length) === ending; }
  return (accept || '').split(',').some(function (rule) {
    rule = rule.trim().toLowerCase();
    if (!rule) return false;
    if (rule.charAt(0) === '.') return endsWith(rule);
    if ((ENDINGS[rule] || []).some(endsWith)) return true;
    if (rule.slice(-2) === '/*') return type.indexOf(rule.slice(0, -1)) === 0;
    return type === rule;
  });
}

export function isVideoFile(file) { return fileMatches(file, 'video/*'); }

// opts: accept, label, hint, preview (a node shown inside the box), wrong (message for a wrong file), onFile(file)
export function dropZone(opts) {
  var input = h('input', { type: 'file', accept: opts.accept, hidden: true, tabindex: '-1', onchange: function () {
    var file = input.files[0];
    input.value = '';  // so choosing the same file again still counts as a change
    if (file) opts.onFile(file);
  } });

  var zone = h('div', { class: 'drop', role: 'button', tabindex: '0', 'aria-label': opts.label },
    opts.preview || null,
    h('div', { class: 'drop-text' },
      h('strong', { text: opts.label }),
      h('span', { text: opts.hint || 'or click here to choose a file' })),
    input);

  zone.addEventListener('click', function (e) { if (e.target !== input) input.click(); });
  zone.addEventListener('keydown', function (e) {
    if (e.target === zone && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); input.click(); }
  });

  // dragenter/dragleave also fire for the box's children; counting keeps the highlight steady.
  var depth = 0;
  zone.addEventListener('dragenter', function (e) { e.preventDefault(); depth += 1; zone.classList.add('over'); });
  zone.addEventListener('dragover', function (e) { e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; });
  zone.addEventListener('dragleave', function () { depth = Math.max(0, depth - 1); if (!depth) zone.classList.remove('over'); });
  zone.addEventListener('drop', function (e) {
    e.preventDefault();
    depth = 0;
    zone.classList.remove('over');
    var files = Array.prototype.slice.call((e.dataTransfer && e.dataTransfer.files) || []);
    if (!files.length) { toast('Drag a file from a folder on your computer.'); return; }
    var file = files.filter(function (f) { return fileMatches(f, opts.accept); })[0];
    if (!file) { toast(opts.wrong || 'That kind of file does not fit here.'); return; }
    opts.onFile(file);
  });
  return zone;
}

// Without this, a file dropped next to a box would replace the editor with that file.
// It also marks the page while a file is being dragged, so every drop box lights up.
export function guardWindowDrops() {
  var depth = 0;
  function hasFiles(e) {
    return !!e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types || [], 'Files') !== -1;
  }
  function inZone(e) { return !!(e.target && e.target.closest && e.target.closest('.drop')); }
  function done() { depth = 0; document.body.classList.remove('dragging'); }

  window.addEventListener('dragenter', function (e) {
    if (!hasFiles(e)) return;
    depth += 1;
    document.body.classList.add('dragging');
  });
  window.addEventListener('dragleave', function (e) {
    if (!hasFiles(e)) return;
    depth = Math.max(0, depth - 1);
    if (!depth) done();
  });
  window.addEventListener('dragover', function (e) {
    if (!hasFiles(e)) return;
    e.preventDefault();
    if (!inZone(e)) e.dataTransfer.dropEffect = 'none';
  });
  window.addEventListener('drop', function (e) {
    var files = hasFiles(e);
    done();
    if (!files) return;
    e.preventDefault();
    if (!inZone(e)) toast('Drop the file on one of the dashed boxes.');
  });
  window.addEventListener('dragend', done);
}
