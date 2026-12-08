"""Loading, checking and saving the page text (site.json), and rebuilding index.html from it."""
import hashlib
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from . import build, config, themes
from .config import UserError

PHONE_RE = re.compile(r'\+?\(?\d[\d\s().\-]{7,}\d')
CV_NAME_RE = re.compile(r'[\w][\w.\- ]*\.pdf$', re.I)
DEFAULT_CV = 'cv.pdf'
LISTS = ('bio', 'links', 'news', 'publications', 'experience', 'education')


def content_path():
    return config.repo() / config.CONTENT


def load_site():
    with open(content_path(), encoding='utf-8') as f:
        return json.load(f)


def load_for_editor():
    """site.json as the editor gets it: section ids already in their final form, so the server
    never has to rename a section while someone is typing."""
    site = load_site()
    if isinstance(site, dict) and site.get('sections'):
        had = {k: k in site for k in ('order', 'hidden', 'menu_labels')}
        clean_sections(site)
        for key, present in had.items():
            if not present and not site.get(key):
                site.pop(key, None)
    return site


def iter_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from iter_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from iter_strings(v)


# ---------------------------------------------------------------- site settings

def cv_file(site):
    """File name of the CV in the website folder.

    Sites made before "cv_file" existed keep working: the name is taken from the first link that
    points at a PDF in the website folder (for example "Jane_Doe_CV.pdf").
    """
    name = site.get('cv_file')
    if isinstance(name, str) and CV_NAME_RE.match(name.strip()):
        return name.strip()
    for link in site.get('links') or []:
        url = (link.get('url') or '').strip() if isinstance(link, dict) else ''
        if CV_NAME_RE.match(url):
            return url
    return DEFAULT_CV


def phone_numbers_allowed(site):
    return bool((site.get('settings') or {}).get('allow_phone_numbers'))


def find_phone_number(site):
    """A privacy rule: a phone number on a public page gets scraped. On unless switched off in Settings."""
    for s in iter_strings(site):
        if 'tel:' in s.lower():
            return s
        # Web addresses and file names (assets/uploads/clip-20261121-023510.mp4) are not phone numbers.
        text = re.sub(r'\S*[/@]\S*|\S+\.[A-Za-z][A-Za-z0-9]{1,3}\b', ' ', s)
        for m in PHONE_RE.finditer(text):
            if len(re.sub(r'\D', '', m.group())) >= 10:
                return m.group().strip()
    return None


def check_phone(site, consequence):
    if phone_numbers_allowed(site):
        return
    phone = find_phone_number(site)
    if phone:
        raise UserError('This looks like a phone number: "%s". Phone numbers are blocked on this website, so %s. '
                        'Remove it, or allow phone numbers in the Settings tab.' % (phone, consequence))


# ---------------------------------------------------------------- saving

def clean_site(site):
    if not isinstance(site, dict) or not isinstance(site.get('publications'), list):
        raise UserError('The editor sent incomplete content, so nothing was saved. Reload the page and try again.')
    for key in LISTS:
        if not isinstance(site.get(key), list):
            site[key] = []
    for link in site['links']:
        url = (link.get('url') or '').strip()
        if re.fullmatch(r'[^@\s/:]+@[^@\s/]+\.[a-zA-Z]{2,}', url):
            url = 'mailto:' + url
        link['url'] = url
    used = set()
    for pub in site['publications']:
        pid = re.sub(r'[^a-z0-9]+', '', (pub.get('id') or '').lower())
        if not pid and (pub.get('title') or '').strip():
            pid = re.sub(r'[^a-z0-9]+', '', build.plain(pub['title']).split(':')[0].lower())[:16] or 'paper'
        if not pid:
            pub['id'] = ''
            continue
        base, n = pid, 2
        while pid in used:
            pid, n = '%s%d' % (base, n), n + 1
        used.add(pid)
        pub['id'] = pid

    # Optional settings: drop anything empty or malformed so site.json stays tidy.
    if 'cv_file' in site and not (isinstance(site['cv_file'], str) and CV_NAME_RE.match(site['cv_file'].strip())):
        del site['cv_file']
    clean_sections(site)
    headings = site.get('headings')
    if isinstance(headings, dict):
        headings = {k: v.strip() for k, v in headings.items()
                    if k in build.HEADINGS and isinstance(v, str) and v.strip() and v.strip() != build.HEADINGS[k]}
    if headings:
        site['headings'] = headings
    else:
        site.pop('headings', None)
    theme = themes.clean_theme(site.get('theme'))
    if theme:
        site['theme'] = theme
    else:
        site.pop('theme', None)
    parts = set(build.section_order(site))
    hidden = [sid for sid in site.get('hidden') or [] if isinstance(sid, str) and sid in parts]
    if hidden:
        site['hidden'] = list(dict.fromkeys(hidden))
    else:
        site.pop('hidden', None)
    labels = site.get('menu_labels') if isinstance(site.get('menu_labels'), dict) else {}
    labels = {k: v.strip() for k, v in labels.items() if (k in parts or k == 'intro') and isinstance(v, str) and v.strip()}
    if labels:
        site['menu_labels'] = labels
    else:
        site.pop('menu_labels', None)
    for key in ('page_title', 'footer'):
        value = site.get(key)
        if isinstance(value, str) and value.strip():
            site[key] = value.strip()
        else:
            site.pop(key, None)
    if phone_numbers_allowed(site):
        site['settings'] = {'allow_phone_numbers': True}
    else:
        site.pop('settings', None)

    site['updated'] = datetime.now().strftime('%B %Y')
    return site


