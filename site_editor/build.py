"""Turn the site content (site.json) into index.html.

Text fields use a tiny formatting syntax so nobody has to write HTML:
    **bold**   *italic*   [link text](https://address)   x_{sub}

The page layout is in build() below; its look is in the website folder's style.css.
"""
import html
import json
import re
from datetime import datetime

LINK_RE = re.compile(r'\[([^\]]+)\]\(([^)\s]+)\)')
BOLD_RE = re.compile(r'\*\*(.+?)\*\*')
ITALIC_RE = re.compile(r'(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])')
SUB_RE = re.compile(r'_\{([^}]*)\}')
COLOR_RE = re.compile(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$')

# Section headings; a site can rename them under "headings" in site.json.
HEADINGS = {
    'news': 'News',
    'publications': 'Selected publications',
    'experience': 'Experience',
    'education': 'Education and honors',
}


def _emphasis(text):
    text = BOLD_RE.sub(r'<strong>\1</strong>', text)
    text = ITALIC_RE.sub(r'<em>\1</em>', text)
    return SUB_RE.sub(r'<sub>\1</sub>', text)


def fmt(text):
    """Escape plain text and apply the bold / italic / link / subscript syntax."""
    text = html.escape((text or '').strip(), quote=False)
    links = []

    def keep(m):
        links.append('<a href="%s">%s</a>' % (attr(html.unescape(m.group(2))), _emphasis(m.group(1))))
        return '\x00%d\x00' % (len(links) - 1)

    text = _emphasis(LINK_RE.sub(keep, text))
    return re.sub('\x00(\\d+)\x00', lambda m: links[int(m.group(1))], text)


def attr(value):
    return html.escape(value or '', quote=True)


def plain(text):
    """Formatting syntax removed, for alt text and titles."""
    text = LINK_RE.sub(r'\1', text or '')
    return SUB_RE.sub(r'\1', text.replace('**', '').replace('*', ''))


def is_video(url):
    return (url or '').lower().split('?')[0].endswith('.mp4')


def video_attrs(url, title, poster):
    return ' data-video="%s" data-title="%s" data-poster="%s"' % (attr(url), attr(title), attr(poster))


def heading(site, key):
    custom = (site.get('headings') or {}).get(key)
    return fmt(custom if isinstance(custom, str) and custom.strip() else HEADINGS[key])


def render_links(links, indent):
    parts = []
    for i, link in enumerate(links):
        if not (link.get('label') and link.get('url')):
            continue
        url = link['url'].strip()
        cls = ''
        if i == 0 and url.startswith('mailto:'):
            cls = ' class="email"'
        parts.append('<a%s href="%s">%s</a>' % (cls, attr(url), fmt(link['label'])))
    out = []
    for i, p in enumerate(parts):
        if i < len(parts) - 1:
            sep = '<span class="after-email">/</span>' if (i == 0 and 'class="email"' in p) else '<span>/</span>'
            out.append('%s %s' % (p, sep))
        else:
            out.append(p)
    return ('\n' + indent).join(out)


def render_pub(pub):
    media = pub.get('media') or {}
    kind = media.get('kind', 'none')
    title_text = plain(pub.get('title', ''))
    full = (media.get('full_video') or '').strip()
    vtitle = media.get('video_title') or title_text
    vposter = media.get('video_poster') or media.get('poster') or ''
    alt = media.get('alt') or title_text
    has_media = kind in ('clip', 'image') and (media.get('clip') or media.get('image'))

    lines = ['    <div class="pub%s" id="p-%s">' % ('' if has_media else ' no-media', attr(pub['id']))]
    if has_media:
        if kind == 'clip':
            inner = ('<video class="teaser" muted loop playsinline preload="none" poster="%s"\n'
                     '               src="%s" aria-label="%s"></video>') % (
                attr(media.get('poster')), attr(media.get('clip')), attr(alt))
        else:
            inner = '<img src="%s" width="640" height="360" loading="lazy"\n             alt="%s">' % (
                attr(media.get('image')), attr(alt))
        if full:
            dur = media.get('duration')
            tip = 'Watch the full video (%s)' % dur if dur else 'Watch the full video'
            lines.append('      <a class="pub-media" href="%s"%s title="%s">' % (
                attr(full), video_attrs(full, vtitle, vposter), attr(tip)))
            lines.append('        ' + inner)
            lines.append('      </a>')
        else:
            lines.append('      <div class="pub-media">')
            lines.append('        ' + inner)
            lines.append('      </div>')

    lines.append('      <div class="pub-text">')
    title = fmt(pub.get('title', ''))
    if pub.get('title_url'):
        title = '<a href="%s">%s</a>' % (attr(pub['title_url'].strip()), title)
    lines.append('        <h3>%s</h3>' % title)
    if (pub.get('authors') or '').strip():
        lines.append('        <p class="authors">%s</p>' % fmt(pub['authors']))
    if (pub.get('venue') or '').strip():
        lines.append('        <p class="venue">%s</p>' % fmt(pub['venue']))
    anchors = []
    for link in pub.get('links') or []:
        url, label = (link.get('url') or '').strip(), link.get('label') or ''
        if not (url and label):
            continue
        extra = video_attrs(url, vtitle, vposter) if is_video(url) else ''
        anchors.append('<a href="%s"%s>%s</a>' % (attr(url), extra, fmt(label)))
    if anchors:
        lines.append('        <p class="pub-links">\n          %s\n        </p>' % ' /\n          '.join(anchors))
    if (pub.get('summary') or '').strip():
        lines.append('        <p class="summary">\n          %s\n        </p>' % fmt(pub['summary']))
    lines.append('      </div>')
    lines.append('    </div>')
    return '\n'.join(lines)


def render_row(bold, rest, when, details=''):
    head = ', '.join(x for x in ['<strong>%s</strong>' % fmt(bold) if (bold or '').strip() else '',
                                  fmt(rest) if (rest or '').strip() else ''] if x)
    out = '      <li>\n        <div class="row-head"><span>%s</span><span class="when">%s</span></div>' % (
        head, fmt(when))
    if (details or '').strip():
        out += '\n        <p>%s</p>' % fmt(details)
    return out + '\n      </li>'


def section_order(site):
    """Ids of the parts of the page, top to bottom: the built-in ones, then the ones the person added.

    "order" in site.json can move any of them; anything it does not mention keeps its usual place.
    """
    ids = list(HEADINGS) + [sec['id'] for sec in site.get('sections') or []
                            if isinstance(sec, dict) and isinstance(sec.get('id'), str) and sec['id']]
    out = []
    for sid in site.get('order') or []:
        if sid in ids and sid not in out:
            out.append(sid)
    return out + [sid for sid in ids if sid not in out]


def render_custom(sec):
    """A part of the page the person added: a list of lines (like Education) or plain paragraphs."""
    title = (sec.get('title') or '').strip()
    if sec.get('layout') == 'text':
        body = '\n'.join('    <p>\n      %s\n    </p>' % fmt(p)
                         for p in sec.get('paragraphs') or [] if isinstance(p, str) and p.strip())
    else:
        rows = '\n'.join(render_row(x.get('bold'), x.get('rest'), x.get('when'), x.get('details'))
                         for x in sec.get('items') or [] if (x.get('bold') or x.get('rest') or '').strip())
        body = '    <ul class="rows">\n%s\n    </ul>' % rows if rows else ''
    if not (title and body):
        return ''
    return '  <section id="s-%s" class="custom">\n    <h2>%s</h2>\n%s\n  </section>' % (attr(sec['id']), fmt(title), body)


def render_sections(site):
    """One block per part of the page, in the chosen order. A part with nothing in it is left out."""
    blocks = {}

    news = '\n'.join('      <li><span class="date">%s</span><span>%s</span></li>' % (fmt(n.get('date')), fmt(n.get('text')))
                     for n in site.get('news', []) if (n.get('text') or '').strip())
    if news:
        blocks['news'] = ('  <section id="news">\n    <h2>%s</h2>\n    <ul class="news">\n%s\n    </ul>\n  </section>'
                          % (heading(site, 'news'), news))

    pubs = '\n\n'.join(render_pub(p) for p in site.get('publications', []) if (p.get('title') or '').strip())
    current = (site.get('current_work') or '').strip()
    current_html = ('\n\n    <p class="current">\n      %s\n    </p>' % fmt(current)) if current else ''
    note = (site.get('publications_note') or '').strip()
    note_html = ('\n    <p class="section-note">%s</p>' % fmt(note)) if note else ''
    if pubs or current:
        blocks['publications'] = ('  <section id="publications">\n    <h2>%s</h2>%s\n\n%s%s\n  </section>'
                                  % (heading(site, 'publications'), note_html, pubs, current_html))

    exp = '\n'.join(render_row(x.get('role'), x.get('place'), x.get('when'), x.get('details'))
                    for x in site.get('experience', []) if (x.get('role') or x.get('place') or '').strip())
    if exp:
        blocks['experience'] = ('  <section id="experience">\n    <h2>%s</h2>\n    <ul class="rows">\n%s\n    </ul>\n  </section>'
                                % (heading(site, 'experience'), exp))

    edu = '\n'.join(render_row(x.get('bold'), x.get('rest'), x.get('when'))
                    for x in site.get('education', []) if (x.get('bold') or x.get('rest') or '').strip())
    if edu:
        blocks['education'] = ('  <section id="education">\n    <h2>%s</h2>\n    <ul class="rows">\n%s\n    </ul>\n  </section>'
                               % (heading(site, 'education'), edu))

    for sec in site.get('sections') or []:
        if isinstance(sec, dict) and sec.get('id'):
            block = render_custom(sec)
            if block:
                blocks[sec['id']] = block

    return ''.join(blocks[sid] + '\n\n' for sid in section_order(site) if sid in blocks)


def build(site, build_id=None):
    build_id = build_id or datetime.now().strftime('%Y%m%dT%H%M%S')
    e = attr
    name = site.get('name', '')
    desc = site.get('description', '')
    url = (site.get('site_url') or '').rstrip('/') + '/'
    photo = (site.get('photo') or '').strip()

    bio = '\n'.join('      <p>\n        %s\n      </p>' % fmt(p) for p in site.get('bio', []) if p.strip())
    looking = (site.get('looking') or '').strip()
    looking_html = ('\n      <p class="looking">\n        %s\n      </p>' % fmt(looking)) if looking else ''

    og_image = '\n  <meta property="og:image" content="%s">' % e(url + photo) if photo else ''
    portrait = ('\n    <img class="portrait" src="%s" width="480" height="480"\n         alt="%s">'
                % (e(photo), e(site.get('photo_alt', name)))) if photo else ''
    accent = ((site.get('theme') or {}).get('accent') or '').strip()
    theme = '\n  <style>:root { --link: %s; }</style>' % accent if COLOR_RE.match(accent) else ''

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(name)}</title>
  <meta name="description" content="{e(desc)}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{e(name)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{e(url)}">{og_image}
  <meta name="twitter:card" content="summary">
  <link rel="icon" href="assets/icon-48.png" type="image/png">
  <link rel="apple-touch-icon" href="assets/icon-180.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:ital,wght@0,400;0,600;0,700;1,400&family=Source+Serif+4:opsz,wght@8..60,600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="style.css">{theme}
  <script src="script.js" defer></script>
</head>
<body>
<main class="page">

  <header class="intro">
    <div class="intro-text">
      <h1>{e(name)}</h1>
{bio}{looking_html}
      <p class="links">
        {render_links(site.get('links', []), '        ')}
      </p>
    </div>{portrait}
  </header>

{render_sections(site)}  <footer class="footer">Last updated {e(site.get('updated', ''))}.</footer>
</main>

<dialog class="player" id="player" aria-labelledby="player-title">
  <div class="player-bar">
    <span id="player-title"></span>
    <button type="button" class="player-close" data-close aria-label="Close video">Close</button>
  </div>
  <video controls playsinline preload="none"></video>
</dialog>

</body>
</html>
<!-- build {build_id} -->
'''


if __name__ == '__main__':
    import sys
    site_json, out = sys.argv[1], sys.argv[2]
    with open(site_json, encoding='utf-8') as f:
        page = build(json.load(f))
    with open(out, 'w', encoding='utf-8') as f:
        f.write(page)
    print('wrote', out)
