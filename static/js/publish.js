// The Publish dialog (send the changes to GitHub) and "Undo unpublished changes".
import { $, h, fill, toast, confirmBox, forgetUndo } from './dom.js';
import { api, postJSON, signInHint } from './api.js';
import { site, state, replaceSite, hooks } from './store.js';
import { flushSave, renderStatus, setSaveState } from './save.js';
import { field } from './fields.js';
import { refreshPreview } from './preview.js';

export function problems() {
  var out = [];
  var untitled = site.publications.filter(function (p) { return !(p.title || '').trim(); }).length;
  if (untitled) out.push(untitled + ' paper' + (untitled > 1 ? 's have' : ' has') + ' no title and will not appear.');
  var undated = site.news.filter(function (n) { return (n.text || '').trim() && !(n.date || '').trim(); }).length;
  if (undated) out.push(undated + ' news item' + (undated > 1 ? 's have' : ' has') + ' no date.');
  // Bits of the starter site that are easy to forget.
  var left = [];
  if (/placeholder-photo/.test(site.photo || '')) left.push('the grey placeholder photo (Photo & CV tab)');
  if (/^(your name)?$/i.test((site.name || '').trim())) left.push('your name (About me)');
  if (site.links.some(function (l) { return /example\.com|your-username/i.test(l.url || ''); })) left.push('example links (About me → Links)');
  if (/Welcome to my new website/.test((site.bio || []).join(' '))) left.push('the starter introduction (About me)');
  if (site.publications.some(function (p) { return /^An Example Paper/.test(p.title || ''); })) left.push('the example entry (Papers)');
  if (site.experience.some(function (x) { return x.role === 'Your Job Title'; })) left.push('the example job (Experience)');
  if (site.education.some(function (x) { return x.bold === 'Your Degree'; })) left.push('the example degree (Education)');
  if (left.length) out.push('Still from the starter site: ' + left.join(', ') + '. You can publish anyway and change them later.');
  return out;
}

