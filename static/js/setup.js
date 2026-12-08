// First run: connect the editor to your GitHub Pages repository.
import { $, h, fill, confirmBox } from './dom.js';
import { postJSON, signInHint } from './api.js';

// What the server will make of the typed text; only used for the hint under the box.
function guess(text) {
  var t = text.trim().replace(/\/+$/, '');
  var m;
  if (!t) return null;
  if ((m = /^(?:https?:\/\/)?([\w-]+)\.github\.io(?:\/([\w.-]+))?$/i.exec(t))) return { owner: m[1], name: m[2] || m[1] + '.github.io' };
  if ((m = /github\.com[:/]([\w.-]+)\/([\w.-]+?)(?:\.git)?$/i.exec(t))) return { owner: m[1], name: m[2] };
  if ((m = /^([\w-]+)\/([\w.-]+)$/.exec(t))) return { owner: m[1], name: m[2] };
  if ((m = /^@?([\w-]+)$/.exec(t))) return { owner: m[1], name: m[1] + '.github.io' };
  return null;
}

function address(g) {
  var root = g.name.toLowerCase() === g.owner.toLowerCase() + '.github.io';
  return 'https://' + g.owner.toLowerCase() + '.github.io/' + (root ? '' : g.name + '/');
}

export function hideSetup() {
  $('#setup').hidden = true;
  document.body.classList.remove('needs-setup');
}

// info: what /api/setup returned.  opts: { cancel: show a Cancel button, onDone: called once connected }
export function showSetup(info, opts) {
  info = info || {};
  opts = opts || {};
  var box = $('#setup');

  var repo = h('input', { type: 'text', id: 'setup-repo', placeholder: 'your-username', autocomplete: 'off', spellcheck: 'false', autocapitalize: 'off' });
  var author = h('input', { type: 'text', id: 'setup-author', placeholder: 'Jane Doe', value: info.linked ? '' : (info.git_name || '') });
  var folder = h('input', { type: 'text', id: 'setup-folder', placeholder: (info.default_folder || '~/Websites') + '/…', spellcheck: 'false' });
  var email = h('input', { type: 'text', id: 'setup-email', placeholder: 'a private GitHub address is used when this is empty', spellcheck: 'false' });
  var token = h('input', { type: 'password', id: 'setup-token', autocomplete: 'off', placeholder: 'only needed if GitHub refuses the sign-in' });
  var hint = h('div', { class: 'help' });
  var message = h('div', { class: 'setup-message', role: 'alert', hidden: true });
  var go = h('button', { type: 'submit', class: 'btn primary', text: 'Connect' });
  var createLink = h('a', { target: '_blank', rel: 'noopener', href: 'https://github.com/new', text: 'Create it on GitHub' });

  function update() {
    var g = guess(repo.value);
    if (!g) {
      hint.textContent = repo.value.trim() ? 'This will be used as a git address.' : 'Type your GitHub username. A full repository address works too.';
      createLink.href = 'https://github.com/new';
      return;
    }
    fill(hint, 'Repository ', h('b', { text: g.owner + '/' + g.name }), ' · your website will be at ', h('b', { text: address(g) }));
    createLink.href = 'https://github.com/new?name=' + encodeURIComponent(g.name) + '&visibility=public';
    if (!folder.value.trim()) folder.placeholder = (info.default_folder || '~/Websites') + '/' + g.name;
  }
  repo.addEventListener('input', update);

  function say(node) { fill(message, node); message.hidden = false; }

  function send(replace) {
    go.disabled = true;
    fill(message, h('span', { class: 'spinner' }), ' Connecting and downloading your repository…');
    message.className = 'setup-message';
    message.hidden = false;
    var stopHint = signInHint(message);
    postJSON('/api/link', {
      repo: repo.value, author: author.value, folder: folder.value, email: email.value, token: token.value, replace: !!replace
    }).finally(stopHint).then(function (r) {
      go.disabled = false;
      if (r.needs_confirm) {
        message.hidden = true;
        return confirmBox('Replace the website in this repository?', r.message, 'Replace it').then(function (yes) { if (yes) send(true); });
      }
      hideSetup();
      if (opts.onDone) opts.onDone();
    }, function (err) {
      go.disabled = false;
      message.className = 'setup-message bad';
      var data = err.data || {};
      say([h('p', { text: err.message }),
        data.create_url ? h('p', {}, 'If you have not made the repository yet: ',
          h('a', { href: data.create_url, target: '_blank', rel: 'noopener', text: 'create "' + data.repo_name + '" on GitHub' }),
          ' (keep it Public, leave everything else as it is), then press Connect again.') : null,
        err.details ? h('details', { class: 'tech' }, h('summary', { text: 'Technical details (for someone helping you)' }), h('pre', { text: err.details })) : null]);
    });
  }

  var form = h('form', { class: 'setup-card', onsubmit: function (e) {
    e.preventDefault();
    if (!repo.value.trim()) { repo.focus(); return; }
    send(false);
  } },
    h('h1', { text: info.linked ? 'Connect a different repository' : 'Connect your website' }),
    h('p', { class: 'intro-note', text: 'This editor keeps your website in a GitHub repository and publishes it with GitHub Pages, which is free. You connect it once.' }),
    info.missing_folder ? h('p', { class: 'warn', text: 'The website folder used last time (' + info.missing_folder + ') was not found, so it needs connecting again.' }) : null,
    !info.has_git ? h('p', { class: 'setup-message bad', text: 'Git is not installed on this computer. Install it from https://git-scm.com, then start the editor again.' }) : null,
    h('ol', { class: 'setup-steps' },
      h('li', {}, 'On GitHub, make an empty ', h('b', { text: 'public' }), ' repository named ', h('code', { text: 'your-username.github.io' }), '. ', createLink, '.'),
      h('li', {}, 'Type your GitHub username below and press Connect.'),
      h('li', {}, 'Fill in your pages, drag in your photo, and press Publish.')),
    h('div', { class: 'field' }, h('label', { for: 'setup-repo', text: 'Your GitHub username, or the address of your repository' }), repo, hint),
    h('div', { class: 'field' }, h('label', { for: 'setup-author', text: 'Your name' }), author,
      h('div', { class: 'help', text: 'Shown at the top of a new website. You can change it later.' })),
    h('details', { class: 'setup-more' },
      h('summary', { text: 'More options' }),
      h('div', { class: 'field' }, h('label', { for: 'setup-folder', text: 'Folder for the website on this computer' }), folder,
        h('div', { class: 'help', text: 'Leave it empty for the standard place. If you already downloaded the repository, type that folder here and it is used as it is.' })),
      h('div', { class: 'field' }, h('label', { for: 'setup-email', text: 'E-mail address recorded with each update' }), email,
        h('div', { class: 'help', text: 'Updates on GitHub are public and carry an e-mail address.' })),
      h('div', { class: 'field' }, h('label', { for: 'setup-token', text: 'GitHub access token' }), token,
        h('div', { class: 'help' }, 'Most computers that already use GitHub do not need one. ',
          h('a', { href: info.new_token_url || 'https://github.com/settings/tokens', target: '_blank', rel: 'noopener', text: 'Create a token on GitHub' }),
          '. It stays in a private file on this computer.'))),
    message,
    h('div', { class: 'modal-actions' },
      opts.cancel ? h('button', { type: 'button', class: 'btn', text: 'Cancel', onclick: hideSetup }) : null,
      go));

  fill(box, form);
  go.disabled = !info.has_git;
  update();
  box.hidden = false;
  if (!opts.cancel) document.body.classList.add('needs-setup');
  repo.focus();
}
