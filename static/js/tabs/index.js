// The tabs on the left, in order. To add a part to the editor, write a module that exports
// { id, label, anchor, render } and list it here. `anchor` is the spot the preview scrolls to.
import about from './about.js';
import news from './news.js';
import papers from './papers.js';
import experience from './experience.js';
import education from './education.js';
import files from './files.js';
import settings from './settings.js';

export var TABS = [about, news, papers, experience, education, files, settings];

export function tabById(id) {
  return TABS.filter(function (t) { return t.id === id; })[0] || TABS[0];
}
