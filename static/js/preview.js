// The live preview on the right: the real page from the website folder, shown in an iframe.
import { $, h, toast } from './dom.js';
import { state } from './store.js';

var frame = null;
var previewAnchor = null;
var frameSeq = 0, shownSeq = 0;

export function stageSize() {
  var stage = $('#stage');
  return { w: stage.clientWidth, h: stage.clientHeight };
}

export function placeFrame(f) {
  var s = stageSize();
  var stage = $('#stage');
  stage.classList.toggle('phone', state.mode === 'phone');
  if (state.mode === 'phone') {
    var pw = 390, ph = Math.min(844, s.h - 32);
    var scale = Math.min(1, (s.w - 32) / pw);
    f.style.width = pw + 'px';
    f.style.height = (ph / scale) + 'px';
    f.style.transform = 'scale(' + scale + ')';
    f.style.left = Math.max(16, (s.w - pw * scale) / 2) + 'px';
    f.style.top = '16px';
  } else {
    var vw = Math.max(1024, Math.min(1280, s.w));
    var sc = s.w / vw;
    f.style.width = vw + 'px';
    f.style.height = (s.h / sc) + 'px';
    f.style.transform = 'scale(' + sc + ')';
    f.style.left = '0';
    f.style.top = '0';
  }
}

export function previewScroll() {
  try { return frame ? frame.contentWindow.scrollY : 0; } catch (e) { return 0; }
}

export function refreshPreview(anchor) {
  var seq = ++frameSeq;
  var y = previewScroll();
  var f = h('iframe', { title: 'Preview of your website', class: 'loading', src: '/site/?t=' + Date.now() });
  placeFrame(f);
  f.addEventListener('load', function () {
    if (seq < shownSeq) { f.remove(); return; }  // a newer preview is already showing
    shownSeq = seq;
    try {
      var doc = f.contentDocument;
      doc.addEventListener('click', function (e) {
        var a = e.target.closest('a');
        if (a && !a.hasAttribute('data-video') && a.getAttribute('href') && a.getAttribute('href').charAt(0) !== '#') {
          e.preventDefault();
          toast('Links open on the real website. This is only a preview.');
        }
      }, true);
      var target = anchor ? find(doc, anchor) : null;
      if (f.contentWindow.siteShowPart) {
        // "Separate pages" layout: show the part that belongs to the open tab.
        var part = target || find(doc, previewAnchor || '.intro');
        if (part) f.contentWindow.siteShowPart(part);
        if (!target) f.contentWindow.scrollTo(0, y);
      } else if (target) target.scrollIntoView();
      else f.contentWindow.scrollTo(0, y);
    } catch (e) { /* ignore */ }
    f.classList.remove('loading');
    if (frame && frame !== f) frame.remove();
    frame = f;
  });
  $('#stage').appendChild(f);
}

// The spot for a tab. The introduction is inside the sidebar in the "Sidebar" layout.
function find(doc, anchor) {
  return doc.querySelector(anchor) || (anchor === '.intro' ? doc.querySelector('.sidebar') : null);
}

export function scrollPreviewTo(anchor) {
  previewAnchor = anchor;
  try {
    var target = frame && find(frame.contentDocument, anchor);
    if (!target) return;
    if (frame.contentWindow.siteShowPart) frame.contentWindow.siteShowPart(target);
    else target.scrollIntoView({ behavior: 'smooth', block: 'start' });
  } catch (e) { /* ignore */ }
}

export function resizePreview() { if (frame) placeFrame(frame); }

export function currentAnchor() { return previewAnchor; }