def as_list(value):
    return value if isinstance(value, list) else []


def clean_sections(site):
    """Parts of the page the person added. Each keeps both its list and its paragraphs, so switching
    between the two layouts never loses what was typed."""
    used, sections, renamed, kept = set(build.RESERVED_IDS), [], {}, set()
    for sec in site.get('sections') if isinstance(site.get('sections'), list) else []:
        if not isinstance(sec, dict):
            continue
        old = sec.get('id') if isinstance(sec.get('id'), str) else ''
        sid = re.sub(r'[^a-z0-9-]+', '-', old.lower())[:40].strip('-') or 'section'
        base, n = sid, 2
        while sid in used:
            sid, n = '%s-%d' % (base, n), n + 1
        used.add(sid)
        if old == sid:
            kept.add(sid)
        elif old and old not in build.RESERVED_IDS and old not in kept:
            # Settings naming the old id follow this section. Not when the old id is a built-in
            # part's (those settings are about the built-in part) or an earlier section kept it.
            renamed.setdefault(old, sid)
        items = [{k: str(x.get(k) or '') for k in ('bold', 'rest', 'when', 'details')}
                 for x in as_list(sec.get('items')) if isinstance(x, dict)]
        paragraphs = [p for p in as_list(sec.get('paragraphs')) if isinstance(p, str)]
        sections.append({'id': sid, 'title': str(sec.get('title') or ''),
                         'layout': 'text' if sec.get('layout') == 'text' else 'rows',
                         'items': items, 'paragraphs': paragraphs})
    if sections:
        site['sections'] = sections
    else:
        site.pop('sections', None)
    # Settings that name a part by its id follow it when the id had to change.
    site['order'] = [renamed.get(x, x) for x in as_list(site.get('order')) if isinstance(x, str)]
    site['hidden'] = [renamed.get(x, x) for x in as_list(site.get('hidden')) if isinstance(x, str)]
    if isinstance(site.get('menu_labels'), dict):
        site['menu_labels'] = {renamed.get(k, k): v for k, v in site['menu_labels'].items() if isinstance(k, str)}
    order = build.section_order(site)
    default = list(build.HEADINGS) + [sec['id'] for sec in sections]
    if order == default:
        site.pop('order', None)
    else:
        site['order'] = order


def backup_current():
    src = content_path()
    if not src.exists():
        return
    config.BACKUPS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, config.BACKUPS / ('site-%s.json' % datetime.now().strftime('%Y%m%d-%H%M%S-%f')))
    old = sorted(config.BACKUPS.glob('site-*.json'))
    for f in old[:-200]:
        f.unlink(missing_ok=True)


def write_json(path, site):
    tmp = Path(path).with_suffix('.tmp')
    tmp.parent.mkdir(parents=True, exist_ok=True)
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(site, f, ensure_ascii=False, indent=2)
        f.write('\n')
    tmp.replace(path)


def write_site(site):
    check_phone(site, 'the change was not saved')
    with config.LOCK:
        backup_current()
        write_json(content_path(), site)
        rebuild(site)


def fingerprint(site):
    """Same content -> same marker, so saving without changes does not touch index.html."""
    repo = config.repo()
    h = hashlib.sha1(json.dumps(site, sort_keys=True).encode('utf-8'))
    for name in (cv_file(site), 'style.css', 'script.js'):
        if (repo / name).exists():
            h.update((repo / name).read_bytes())
    return h.hexdigest()[:12]


def rebuild(site=None):
    repo = config.repo()
    site = site or load_site()
    build_id = fingerprint(site)
    page = build.build(site, build_id)
    tmp = repo / 'index.html.tmp'
    tmp.write_text(page, encoding='utf-8')
    tmp.replace(repo / 'index.html')
    return build_id
