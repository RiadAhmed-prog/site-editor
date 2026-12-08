// Settings: the GitHub connection, and the few choices that apply to the whole website.
import { h } from '../dom.js';
import { site, state, hooks } from '../store.js';
import { postJSON, signInHint } from '../api.js';
import { changed } from '../save.js';
import { field, textInput } from '../fields.js';
import { showSetup } from '../setup.js';
import { orderEditor } from './sections.js';

var HEADINGS = [
  ['news', 'News'],
  ['publications', 'Selected publications'],
  ['experience', 'Experience'],
  ['education', 'Education and honors']
];
var DEFAULT_ACCENT = '#1667c4';

function fact(label, value) {
  return h('div', { class: 'fact' }, h('span', { class: 'fact-label', text: label }), value);
}

function connectionBox() {
  var info = state.setup || {};
  var result = h('div', { class: 'progress' });
  function say(text, cls) { result.textContent = text; result.className = 'progress ' + (cls || ''); }

  var check = h('button', { type: 'button', class: 'btn', text: 'Check the connection', onclick: function () {
    check.disabled = true;
    say('Asking GitHub…');
    postJSON('/api/check-connection').finally(signInHint(result)).then(function (r) { say(r.message, 'ok'); }, function (err) { say(err.message, 'bad'); })
      .then(function () { check.disabled = false; });
  } });

  var token = h('input', { type: 'password', autocomplete: 'off', spellcheck: 'false',
    placeholder: info.has_token ? 'A token is saved. Paste a new one to replace it.' : 'ghp_…  or  github_pat_…' });
  function saveToken(value) {
    postJSON('/api/github-token', { token: value }).then(function (next) {
      state.setup = next;
      hooks.renderPanel();
    }, function (err) { say(err.message, 'bad'); });
  }

  return h('div', {},
    h('div', { class: 'facts' },
      fact('Repository', info.repo_web ? h('a', { href: info.repo_web, target: '_blank', rel: 'noopener', text: info.repo })
                                       : h('span', { text: info.repo || 'not connected' })),
      fact('Folder on this computer', h('code', { text: info.folder || '' })),
      fact('Published from', h('span', { text: 'the "' + (info.branch || 'main') + '" branch' }))),
    h('div', { class: 'inline' },
      check,
      h('button', { type: 'button', class: 'btn quiet', text: 'Connect a different repository…', onclick: function () {
        showSetup(state.setup, { cancel: true, onDone: hooks.boot });
      } })),
    result,
    h('h3', { text: 'GitHub sign-in' }),
    h('p', { class: 'help muted' },
      'Publishing uses the GitHub sign-in that is already on this computer. If Publish says GitHub did not accept the sign-in, ',
      h('a', { href: info.new_token_url || 'https://github.com/settings/tokens', target: '_blank', rel: 'noopener', text: 'create an access token on GitHub' }),
      ' and paste it here. It is kept in a private file on this computer and never put on your website.'),
    h('div', { class: 'mini-row token-row' },
      token,
      h('button', { type: 'button', class: 'btn', text: 'Save token', onclick: function () {
        if (token.value.trim()) saveToken(token.value.trim()); else token.focus();
      } }),
      info.has_token ? h('button', { type: 'button', class: 'btn quiet', text: 'Forget it', onclick: function () { saveToken(''); } }) : null));
}

function renderSettings() {
  site.headings = site.headings || {};
  var accent = (site.theme && site.theme.accent) || DEFAULT_ACCENT;
  var color = h('input', { type: 'color', value: accent, 'aria-label': 'Link color', oninput: function () {
    site.theme = { accent: color.value };
    changed();
  } });
  var phones = h('input', { type: 'checkbox', checked: !!(site.settings && site.settings.allow_phone_numbers), onchange: function () {
    if (phones.checked) site.settings = { allow_phone_numbers: true }; else delete site.settings;
    changed();
  } });

  return h('div', {},
    h('h2', { text: 'Settings' }),
    h('p', { class: 'intro-note', text: 'Where your website is published, and choices that apply to the whole site.' }),
    h('h3', { text: 'GitHub connection' }),
    connectionBox(),
    h('h3', { text: 'Website address' }),
    field(null, textInput(site, 'site_url', { placeholder: 'https://your-username.github.io/' }),
      'Where your site is online. "Open my website" goes here, and Publish checks this address to see when the new version is live.'),
    h('h3', { text: 'Section headings' }),
    h('p', { class: 'help muted', text: 'Rename a part of the page, for example "Selected publications" to "Projects". A part with nothing in it is left off the page.' }),
    h('div', { class: 'grid-half' }, HEADINGS.map(function (row) {
      return field(row[1], textInput(site.headings, row[0], { placeholder: row[1] }));
    })),
    h('h3', { text: 'Order of the parts on the page' }),
    h('p', { class: 'help muted', text: 'Your introduction always comes first. To add a new part, like Awards or Teaching, press "+ New section" in the row of tabs.' }),
    orderEditor(),
    h('h3', { text: 'Link color' }),
    h('div', { class: 'inline' },
      color,
      h('button', { type: 'button', class: 'btn small', text: 'Back to the standard blue', onclick: function () {
        delete site.theme;
        changed(true);
      } })),
    h('h3', { text: 'Privacy' }),
    h('label', { class: 'check' }, phones, 'Allow phone numbers on the website'),
    h('p', { class: 'help muted', text: 'While this is off, the editor refuses to save anything that looks like a phone number. Public pages get scanned for them.' }));
}

export default { id: 'settings', label: 'Settings', anchor: '.intro', render: renderSettings };
