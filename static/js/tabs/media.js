// The picture or video next to a paper: drag a file onto the box, or click it to choose one.
import { h, plain } from '../dom.js';
import { state, uploads } from '../store.js';
import { upload, postJSON } from '../api.js';
import { changed } from '../save.js';
import { field, textInput } from '../fields.js';
import { dropZone, isVideoFile } from '../dropzone.js';

// The form is rebuilt while an upload is running, so messages go to whichever line is on screen now.
var liveProgress = new WeakMap();   // pub.media -> the message line currently on screen

function setProgress(m, text, cls) {
  uploads.set(m, { text: text, cls: cls || '' });
  var el = liveProgress.get(m);
  if (el) { el.textContent = text; el.className = 'progress ' + (cls || ''); }
}

function addImage(pub, file) {
  var m = pub.media;
  setProgress(m, 'Uploading the picture…');
  upload('paper-image', file, { pub: pub.id || 'paper' }).then(function (r) {
    m.image = r.path;
    setProgress(m, 'Picture added. It was cropped to a wide shape.', 'ok');
    changed(true);
  }, function (err) { setProgress(m, err.message, 'bad'); });
}

function addVideo(pub, file, start) {
  var m = pub.media;
  setProgress(m, 'Uploading the video… 0%');
  upload('paper-video', file, { pub: pub.id || 'paper', start: start == null ? '' : start }, function (p) {
    if (p < 1) setProgress(m, 'Uploading the video… ' + Math.round(p * 100) + '%');
    else setProgress(m, 'Preparing the video and its short loop. Large videos can take a few minutes; you can keep editing other things.');
  }).then(function (r) {
    m.full_video = r.full_video;
    m.clip = r.clip;
    m.poster = r.poster;
    m.video_poster = r.poster;
    m.duration = r.duration;
    pub.links = pub.links || [];
    if (!pub.links.some(function (l) { return /\.mp4$/i.test(l.url || ''); })) pub.links.push({ label: 'video', url: r.full_video });
    setProgress(m, 'Video added (' + r.duration + ').' + (r.converted ? ' It was converted so it plays in every browser and fits on GitHub.' : ''), 'ok');
    changed(true);
  }, function (err) { setProgress(m, err.message, 'bad'); });
}

export function mediaEditor(pub) {
  var m = pub.media = pub.media || { kind: 'none' };
  var wrap = h('div', { class: 'field' }, h('div', { class: 'label', text: 'Picture or video next to the paper' }));
  var choices = h('div', { class: 'choices' });
  [['none', 'Nothing'], ['image', 'A picture'], ['clip', 'A video (shown as a short silent loop)']].forEach(function (c) {
    var r = h('input', { type: 'radio', name: 'kind-' + (pub.id || 'new'), value: c[0], checked: m.kind === c[0],
      onchange: function () { m.kind = c[0]; changed(true); } });
    choices.append(h('label', {}, r, c[1]));
  });
  wrap.append(choices);

  var prog = uploads.get(m);
  var progress = h('div', { class: 'progress' + (prog ? ' ' + (prog.cls || '') : ''), text: prog ? prog.text : '' });
  liveProgress.set(m, progress);

  if (m.kind === 'none') {
    // One box for either: the kind of file decides what is shown.
    wrap.append(dropZone({
      accept: 'image/*,video/*',
      label: 'Drag a picture or a video here',
      hint: 'or click here to choose one',
      wrong: 'Use a picture (JPG, PNG) or a video (MP4, MOV).',
      onFile: function (file) {
        var video = isVideoFile(file);
        m.kind = video ? 'clip' : 'image';
        changed(true);
        if (video) addVideo(pub, file, ''); else addImage(pub, file);
      }
    }), progress);
  } else if (m.kind === 'image') {
    wrap.append(dropZone({
      accept: 'image/*',
      preview: h('div', { class: 'thumb' }, m.image ? h('img', { src: '/site/' + m.image + '?t=' + Date.now(), alt: '' }) : 'No picture yet'),
      label: m.image ? 'Drag a different picture here' : 'Drag a picture here',
      hint: 'or click here to choose one. It is cropped to a wide 16:9 shape around the middle.',
      wrong: 'That is not a picture. Use a JPG or PNG file.',
      onFile: function (file) { addImage(pub, file); }
    }), progress);
  } else if (m.kind === 'clip') {
    var preview = m.clip ? h('video', { src: '/site/' + m.clip, muted: true, autoplay: true, loop: true, playsinline: true })
                         : 'No video yet';
    if (preview.nodeType) preview.muted = true;
    var start = h('input', { type: 'number', min: '0', step: '1', value: m.clip_start != null ? m.clip_start : '', placeholder: 'auto' });
    start.addEventListener('input', function () { m.clip_start = start.value === '' ? null : Number(start.value); changed(); });
    if (!state.caps.video) {
      wrap.append(h('p', { class: 'warn', text: 'Video tools (ffmpeg) are not installed on this computer, so videos cannot be added yet. Pictures work.' }));
    }
    wrap.append(
      dropZone({
        accept: 'video/*',
        preview: h('div', { class: 'thumb' }, preview),
        label: m.full_video ? 'Drag a different video here' : 'Drag a video here',
        hint: 'or click here to choose one. The page shows 4 silent seconds on repeat; clicking it plays the whole video with sound.',
        wrong: 'That is not a video. MP4 or MOV files work best.',
        onFile: function (file) { addVideo(pub, file, start.value); }
      }),
      h('div', { class: 'media-actions' },
        h('div', { class: 'inline' }, h('span', { class: 'nowrap', text: 'Loop starts at second' }), start,
          m.full_video ? h('button', { type: 'button', class: 'btn small', text: 'Make the loop again', onclick: function () {
            setProgress(m, 'Making the loop…');
            postJSON('/api/make-clip', { video: m.full_video, pub: pub.id || 'paper', start: start.value || 0 }).then(function (r) {
              m.clip = r.clip; m.poster = r.poster; m.video_poster = r.poster;
              setProgress(m, 'New loop made.', 'ok');
              changed(true);
            }, function (err) { setProgress(m, err.message, 'bad'); });
          } }) : null),
        m.full_video ? field('Title shown above the full video (optional)', textInput(m, 'video_title', { placeholder: plain(pub.title).split(':')[0] })) : null,
        progress));
  }
  if (m.kind !== 'none') {
    wrap.append(field('What the picture shows', textInput(m, 'alt', { placeholder: 'e.g. Robot arm stacking cups' }),
      'A few words read aloud to blind visitors and shown if the picture cannot load.'));
  }
  return wrap;
}
