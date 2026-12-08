// The guide to the editor: opens by itself the first time, and from the "Help" button after that.
import { $, h, fill } from './dom.js';

var SEEN = 'site-editor-help-seen';

function step(n, title, text) {
  return h('li', { class: 'help-step' }, h('span', { class: 'help-num', text: String(n) }),
    h('div', {}, h('strong', { text: title }), h('p', { text: text })));
}

function topic(title, items) {
  return h('details', { class: 'help-topic' }, h('summary', { text: title }),
    h('ul', {}, items.map(function (t) { return h('li', {}, t); })));
}

function guide() {
  return [
    h('p', { class: 'help-lead', text: 'Edit on the left, watch the preview on the right, then press Publish to put it online.' }),
    h('ol', { class: 'help-steps' },
      step(1, 'Fill in your page', 'Go through the tabs: About me, News, Papers, Experience, Education. Type into the boxes; everything is saved on this computer as you type.'),
      step(2, 'Make it look the way you like', 'The Design tab has ready-made looks, layouts with a menu, colors, fonts, sizes and the order of the parts.'),
      step(3, 'Publish', 'Press the blue Publish button. About a minute later your changes are on your website. Nothing goes online before you press it.')),

    h('h3', { text: 'More help' }),
    topic('What each tab is for', [
      [h('b', { text: 'About me' }), ': your name, the introduction, your links (e-mail, CV, GitHub…) and the text search engines show.'],
      [h('b', { text: 'News, Papers, Experience, Education' }), ': lists. "+ Add" puts a new entry on top; ↑ ↓ move it; Remove deletes it (with Undo). Papers works for projects or any work you want to show; rename it with "Heading on your page" at the top of the tab.'],
      [h('b', { text: '+ New section' }), ': adds your own part, like Awards, Teaching or Talks, with its own tab. It can be a list of lines or paragraphs of text.'],
      [h('b', { text: 'Design' }), ': layout, menu, colors, dark mode, fonts, text size, page width, photo shape, which parts show, their order and the footer.'],
      [h('b', { text: 'Photo & CV' }), ': your picture and your CV (a PDF).'],
      [h('b', { text: 'Settings' }), ': your GitHub connection, your website address and privacy.']
    ]),
    topic('Pictures, videos and your CV', [
      'Drag a file from your folder and drop it on a dashed box, or click the box to choose a file.',
      'Pictures are resized for the web automatically. Pictures next to entries in Papers look best wide (16:9).',
      'A video next to an entry becomes a short silent clip that plays by itself; the full video opens when clicked.',
      'Your CV must be a PDF. Dropping a new one replaces the old one.'
    ]),
    topic('Bold, italic and links', [
      'Select words and press Bold, Italic or Link above the box.',
      'In the introduction and in text sections, Enter starts a new paragraph. Pasting several paragraphs keeps them apart.',
      'To change or remove a link, click on it and press Link.',
      'You can also type **bold**, *italic* or [the words](https://example.com).'
    ]),
    topic('Choosing a layout with a menu', [
      'Design → Layout. "One page with a menu" adds a menu bar that jumps to each part.',
      '"Separate pages" shows one part at a time, chosen from the menu.',
      '"Sidebar" keeps your photo, name and menu in a column on the left.',
      'On phones, the menu folds into a "Menu" button that opens a drop-down list. Press "Phone" above the preview to see it.',
      'Menu names can be shorter than the headings: Design → Parts of the page.'
    ]),
    topic('Undo and getting back', [
      'After removing something or changing the design, press Undo in the message at the bottom of the screen, or Ctrl+Z (⌘Z on a Mac).',
      '"Undo unpublished changes" in the top bar returns everything to what is on your website now.',
      'To leave a part off your website without deleting it, press "Hide this part" at the top of its tab.'
    ]),
    topic('Publishing and your website', [
      'Publish sends your changes to GitHub, and GitHub Pages updates your website in about a minute.',
      '"Open my website" opens the real site. If it still shows the old page, wait a minute and reload.',
      'The first time, GitHub may ask you to sign in. On Windows the sign-in window can open behind your browser: look in the taskbar.',
      'If sign-in keeps failing, make an access token on GitHub and paste it in Settings → GitHub sign-in.'
    ]),
    topic('Keyboard and tips', [
      'Ctrl+S (⌘S on a Mac) saves immediately. You never have to: saving is automatic.',
      'The preview shows the part of the page that belongs to the tab you are on.',
      'For privacy the editor refuses phone numbers unless you allow them in Settings.'
    ]),
    topic('Starting and stopping the editor', [
      'Windows: double-click start-editor.bat (or the "Website Editor" shortcut). macOS: start-editor.command. Linux: the Website Editor icon or ./start-editor.sh.',
      'Keep the small window it opens running while you edit. To stop, close this browser tab and that window.',
      'If the page says the editor is not running, start it again the same way; nothing you saved is lost.'
    ])
  ];
}

export function openHelp() {
  var d = $('#help-dialog');
  fill($('#help-body'), guide());
  if (!d.open) d.showModal();
  $('#help-body').scrollTop = 0;
  try { localStorage.setItem(SEEN, '1'); } catch (e) { /* the browser keeps no site data: fine */ }
}

// The first time someone opens the editor (on this computer and browser), show the guide.
export function helpOnFirstVisit() {
  try { if (!localStorage.getItem(SEEN)) openHelp(); } catch (e) { /* private mode: skip */ }
}

export function wireHelp() {
  $('#help-btn').addEventListener('click', openHelp);
  $('#help-close').addEventListener('click', function () { $('#help-dialog').close(); });
}
