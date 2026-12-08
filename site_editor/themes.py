"""The look of the website: layout, colors, fonts, sizes. Everything here is chosen in the editor's
Design tab and stored under "theme" in site.json.

The website's own style.css stays the base and can still be edited by hand. The choices made here
are added on top as a small <style> block (and, for layouts with a menu, a small script) inside
index.html, so they work for every site, including ones made before these options existed.
With every option at its default nothing is added at all.
"""
import re

COLOR_RE = re.compile(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$')

# Every choice, default first.
CHOICES = {
    'layout': ('classic', 'menu', 'pages', 'sidebar'),
    'font': ('classic', 'modern', 'book', 'elegant'),
    'size': ('normal', 'small', 'large'),
    'width': ('normal', 'narrow', 'wide'),
    'mode': ('light', 'dark', 'auto'),
    'photo_shape': ('square', 'rounded', 'circle'),
    'photo_side': ('right', 'left'),
}
FLAGS = ('hide_updated', 'hide_paper_media')
MENU_LAYOUTS = ('menu', 'pages', 'sidebar')

FONTS = {
    'classic': ('https://fonts.googleapis.com/css2?family=Source+Sans+3:ital,wght@0,400;0,600;0,700;1,400'
                '&family=Source+Serif+4:opsz,wght@8..60,600&display=swap', None, None),
    'modern': ('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap',
               "'Inter', -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
               "'Inter', -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"),
    'book': ('https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;'
             '0,8..60,700;1,8..60,400&display=swap',
             "'Source Serif 4', Georgia, 'Times New Roman', serif",
             "'Source Serif 4', Georgia, 'Times New Roman', serif"),
    'elegant': ('https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,400;0,700;1,400'
                '&family=Playfair+Display:wght@600&display=swap',
                "'Lato', -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
                "'Playfair Display', Georgia, 'Times New Roman', serif"),
}

WIDTHS = {'narrow': 760, 'normal': 980, 'wide': 1180}


def theme_of(site):
    """The site's design choices, with defaults filled in. Unknown values fall back to the default."""
    raw = site.get('theme') if isinstance(site.get('theme'), dict) else {}
    t = {key: (raw.get(key) if raw.get(key) in values else values[0]) for key, values in CHOICES.items()}
    for flag in FLAGS:
        t[flag] = raw.get(flag) is True
    accent = (raw.get('accent') or '').strip() if isinstance(raw.get('accent'), str) else ''
    t['accent'] = accent if COLOR_RE.match(accent) else ''
    return t


def clean_theme(raw):
    """What is stored in site.json: only the choices that differ from the default."""
    t = theme_of({'theme': raw})
    out = {key: t[key] for key, values in CHOICES.items() if t[key] != values[0]}
    out.update({flag: True for flag in FLAGS if t[flag]})
    if t['accent']:
        out['accent'] = t['accent']
    return out


def is_default(t):
    return not clean_theme(t)


def fonts_url(t):
    return FONTS[t['font']][0]


# ---------------------------------------------------------------- colors

def _rgb(color):
    c = color.lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def _hex(rgb):
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(v))) for v in rgb)


def mix(color, other, amount):
    """`amount` of the way from color to other (0 = color, 1 = other)."""
    a, b = _rgb(color), _rgb(other)
    return _hex([x + (y - x) * amount for x, y in zip(a, b)])


def luminance(color):
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in _rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable_on(color, background, step):
    """Move a link color toward `step` (white or black) until it reads well on the background."""
    for i in range(11):
        candidate = mix(color, step, i * 0.08)
        if contrast(candidate, background) >= 4.5:
            return candidate
    return mix(color, step, 0.8)


LIGHT = {'--bg': '#ffffff', '--text': '#1d1d1f', '--muted': '#5f6368', '--faint': '#b0b0b0', '--rule': '#e6e6e6',
         '--heading': '#111111', '--media-bg': '#f2f2f2', '--nav-bg': 'rgba(255, 255, 255, 0.92)',
         '--panel': '#ffffff', '--shadow': 'rgba(0, 0, 0, 0.12)'}
