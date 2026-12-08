// Talking to the editor program running on this computer.
import { state } from './store.js';
import { h } from './dom.js';

var TOKEN = window.EDITOR_TOKEN;

export function api(path, opts) {
  opts = opts || {};
  var headers = Object.assign({ 'X-Editor-Token': TOKEN }, opts.headers || {});
  return fetch(path, Object.assign({}, opts, { headers: headers })).then(function (r) {
    return r.json().catch(function () { return {}; }).then(function (data) {
      if (!r.ok) {
        var err = new Error(data.error || (r.status === 403 ? 'The editor was restarted. Press F5 to reload this page.'
                                                            : 'The editor did not answer properly.'));
        err.details = data.details || '';
        err.data = data;
        throw err;
      }
      return data;
    });
  }, function () {
    throw new Error('The editor program is not running. Start it again: the "Website Editor" icon, or the start-editor file in the editor folder.');
  });
}

// Shown under a spinner when talking to GitHub takes a while: usually a sign-in window is waiting.
// Returns a function that cancels the hint, or removes it once the work is done.
export function signInHint(el, delay) {
  var note = h('p', { class: 'help', text: 'Still working. If a GitHub sign-in window opened, finish signing in there; ' +
    'it may be hidden behind this browser window (look in the taskbar).' });
  var timer = setTimeout(function () { el.append(note); }, delay || 8000);
  return function () { clearTimeout(timer); note.remove(); };
}

export function postJSON(path, body) {
  return api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
}

export function upload(kind, file, params, onProgress) {
  state.uploading = (state.uploading || 0) + 1;
  return new Promise(function (resolve, reject) {
    var q = new URLSearchParams(Object.assign({ kind: kind, filename: file.name }, params || {}));
    var xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/upload?' + q.toString());
    xhr.setRequestHeader('X-Editor-Token', TOKEN);
    xhr.setRequestHeader('Content-Type', 'application/octet-stream');
    xhr.upload.onprogress = function (e) { if (e.lengthComputable && onProgress) onProgress(e.loaded / e.total); };
    xhr.upload.onload = function () { if (onProgress) onProgress(1); };
    xhr.onload = function () {
      var data = {};
      try { data = JSON.parse(xhr.responseText); } catch (e) { /* not JSON */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data);
      else { var err = new Error(data.error || 'The upload did not work.'); err.details = data.details || ''; reject(err); }
    };
    xhr.onerror = function () { reject(new Error('The editor program is not running. Start it again, then retry.')); };
    xhr.send(file);
  }).finally(function () { state.uploading -= 1; });
}
