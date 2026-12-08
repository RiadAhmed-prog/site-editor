// The one copy of what is being edited, shared by every module.
//
// `site` is always the same object (it is emptied and refilled when new content arrives), so any
// module can simply `import { site }` and keep using it.

export var site = {};

export var state = {
  tab: 'about',       // which tab is open on the left
  mode: 'desktop',    // preview size: 'desktop' or 'phone'
  saving: false,
  again: false,
  timer: null,
  status: null,       // what git says is not published yet
  uploading: 0,
  newItem: null,      // item to highlight and focus after the next render
  setup: null,        // the connection: repository, folder, what this computer can do
  caps: { pictures: true, video: true }
};

export var openPapers = new WeakSet();
export var uploads = new WeakMap();   // pub.media -> {text, cls}: the upload message for that paper

// Late-bound calls, so low-level modules can ask for a re-render without importing the screens.
export var hooks = {
  renderPanel: function () {},
  buildTabs: function () {},
  boot: function () {}
};

var LISTS = ['bio', 'links', 'news', 'publications', 'experience', 'education', 'sections'];

function text(v) { return typeof v === 'string' ? v : (v === null || v === undefined || typeof v === 'object') ? '' : String(v); }

export function replaceSite(next) {
  Object.keys(site).forEach(function (k) { delete site[k]; });
  Object.assign(site, next || {});
  LISTS.forEach(function (k) { if (!Array.isArray(site[k])) site[k] = []; });
  site.sections = site.sections.filter(function (sec) { return sec && typeof sec === 'object' && !Array.isArray(sec); });
  site.sections.forEach(function (sec) {
    if (!Array.isArray(sec.items)) sec.items = [];
    if (!Array.isArray(sec.paragraphs)) sec.paragraphs = [];
    sec.id = text(sec.id);
    sec.title = text(sec.title);
  });
  ['name', 'footer', 'page_title', 'looking', 'description', 'publications_note', 'current_work'].forEach(function (k) {
    if (k in site && typeof site[k] !== 'string') site[k] = text(site[k]);
  });
  ['headings', 'menu_labels'].forEach(function (k) {
    if (site[k] && (typeof site[k] !== 'object' || Array.isArray(site[k]))) { delete site[k]; return; }
    if (site[k]) Object.keys(site[k]).forEach(function (key) { site[k][key] = text(site[k][key]); });
  });
  if (site.order && !Array.isArray(site.order)) delete site.order;
  if (site.hidden && !Array.isArray(site.hidden)) delete site.hidden;
  if (site.menu_labels && (typeof site.menu_labels !== 'object' || Array.isArray(site.menu_labels))) delete site.menu_labels;
}