DARK = {'--bg': '#131518', '--text': '#e4e6e9', '--muted': '#a5abb2', '--faint': '#61676e', '--rule': '#2b2f34',
        '--heading': '#f5f6f7', '--media-bg': '#1f2226', '--nav-bg': 'rgba(19, 21, 24, 0.92)',
        '--panel': '#1f2226', '--shadow': 'rgba(0, 0, 0, 0.55)'}
DEFAULT_LINK, DEFAULT_HOVER = '#1667c4', '#d9480f'


def palette(t, dark):
    colors = dict(DARK if dark else LIGHT)
    if dark:
        colors['--link'] = readable_on(t['accent'] or DEFAULT_LINK, colors['--bg'], '#ffffff')
        colors['--link-hover'] = '#ff9b5e'
    elif t['accent']:
        colors['--link'] = light_link(t['accent'])
    return colors


def light_link(accent):
    """The link color on a white page: the chosen color exactly as typed, darkened only if it would be hard to read."""
    if contrast(accent, '#ffffff') >= 4.5:
        return accent
    return readable_on(accent, '#ffffff', '#000000')


def _vars(colors):
    return ' '.join('%s: %s;' % kv for kv in colors.items())


# ---------------------------------------------------------------- CSS

BASE_CSS = '''
body { background: var(--bg); color: var(--text); }
h1, h2, .pub h3 { color: var(--heading); }
.pub-media { background: var(--media-bg); }
'''

# The light starter picture would glare on a dark page: show it in dark tones there.
DARK_EXTRA = '.portrait[src$="placeholder-photo.jpg"] { filter: invert(1) hue-rotate(180deg) brightness(0.85); }'

# Printing always gives every part, dark text on white paper, and no menus.
PRINT_CSS = '''
@media print {
  :root { color-scheme: light; --bg: #fff; --text: #1d1d1f; --heading: #111; --muted: #5f6368; --faint: #b0b0b0;
    --rule: #e6e6e6; --media-bg: #f2f2f2; --link: %(link)s; }
  .site-nav, .side-nav, .nav-toggle { display: none !important; }
  .page > .intro[hidden] { display: grid !important; }
  .page > section[hidden] { display: block !important; }
  .sidebar { position: static; max-height: none; overflow: visible; }
  .portrait { filter: none !important; }
}
'''

NAV_CSS = '''
.site-nav { position: sticky; top: 0; z-index: 20; background: var(--nav-bg, rgba(255, 255, 255, 0.92)); border-bottom: 1px solid var(--rule);
  -webkit-backdrop-filter: saturate(1.4) blur(8px); backdrop-filter: saturate(1.4) blur(8px); }
.site-nav-inner { max-width: %(width)dpx; margin: 0 auto; padding: 0 32px; min-height: 58px; position: relative;
  display: flex; align-items: center; justify-content: space-between; gap: 12px 28px; }
.site-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  font-family: var(--serif); font-weight: 600; font-size: 19px; color: var(--heading, #111); }
.site-name:hover { color: var(--link); }
.nav-links { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 2px 24px; }
.nav-links a { display: block; padding: 6px 0 4px; color: var(--muted); font-size: 15px; border-bottom: 2px solid transparent; }
.nav-links a:hover, .nav-links a[aria-current] { color: var(--heading, #111); border-bottom-color: var(--link); }
.nav-toggle { display: none; flex: none; align-items: center; gap: 8px; font: inherit; font-size: 15px; color: var(--heading, #111);
  background: none; border: 1px solid var(--rule); border-radius: 6px; padding: 6px 12px; cursor: pointer; }
.nav-toggle::after { content: ""; width: 7px; height: 7px; border: solid currentColor; border-width: 0 2px 2px 0;
  transform: translateY(-2px) rotate(45deg); transition: transform 0.15s; }
.site-nav.open .nav-toggle::after { transform: translateY(2px) rotate(-135deg); }
html { scroll-padding-top: calc(var(--nav-h, 58px) + 16px); }
.page { padding-top: 44px; }
/* The drop-down: on phones, and whenever the menu would not fit on one line (the script decides). */
.site-nav.compact .nav-toggle { display: inline-flex; }
.site-nav.compact nav { display: none; position: absolute; left: 0; right: 0; top: 100%%;
  max-height: calc(100vh - var(--nav-h, 54px)); max-height: calc(100dvh - var(--nav-h, 54px)); overflow-y: auto; overscroll-behavior: contain;
  background: var(--panel, #fff); border-bottom: 1px solid var(--rule); box-shadow: 0 12px 24px var(--shadow, rgba(0, 0, 0, 0.12)); }
.site-nav.compact.open nav { display: block; }
.site-nav.compact .nav-links { flex-direction: column; flex-wrap: nowrap; gap: 0; padding: 4px 18px 12px;
  max-width: %(width)dpx; margin: 0 auto; }
.site-nav.compact .nav-links a { padding: 12px 0; border-bottom: 1px solid var(--rule); font-size: 16px; }
.site-nav.compact .nav-links li:last-child a { border-bottom: 0; }
.site-nav.compact .nav-links a[aria-current] { color: var(--link); }
@media (max-width: 760px) {
  .site-nav-inner { padding: 0 18px; min-height: 54px; }
  .page { padding-top: 24px; }
  /* Without JavaScript the menu cannot fold up: let it scroll away instead of covering the page. */
  html:not(.js) .site-nav { position: static; }
  html:not(.js) .nav-links { justify-content: flex-start; gap: 2px 16px; }
}
'''