export function openPublish() {
  if (state.uploading) { toast('A file is still uploading. Press Publish again when it is finished.'); return; }
  var d = $('#publish-dialog');
  var body = $('#publish-body');
  var actions = $('#publish-actions');
  fill(body, h('p', {}, h('span', { class: 'spinner' }), ' Saving your latest changes…'));
  fill(actions);
  d.showModal();

  flushSave().then(function () {
    if ($('#save-state').classList.contains('error')) throw new Error($('#error-banner').textContent);
    return api('/api/status');
  }).then(function (s) {
    state.status = s;
    renderStatus();
    if (!s.changes.length) {
      fill(body, h('p', { text: 'Your website is already up to date. There is nothing new to publish.' }));
      fill(actions, h('button', { type: 'button', class: 'btn', text: 'Close', onclick: function () { d.close(); } }));
      return;
    }
    var note = h('textarea', { rows: 2, placeholder: 'For example: updated my contact details' });
    var warn = problems();
    fill(body,
      h('p', { text: 'These changes will go live on ' + (s.site_url || 'your website').replace(/^https?:\/\//, '').replace(/\/$/, '') + ':' }),
      h('ul', {}, s.changes.map(function (c) { return h('li', { text: c }); })),
      warn.length ? h('p', { class: 'warn', text: warn.join(' ') }) : null,
      field('A short note for your records (optional)', note));
    fill(actions,
      h('button', { type: 'button', class: 'btn', text: 'Cancel', onclick: function () { d.close(); } }),
      h('button', { type: 'button', class: 'btn primary', text: 'Publish now', onclick: function () { runPublish(note.value); } }));
  }).catch(function (err) {
    fill(body, h('p', { class: 'result-bad', text: err.message }));
    fill(actions, h('button', { type: 'button', class: 'btn', text: 'Close', onclick: function () { d.close(); } }));
  });
}

export function runPublish(note) {
  var d = $('#publish-dialog');
  var body = $('#publish-body');
  var actions = $('#publish-actions');
  var steps = [
    h('li', {}, h('span', { class: 'mark', text: '✓' }), 'Changes saved on this computer'),
    h('li', {}, h('span', { class: 'mark', text: '•' }), 'Sending them to GitHub'),
    h('li', {}, h('span', { class: 'mark', text: '•' }), 'Waiting for the website to update (usually about a minute)')
  ];
  steps[0].className = 'done';
  function setStep(i, cls, mark) {
    steps[i].className = cls;
    fill(steps[i].firstChild, mark === 'spin' ? h('span', { class: 'spinner' }) : mark);
  }
  setStep(1, 'doing', 'spin');
  fill(body, h('ul', { class: 'steps' }, steps));
  fill(actions);
  d.addEventListener('cancel', blockEsc);

  function blockEsc(e) { e.preventDefault(); }
  function finish(content, buttons) {
    d.removeEventListener('cancel', blockEsc);
    body.append(content);
    fill(actions, buttons);
    api('/api/status').then(function (s) { state.status = s; renderStatus(); }, function () {});
  }
  var closeBtn = h('button', { type: 'button', class: 'btn', text: 'Close', onclick: function () { d.close(); } });

  var stopHint = signInHint(body);
  postJSON('/api/publish', { note: note }).finally(stopHint).then(function (r) {
    setStep(1, 'done', '✓');
    if (!r.published) {
      setStep(2, 'done', '✓');
      finish(h('p', { class: 'result-ok', text: r.message }), [closeBtn]);
      return;
    }
    if (!/^https?:/i.test(state.status.site_url || '')) {
      setStep(2, 'done', '✓');
      finish(h('p', { class: 'result-ok', text: 'Sent to GitHub. Add your website address in the Settings tab and the editor will also check when it is live.' }), [closeBtn]);
      return;
    }
    setStep(2, 'doing', 'spin');
    var started = Date.now();
    (function poll() {
      api('/api/live?build=' + encodeURIComponent(r.build)).then(function (x) {
        if (x.live) {
          setStep(2, 'done', '✓');
          finish(h('p', { class: 'result-ok', text: 'Done! Your website is updated.' }),
            [closeBtn, h('a', { class: 'btn primary', href: state.status.site_url, target: '_blank', rel: 'noopener', text: 'Open my website' })]);
        } else if (Date.now() - started > 5 * 60 * 1000) {
          setStep(2, 'doing', '…');
          finish(h('div', {},
            h('p', { text: 'GitHub received your changes, but the website is taking longer than usual to update. ' +
              'It normally appears within a few minutes; you do not need to publish again.' }),
            state.status.pages_settings ? h('p', { class: 'warn' }, 'If this is a brand-new website and it never appears, open ',
              h('a', { href: state.status.pages_settings, target: '_blank', rel: 'noopener', text: 'the Pages settings of your repository' }),
              ' and under "Build and deployment" choose "Deploy from a branch" with your main branch.') : null), [closeBtn]);
        } else setTimeout(poll, 5000);
      }, function () { setTimeout(poll, 5000); });
    })();
  }, function (err) {
    setStep(1, 'failed', '✕');
    finish(h('div', {},
      h('p', { class: 'result-bad', text: err.message }),
      err.details ? h('details', { class: 'tech' }, h('summary', { text: 'Technical details (for someone helping you)' }), h('pre', { text: err.details })) : null),
      [closeBtn]);
  });
}

export function discardChanges() {
  confirmBox('Undo all unpublished changes?',
    'This puts the editor back to what is on your website now. Changes since your last Publish will be lost.',
    'Undo changes').then(function (yes) {
    if (!yes) return;
    forgetUndo();   // an old "Undo" must not act on the restored version
    clearTimeout(state.timer);
    state.timer = null;
    postJSON('/api/discard').then(function (r) {
      replaceSite(r.site);
      state.status = r.status;
      renderStatus();
      hooks.renderPanel();
      setSaveState('saved');
      refreshPreview();
      toast('Back to the published version.');
    }, function (err) { toast(err.message); });
  });
}
