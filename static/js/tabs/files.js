// Photo & CV: both are replaced by dragging a file onto their box.
import { h, toast } from '../dom.js';
import { site, state } from '../store.js';
import { api, upload } from '../api.js';
import { changed, renderStatus } from '../save.js';
import { field, textInput } from '../fields.js';
import { dropZone } from '../dropzone.js';

function renderFiles() {
  var photoMsg = h('div', { class: 'progress' });
  var photoZone = dropZone({
    accept: 'image/*',
    preview: site.photo ? h('img', { class: 'photo-thumb', src: '/site/' + site.photo + '?t=' + Date.now(), alt: '' }) : null,
    label: 'Drag a new photo here',
    hint: 'or click here to choose one. It is cropped to a square around the middle, a little above center. ' +
          'The small icon in the browser tab is made from it too.',
    wrong: 'That is not a picture. Use a JPG or PNG photo.',
    onFile: function (file) {
      photoMsg.className = 'progress';
      photoMsg.textContent = 'Uploading the photo…';
      upload('photo', file).then(function (r) {
        site.photo = r.path;
        changed(true);
        toast('New photo added. The browser-tab icon was updated too.');
      }, function (err) { photoMsg.className = 'progress bad'; photoMsg.textContent = err.message; });
    }
  });

  var cvInfo = h('div', { class: 'help', text: 'Checking…' });
  var cvMsg = h('div', { class: 'progress' });
  var cvOpen = h('a', { class: 'btn quiet', href: '#', target: '_blank', rel: 'noopener', text: 'Open the current CV', hidden: true });
  function loadCv() {
    api('/api/cv').then(function (c) {
      cvInfo.textContent = c.exists ? 'Current CV: ' + c.size_kb + ' KB, last changed ' + c.modified + '.' : 'No CV uploaded yet.';
      cvOpen.href = '/site/' + c.path;
      cvOpen.hidden = !c.exists;
    }, function () { cvInfo.textContent = ''; });
  }
  loadCv();
  var cvZone = dropZone({
    accept: 'application/pdf,.pdf',
    label: 'Drag your CV here (PDF)',
    hint: 'or click here to choose the file',
    wrong: 'That file is not a PDF. Export your CV as a PDF and use that.',
    onFile: function (file) {
      cvMsg.className = 'progress';
      cvMsg.textContent = 'Uploading the CV…';
      upload('cv', file).then(function (r) {
        cvMsg.className = 'progress ok';
        cvMsg.textContent = 'CV saved. Press Publish to put it online.';
        loadCv();
        // A site that never had a CV gets a "CV" link next to the email address.
        if (!site.links.some(function (l) { return l.url === r.path; })) {
          var at = site.links.length && /^mailto:/.test(site.links[0].url || '') ? 1 : site.links.length;
          site.links.splice(at, 0, { label: 'CV', url: r.path });
          site.cv_file = r.path;
          cvMsg.textContent = 'CV saved, and a "CV" link was added under your introduction. Press Publish to put it online.';
          changed();
        } else {
          api('/api/status').then(function (s) { state.status = s; renderStatus(); }, function () {});
        }
      }, function (err) { cvMsg.className = 'progress bad'; cvMsg.textContent = err.message; });
    }
  });

  return h('div', {},
    h('h2', { text: 'Photo and CV' }),
    h('p', { class: 'intro-note', text: 'Drag a file from a folder on your computer onto a dashed box. Nothing goes online until you press Publish.' }),
    h('h3', { text: 'Your photo' }),
    photoZone,
    photoMsg,
    field('What the photo shows', textInput(site, 'photo_alt'), 'Read aloud to blind visitors.'),
    h('h3', { text: 'Your CV' }),
    cvZone,
    h('div', { class: 'media-actions' }, h('div', { class: 'inline' }, cvInfo, cvOpen), cvMsg));
}

export default { id: 'files', label: 'Photo & CV', anchor: '.intro', render: renderFiles };