PAGES_CSS = '''
@media screen {
  [hidden] { display: none !important; }
  .js .page > section { margin-top: 0; }
  .js .page > .intro + .footer, .js .page > section + .footer { margin-top: 48px; }
}
'''

SIDEBAR_CSS = '''
.page.with-sidebar { max-width: %(width)dpx; display: grid; grid-template-columns: 250px minmax(0, 1fr); gap: 64px;
  align-items: start; }
.sidebar { position: sticky; top: 40px; }
.sidebar .portrait { display: block; width: 100%%; max-width: 230px; height: auto; margin-bottom: 20px; }
.sidebar h1 { font-size: 30px; margin: 0 0 10px; }
.sidebar .links { display: grid; gap: 3px; margin: 0; }
.sidebar .links span { display: none; }
.side-nav { margin-top: 22px; padding-top: 14px; border-top: 1px solid var(--rule); }
.side-nav a { display: block; padding: 4px 0 4px 12px; margin-left: -12px; color: var(--muted); border-left: 2px solid transparent; }
.side-nav a:hover, .side-nav a[aria-current] { color: var(--heading, #111); border-left-color: var(--link); }
.content > :first-child { margin-top: 0; }
.content > :first-child h2 { margin-top: 0; }
.sidebar h1 { overflow-wrap: anywhere; hyphens: auto; }
/* Papers get less room next to a sidebar: shrink the picture column first, then stack. */
.content { container-type: inline-size; }
@container (max-width: 700px) { .pub { grid-template-columns: 220px minmax(0, 1fr); gap: 20px; } }
@container (max-width: 560px) { .pub, .pub.no-media { grid-template-columns: minmax(0, 1fr); gap: 12px; } }
@media (min-width: 861px) {
  .sidebar { max-height: calc(100vh - 40px); overflow-y: auto; overscroll-behavior: contain; scrollbar-width: thin; }
}
@media (max-width: 860px) {
  .page.with-sidebar { grid-template-columns: minmax(0, 1fr); gap: 28px; }
  .sidebar { position: static; display: grid; grid-template-columns: 130px minmax(0, 1fr); gap: 4px 22px; align-items: start; }
  .sidebar.no-photo { display: block; }
  .sidebar .portrait { grid-row: span 3; margin: 0; }
  .sidebar h1 { font-size: 28px; }
  .side-nav { grid-column: 1 / -1; margin-top: 14px; }
  .side-nav ul { display: flex; flex-wrap: wrap; gap: 4px 18px; }
  .side-nav a { padding: 2px 0; margin: 0; border-left: 0; }
}
@media (max-width: 480px) {
  .sidebar { grid-template-columns: 96px minmax(0, 1fr); }
  .sidebar .portrait { grid-row: span 2; }
  .sidebar .links { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 2px 14px; margin-top: 10px; }
  .sidebar h1 { font-size: 24px; }
}
'''


