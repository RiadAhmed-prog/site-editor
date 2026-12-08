// Small helpers for building the page without a framework.
export function $(sel, root) { return (root || document).querySelector(sel); }

export function withClass(el, cls) { el.classList.add(cls); return el; }

export function h(tag, props) {
  var el = document.createElement(tag);
  props = props || {};
  Object.keys(props).forEach(function (k) {
    var v = props[k];
    if (v === null || v === undefined || v === false) return;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), v);
    else if (k === 'value' || k === 'checked' || k === 'disabled' || k === 'hidden') el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  });
  for (var i = 2; i < arguments.length; i++) append(el, arguments[i]);
  return el;
}

export function append(el, kid) {
  if (kid === null || kid === undefined || kid === false) return;
  if (Array.isArray(kid)) { kid.forEach(function (k) { append(el, k); }); return; }
  el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
}

// Like el.replaceChildren(), but skips null/false and flattens arrays.
export function fill(el) {
  el.replaceChildren();
  for (var i = 1; i < arguments.length; i++) append(el, arguments[i]);
  return el;
}

var uid = 0;
export function nextId() { uid += 1; return 'f' + uid; }

export function plain(text) {
  return (text || '').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/\*\*/g, '').replace(/\*/g, '').replace(/_\{([^}]*)\}/g, '$1');
}

var toastTimer = null;
var lastUndo = null;   // the most recent "Undo", also reachable with Ctrl+Z
export function toast(text, actionLabel, action) {
  var t = $('#toast');
  function run() { t.hidden = true; if (lastUndo === run) lastUndo = null; action(); }
  if (actionLabel === 'Undo') lastUndo = run;
  fill(t, h('span', { text: text }),
    actionLabel ? h('button', { type: 'button', text: actionLabel + (actionLabel === 'Undo' ? ' (Ctrl+Z)' : ''), onclick: run }) : null);
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () { t.hidden = true; }, actionLabel ? 15000 : 4000);
}

export function undoLast() {
  if (!lastUndo) return false;
  lastUndo();
  return true;
}

export function forgetUndo() {
  lastUndo = null;
  $('#toast').hidden = true;
}

export function confirmBox(title, text, yesLabel) {
  return new Promise(function (resolve) {
    var d = $('#confirm-dialog');
    $('#confirm-title').textContent = title;
    $('#confirm-text').textContent = text;
    $('#confirm-yes').textContent = yesLabel;
    $('#confirm-yes').onclick = function () { d.close(); resolve(true); };
    $('#confirm-no').onclick = function () { d.close(); resolve(false); };
    d.onclose = function () { resolve(false); };
    d.showModal();
  });
}
