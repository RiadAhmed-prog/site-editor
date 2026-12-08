// The tabs on the left, in order. To add a part to the editor, write a module that exports
// { id, label, anchor, render } and list it here. `anchor` is the spot the preview scrolls to.
// Sections the person adds in the editor get their own tabs too (tabs/sections.js); they are
// placed after the built-in content tabs, before "Design".
import about from './about.js';
import news from './news.js';
import papers from './papers.js';
import experience from './experience.js';
import education from './education.js';
import files from './files.js';
import settings from './settings.js';
import design from './design.js';
import { sectionTabs } from './sections.js';

export var CONTENT_TABS = [about, news, papers, experience, education];
export var TOOL_TABS = [design, files, settings];

export function allTabs() {
  return CONTENT_TABS.concat(sectionTabs(), TOOL_TABS);
}

export function tabById(id) {
  var tabs = allTabs();
  return tabs.filter(function (t) { return t.id === id; })[0] || tabs[0];
}