def css(t):
    """The extra CSS for these choices, or '' when everything is at its default.

    In light mode the site's own style.css keeps its colors; only a chosen link color is added,
    exactly as the editor always did (so older sites look the same after an update).
    """
    if is_default(t):
        return ''
    out = []
    if t['mode'] == 'dark':
        out.append(':root { color-scheme: dark; %s }' % _vars(palette(t, True)))
        out.append(BASE_CSS.strip())
        out.append(DARK_EXTRA)
    elif t['mode'] == 'auto':
        out.append(':root { color-scheme: light dark; %s }\n'
                   '@media (prefers-color-scheme: dark) { :root { %s }\n  %s }'
                   % (_vars(palette(t, False)), _vars(palette(t, True)), DARK_EXTRA))
        out.append(BASE_CSS.strip())
    elif t['accent']:
        out.append(':root { --link: %s; }' % light_link(t['accent']))

    font = FONTS[t['font']]
    if font[1]:
        out.append(':root { --sans: %s; --serif: %s; }' % (font[1], font[2]))
    if t['font'] == 'modern':
        out.append('h1, h2 { font-weight: 700; letter-spacing: -0.02em; }')

    width = WIDTHS[t['width']] + (120 if t['layout'] == 'sidebar' else 0)
    if t['width'] != 'normal' or t['layout'] == 'sidebar':
        out.append('.page { max-width: %dpx; }' % width)

    if t['photo_shape'] == 'rounded':
        out.append('.portrait { border-radius: 18px; }')
    elif t['photo_shape'] == 'circle':
        out.append('.portrait { border-radius: 50%; aspect-ratio: 1 / 1; object-fit: cover; }')
    if t['photo_side'] == 'left' and t['layout'] != 'sidebar':
        out.append('.intro { grid-template-columns: 280px minmax(0, 1fr); }\n.portrait { order: -1; }\n'
                   '@media (max-width: 860px) { .intro { grid-template-columns: 220px minmax(0, 1fr); } }\n'
                   '@media (max-width: 640px) { .portrait { order: 0; } }')

    if t['layout'] in ('menu', 'pages'):
        out.append(NAV_CSS.strip() % {'width': WIDTHS[t['width']]})
    if t['layout'] == 'pages':
        out.append(PAGES_CSS.strip())
    if t['layout'] == 'sidebar':
        out.append(SIDEBAR_CSS.strip() % {'width': width})

    # After the layouts, so it wins over the sidebar's narrower picture columns.
    if t['hide_paper_media']:
        out.append('.pub-media { display: none; }\n.pub, .pub.no-media { grid-template-columns: minmax(0, 1fr); }')

    # Sizes come after the layouts, so they win over the menu's own sizes.
    if t['size'] == 'small':
        out.append('body { font-size: 15px; }\n@media (min-width: 641px) { h1 { font-size: 36px; } h2 { font-size: 22px; } }')
    elif t['size'] == 'large':
        out.append('body { font-size: 18px; }\n.pub h3 { font-size: 18px; }\n'
                   '.news .date, .when, .section-note, .footer, .site-nav .nav-links a, .side-nav a { font-size: 16px; }\n'
                   '@media (min-width: 641px) { h1 { font-size: 46px; } h2 { font-size: 28px; } }')

    if t['mode'] != 'light' or t['layout'] in MENU_LAYOUTS:
        out.append(PRINT_CSS.strip() % {'link': light_link(t['accent'] or DEFAULT_LINK)})
    return '\n'.join(out)


# ---------------------------------------------------------------- script for layouts with a menu

NAV_SCRIPT = '''
(function () {
  var nav = document.querySelector('.site-nav, .sidebar');
  if (!nav) return;
  var links = Array.prototype.slice.call(nav.querySelectorAll('nav a[href^="#"]'));
  var list = nav.querySelector('.nav-links');
  var toggle = nav.querySelector('.nav-toggle');
  var pages = %(pages)s;
  var parts = Array.prototype.slice.call(document.querySelectorAll('.page > .intro, .page > section, .content > section'));
  var home = parts[0];
  var root = document.documentElement;

  // The menu bar: a drop-down on phones and whenever the links do not fit on one line.
  function fit() {
    if (!list) return;
    nav.classList.remove('compact');
    var first = list.querySelector('li');
    var wraps = first && list.offsetHeight > first.offsetHeight * 1.5;
    nav.classList.toggle('compact', window.innerWidth <= 760 || !!wraps);
    if (!nav.classList.contains('compact')) close();
    root.style.setProperty('--nav-h', nav.offsetHeight + 'px');
  }
  function close() {
    nav.classList.remove('open');
    if (toggle) toggle.setAttribute('aria-expanded', 'false');
  }
  if (toggle) {
    toggle.addEventListener('click', function () {
      var open = !nav.classList.contains('open');
      nav.classList.toggle('open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('open')) { close(); toggle.focus(); }
    });
    document.addEventListener('click', function (e) { if (!nav.contains(e.target)) close(); });
    nav.addEventListener('focusout', function (e) { if (e.relatedTarget && !nav.contains(e.relatedTarget)) close(); });
  }
  links.forEach(function (a) { a.addEventListener('click', close); });
  window.addEventListener('scroll', function () { if (nav.classList.contains('open')) close(); }, { passive: true });
  fit();
  window.addEventListener('resize', fit);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);

  var marked = null;
  function mark(part) {
    if (part === marked) return;
    marked = part;
    var id = part.id || 'top';
    links.forEach(function (a) {
      if (a.getAttribute('href') === '#' + id) a.setAttribute('aria-current', pages ? 'page' : 'true');
      else a.removeAttribute('aria-current');
    });
  }
  function partOf(el) {
    while (el && parts.indexOf(el) === -1) el = el.parentElement;
    return el;
  }

  if (pages) {
    // One part at a time: the address (#news, #publications, ...) says which.
    if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
    var show = function (part, target) {
      parts.forEach(function (p) { p.hidden = p !== part; });
      mark(part);
      if (target && target !== part) target.scrollIntoView();
      else window.scrollTo(0, 0);
    };
    var placedAt = -1;   // where route() left the page
    var route = function () {
      var id = '';
      try { id = decodeURIComponent(location.hash.slice(1)); } catch (e) { id = ''; }
      var target = id && id !== 'top' ? document.getElementById(id) : null;
      show(partOf(target) || home, target);
      placedAt = window.scrollY;
    };
    window.addEventListener('hashchange', route);
    // Pictures that load late move things: put the reader back on the part, unless they scrolled meanwhile.
    window.addEventListener('load', function () { if (window.scrollY === placedAt) route(); });
    route();
    window.siteShowPart = function (el) { var p = partOf(el); if (p) show(p, el); };
  } else {
    // Underline the menu item of the part being read (the last one once the page bottom is reached).
    var chosen = null;   // a part picked in the menu stays marked until the visitor scrolls on their own
    var spy = function () {
      if (chosen) return;
      var line = (nav.classList.contains('site-nav') ? nav.offsetHeight : 0) + window.innerHeight * 0.25;
      var current = parts[0];
      var bottom = window.scrollY > 0 && window.innerHeight + window.scrollY >= root.scrollHeight - 2;
      if (bottom) current = parts[parts.length - 1];
      else parts.forEach(function (p) { if (p.getBoundingClientRect().top <= line) current = p; });
      if (current) mark(current);
    };
    links.forEach(function (a) {
      a.addEventListener('click', function () {
        var id = a.getAttribute('href').slice(1);
        var part = id === 'top' ? home : document.getElementById(id);
        if (part) { chosen = part; mark(part); }
      });
    });
    ['wheel', 'touchstart', 'keydown'].forEach(function (type) {
      window.addEventListener(type, function () { chosen = null; }, { passive: true });
    });
    window.addEventListener('scroll', spy, { passive: true });
    window.addEventListener('resize', spy);
    spy();
  }
})();
'''


def script(t):
    if t['layout'] not in MENU_LAYOUTS:
        return ''
    return NAV_SCRIPT.strip() % {'pages': 'true' if t['layout'] == 'pages' else 'false'}
