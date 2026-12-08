"""Tests for the website editor. Run from the editor folder:

    python3 -m unittest discover -s tests -v

Nothing here touches the internet, GitHub, or your real website: a bare git repository in a
temporary folder plays the part of GitHub, and the editor's own settings go to a temporary folder.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

SANDBOX = Path(tempfile.mkdtemp(prefix='site-editor-tests-'))
os.environ['SITE_EDITOR_HOME'] = str(SANDBOX / 'editor-data')
os.environ['SITE_EDITOR_SITES'] = str(SANDBOX / 'Websites')
os.environ['GIT_CONFIG_GLOBAL'] = os.devnull   # ignore this computer's git name, sign-in and settings
os.environ['GIT_CONFIG_NOSYSTEM'] = '1'

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from site_editor import build, config, content, gitops, link, media, server  # noqa: E402
from site_editor.config import UserError  # noqa: E402

try:
    from PIL import Image
except ImportError:
    Image = None


def tearDownModule():
    shutil.rmtree(SANDBOX, ignore_errors=True)


def sh(*args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError('%s failed:\n%s%s' % (' '.join(args), r.stdout, r.stderr))
    return r.stdout.strip()


def new_remote(name):
    """An empty repository standing in for one just created on github.com."""
    path = SANDBOX / 'github' / (name + '.git')
    path.parent.mkdir(parents=True, exist_ok=True)
    sh('git', 'init', '-q', '--bare', str(path))
    return path


def remote_files(remote, branch='main'):
    return set(sh('git', 'ls-tree', '-r', '--name-only', branch, cwd=remote).splitlines())


def remote_file(remote, path, branch='main'):
    return sh('git', 'show', '%s:%s' % (branch, path), cwd=remote)


class BuildTests(unittest.TestCase):
    def site(self, **changes):
        site = json.loads((config.TEMPLATE / config.CONTENT).read_text(encoding='utf-8'))
        site.update(changes)
        return site

    def test_formatting_syntax(self):
        self.assertEqual(build.fmt('**bold** and *italic*'), '<strong>bold</strong> and <em>italic</em>')
        self.assertEqual(build.fmt('[a *b*](https://x.org/?q=1&r=2)'), '<a href="https://x.org/?q=1&amp;r=2">a <em>b</em></a>')
        self.assertEqual(build.fmt('π_{0.5} <script>'), 'π<sub>0.5</sub> &lt;script&gt;')
        self.assertEqual(build.plain('**A** [b](http://c) x_{1}'), 'A b x1')

    def test_template_builds_a_complete_page(self):
        page = build.build(self.site(name='Jane Doe'), 'abc123')
        self.assertIn('<h1>Jane Doe</h1>', page)
        for section in ('news', 'publications', 'experience', 'education'):
            self.assertIn('<section id="%s">' % section, page)
        self.assertTrue(page.rstrip().endswith('<!-- build abc123 -->'))

    def test_empty_parts_are_left_off_the_page(self):
        page = build.build(self.site(news=[], publications=[], current_work='', experience=[], education=[], photo=''), 'x')
        self.assertNotIn('<section', page)
        self.assertNotIn('class="portrait"', page)
        self.assertNotIn('og:image', page)

    def test_sections_the_person_adds(self):
        site = self.site(sections=[
            {'id': 'awards', 'title': 'Awards', 'layout': 'rows',
             'items': [{'bold': 'Best Paper', 'rest': 'RSS', 'when': '2026', 'details': ''}, {'bold': '', 'rest': '', 'when': ''}]},
            {'id': 'teaching', 'title': 'Teaching', 'layout': 'text', 'paragraphs': ['I teach **robotics**.', '  '],
             'items': [{'bold': 'kept for later', 'rest': '', 'when': ''}]},
            {'id': 'empty', 'title': 'Nothing yet', 'layout': 'rows', 'items': []},
            {'id': 'untitled', 'title': '', 'layout': 'text', 'paragraphs': ['no heading, so not shown']},
        ])
        page = build.build(site, 'x')
        self.assertIn('<section id="s-awards" class="custom">\n    <h2>Awards</h2>\n    <ul class="rows">', page)
        self.assertIn('<strong>Best Paper</strong>, RSS', page)
        self.assertIn('I teach <strong>robotics</strong>.', page)
        self.assertNotIn('kept for later', page)           # the list is kept, but this section shows paragraphs
        self.assertNotIn('Nothing yet', page)
        self.assertNotIn('no heading', page)
        # By default added sections come after the built-in ones, in the order they were added.
        self.assertLess(page.index('id="education"'), page.index('id="s-awards"'))
        self.assertLess(page.index('id="s-awards"'), page.index('id="s-teaching"'))

    def test_order_of_the_parts(self):
        site = self.site(sections=[{'id': 'awards', 'title': 'Awards', 'layout': 'text', 'paragraphs': ['x']}],
                         order=['awards', 'education', 'bogus', 'awards'])
        self.assertEqual(build.section_order(site), ['awards', 'education', 'news', 'publications', 'experience'])
        page = build.build(site, 'x')
        positions = [page.index(m) for m in ('id="s-awards"', 'id="education"', 'id="news"', 'id="publications"', 'id="experience"')]
        self.assertEqual(positions, sorted(positions))

    def test_headings_and_link_color(self):
        page = build.build(self.site(headings={'publications': 'Projects'}, theme={'accent': '#aa3300'}), 'x')
        self.assertIn('<h2>Projects</h2>', page)
        self.assertIn('<h2>News</h2>', page)
        self.assertIn('--link: #aa3300;', page)
        unsafe = build.build(self.site(theme={'accent': 'red;} body{display:none'}), 'x')
        self.assertNotIn('<style>', unsafe)


class DesignTests(unittest.TestCase):
    site = BuildTests.site

    def test_default_look_adds_nothing(self):
        plain_page = build.build(self.site(), 'x')
        self.assertEqual(build.build(self.site(theme={'layout': 'nonsense', 'font': 7, 'mode': None}), 'x'), plain_page)
        self.assertNotIn('<style>', plain_page)
        self.assertNotIn('<nav', plain_page)
        self.assertNotIn('<script>', plain_page)

    def test_menu_layout(self):
        page = build.build(self.site(theme={'layout': 'menu'}, hidden=['experience'],
                                     menu_labels={'publications': 'Papers', 'intro': 'Me'}), 'x')
        self.assertIn('<header class="site-nav">', page)
        self.assertIn('class="nav-toggle"', page)
        nav = page[page.index('<ul class="nav-links"'):page.index('</ul>', page.index('<ul class="nav-links"'))]
        self.assertIn('<a href="#top">Me</a>', nav)
        self.assertIn('<a href="#publications">Papers</a>', nav)
        self.assertNotIn('experience', nav)                 # hidden: not in the menu ...
        self.assertNotIn('id="experience"', page)           # ... and not on the page
        self.assertIn('var spy = function', page)                  # underlines the part being read
        self.assertIn('nav.classList.toggle(\'compact\'', page)    # drop-down when the menu would wrap
        self.assertIn("document.documentElement.classList.add('js')", page)

    def test_pages_layout_shows_one_part_at_a_time(self):
        page = build.build(self.site(theme={'layout': 'pages'}), 'x')
        self.assertIn('var pages = true;', page)
        self.assertIn('<a href="#top">Home</a>', page)
        self.assertIn('window.siteShowPart', page)

    def test_sidebar_layout(self):
        page = build.build(self.site(theme={'layout': 'sidebar', 'photo_side': 'left'}, photo='assets/me.jpg'), 'x')
        self.assertIn('<main class="page with-sidebar">', page)
        self.assertIn('<aside class="sidebar">', page)
        self.assertIn('<section id="about" class="about">', page)
        self.assertIn('<a href="#about">About</a>', page)
        self.assertNotIn('<header class="intro">', page)
        self.assertNotIn('.portrait { order: -1; }', page)   # "photo on the left" means nothing here
        no_bio = build.build(self.site(theme={'layout': 'sidebar'}, bio=[], looking=''), 'x')
        self.assertNotIn('#about', no_bio)

    def test_look_options(self):
        page = build.build(self.site(theme={'mode': 'dark', 'font': 'elegant', 'size': 'large', 'width': 'wide',
                                            'photo_shape': 'circle', 'hide_paper_media': True, 'hide_updated': True},
                                     footer='(c) **Jane**', page_title='Jane Doe | Robotics'), 'x')
        self.assertIn('color-scheme: dark', page)
        self.assertIn('Playfair+Display', page)
        self.assertIn('border-radius: 50%', page)
        self.assertIn('.page { max-width: 1180px; }', page)
        self.assertIn('.pub-media { display: none; }', page)
        self.assertIn('<footer class="footer">(c) <strong>Jane</strong></footer>', page)
        self.assertIn('<title>Jane Doe | Robotics</title>', page)
        self.assertNotIn('Last updated', page)
        nothing = build.build(self.site(theme={'hide_updated': True}), 'x')
        self.assertNotIn('<footer', nothing)

    def test_dark_links_stay_readable(self):
        from site_editor import themes
        for accent in ('#111111', '#1667c4', '#9f1239', '#ffff00'):
            t = themes.theme_of({'theme': {'accent': accent, 'mode': 'dark'}})
            self.assertGreaterEqual(themes.contrast(themes.palette(t, True)['--link'], themes.DARK['--bg']), 4.5, accent)
            light = themes.theme_of({'theme': {'accent': accent}})
            self.assertGreaterEqual(themes.contrast(themes.palette(light, False)['--link'], themes.LIGHT['--bg']), 4.5, accent)

    def test_light_links_stay_readable_and_old_sites_keep_their_color(self):
        page = build.build(self.site(theme={'accent': '#ffd400'}), 'x')
        from site_editor import themes
        link = page.split('--link: ')[1].split(';')[0]
        self.assertGreaterEqual(themes.contrast(link, '#ffffff'), 4.5)
        # A color that reads well is used exactly, on one line, as older versions wrote it.
        self.assertIn('\n  <style>:root { --link: #aa3300; }</style>\n', build.build(self.site(theme={'accent': '#aa3300'}), 'x'))

    def test_print_and_dark_extras(self):
        page = build.build(self.site(theme={'layout': 'pages', 'mode': 'dark'}), 'x')
        self.assertIn('@media print', page)
        self.assertIn('placeholder-photo.jpg"] { filter', page)
        self.assertNotIn('@media print', build.build(self.site(theme={'font': 'modern'}), 'x'))

    def test_sidebar_without_photo(self):
        page = build.build(self.site(theme={'layout': 'sidebar'}, photo=''), 'x')
        self.assertIn('<aside class="sidebar no-photo">', page)

    def test_large_text_reaches_the_menu(self):
        page = build.build(self.site(theme={'layout': 'menu', 'size': 'large'}), 'x')
        self.assertLess(page.index('.nav-links a { display: block'), page.index('.site-nav .nav-links a, .side-nav a { font-size: 16px; }'))

    def test_odd_hand_written_values_do_not_crash(self):
        odd = self.site(order=5, hidden=[['x'], 'news'], menu_labels=['x'], footer=5, page_title=7,
                        theme={'layout': 'menu'}, sections=[{'id': 5, 'title': 3, 'items': ['str', 4]},
                                                            {'id': 'ok', 'title': 'Talks', 'items': 5, 'paragraphs': 7}])
        page = build.build(odd, 'x')
        self.assertNotIn('id="news"', page)
        cleaned = content.clean_site(dict(odd, publications=[]))
        self.assertEqual([sec['id'] for sec in cleaned['sections']], ['section', 'ok'])
        self.assertEqual(cleaned['hidden'], ['news'])

    def test_renamed_section_keeps_its_settings(self):
        site = content.clean_site({'publications': [], 'sections': [{'id': 'Awards', 'title': 'Awards', 'items': [{'bold': 'x'}]},
                                                                    {'id': 'intro', 'title': 'Talks', 'paragraphs': ['y']}],
                                   'order': ['Awards', 'news'], 'hidden': ['Awards'], 'menu_labels': {'Awards': 'Prizes'}})
        self.assertEqual([sec['id'] for sec in site['sections']], ['awards', 'intro-2'])
        self.assertEqual(site['order'][0], 'awards')
        self.assertEqual(site['hidden'], ['awards'])
        self.assertEqual(site['menu_labels'], {'awards': 'Prizes'})

    def test_settings_stay_with_the_part_they_name(self):
        # Two sections with the same id: the first keeps it, and so do the settings.
        dup = content.clean_site({'publications': [], 'hidden': ['awards'], 'sections': [
            {'id': 'awards', 'title': 'First', 'items': [{'bold': 'x'}]}, {'id': 'awards', 'title': 'Second', 'items': [{'bold': 'y'}]}]})
        self.assertEqual([sec['id'] for sec in dup['sections']], ['awards', 'awards-2'])
        self.assertEqual(dup['hidden'], ['awards'])
        # A section that borrowed a built-in part's id: settings for that id stay with the built-in part.
        borrowed = content.clean_site({'publications': [], 'hidden': ['news'], 'menu_labels': {'news': 'Updates', 'intro': 'Me'},
                                       'sections': [{'id': 'news', 'title': 'Mine', 'items': [{'bold': 'x'}]},
                                                    {'id': 'intro', 'title': 'Also mine', 'items': [{'bold': 'y'}]}]})
        self.assertEqual(borrowed['hidden'], ['news'])
        self.assertEqual(borrowed['menu_labels'], {'news': 'Updates', 'intro': 'Me'})
        # 'about' and 'top' are fine for sections: their anchors are #s-about and #s-top.
        kept = content.clean_site({'publications': [], 'sections': [{'id': 'about', 'title': 'About', 'items': [{'bold': 'x'}]}]})
        self.assertEqual(kept['sections'][0]['id'], 'about')

    def test_editor_gets_final_section_ids(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / '_content').mkdir()
            (Path(d) / '_content' / 'site.json').write_text(json.dumps({'sections': [{'id': 'Awards', 'title': 'A'}], 'hidden': ['Awards']}))
            config.use_repo(Path(d), 'main', remember=False)
            site = content.load_for_editor()
            self.assertEqual(site['sections'][0]['id'], 'awards')
            self.assertEqual(site['hidden'], ['awards'])
            self.assertNotIn('order', site)

    def test_layout_details(self):
        from site_editor import themes
        pages = themes.css(themes.theme_of({'theme': {'layout': 'pages', 'accent': '#9f1239', 'mode': 'dark'}}))
        # One part at a time on screens only; printing gives every part with its own layout and the chosen color.
        self.assertIn('@media screen {\n  [hidden]', pages)
        self.assertIn('.page > .intro[hidden] { display: grid !important; }', pages)
        self.assertIn('--link: #9f1239; }', pages.split('@media print')[1])
        self.assertIn('100dvh - var(--nav-h', pages)
        side = themes.css(themes.theme_of({'theme': {'layout': 'sidebar', 'hide_paper_media': True}}))
        self.assertGreater(side.index('.pub-media { display: none; }'), side.index('@container'))
        self.assertIn('--link: #AA3300;', themes.css(themes.theme_of({'theme': {'accent': '#AA3300'}})))

    def test_line_with_blank_bold_part_still_shows(self):
        page = build.build(self.site(sections=[{'id': 'a', 'title': 'Awards', 'items': [{'bold': ' ', 'rest': 'Best paper', 'when': '2024'}]}]), 'x')
        self.assertIn('Best paper', page)

    def test_menu_text_is_escaped(self):
        page = build.build(self.site(theme={'layout': 'menu'}, menu_labels={'news': '<img src=x onerror=alert(1)>'}), 'x')
        self.assertNotIn('<img src=x', page)
        self.assertIn('&lt;img src=x onerror=alert(1)&gt;', page)

    def test_clean_design_settings(self):
        site = content.clean_site({'publications': [], 'theme': {'layout': 'menu', 'font': 'classic', 'accent': '#ABC',
                                                                   'mode': 'bogus', 'hide_updated': 'yes', 'extra': 1},
                                   'hidden': ['news', 'news', 'nope', 5], 'menu_labels': {'news': ' Updates ', 'zzz': 'x', 'intro': ''},
                                   'page_title': '  ', 'footer': ' hi '})
        self.assertEqual(site['theme'], {'layout': 'menu', 'accent': '#ABC'})  # kept as typed, like older versions
        self.assertEqual(site['hidden'], ['news'])
        self.assertEqual(site['menu_labels'], {'news': 'Updates'})
        self.assertNotIn('page_title', site)
        self.assertEqual(site['footer'], 'hi')


class ContentTests(unittest.TestCase):
    def test_cv_file_name(self):
        self.assertEqual(content.cv_file({}), 'cv.pdf')
        legacy = {'links': [{'label': 'a', 'url': 'https://x.org/paper.pdf'}, {'label': 'CV', 'url': 'Jane_Doe_CV.pdf'}]}
        self.assertEqual(content.cv_file(legacy), 'Jane_Doe_CV.pdf')
        self.assertEqual(content.cv_file({'cv_file': 'resume.pdf'}), 'resume.pdf')
        self.assertEqual(content.cv_file({'cv_file': '../../etc/passwd.pdf'}), 'cv.pdf')

    def test_phone_numbers_are_blocked_unless_allowed(self):
        site = {'bio': ['Call me on +1 (603) 555-0199 any time.'], 'publications': []}
        with self.assertRaises(UserError):
            content.check_phone(site, 'x')
        content.check_phone(dict(site, settings={'allow_phone_numbers': True}), 'x')
        content.check_phone({'bio': ['See assets/uploads/clip-20261121-023510.mp4 and arXiv 2605.01195, 2019 – 2022.']}, 'x')

    def test_clean_site_tidies_what_the_editor_sends(self):
        site = content.clean_site({
            'links': [{'label': 'mail', 'url': 'jane@example.com'}],
            'publications': [{'id': '', 'title': 'TAIL-Safe: A Thing'}, {'id': '', 'title': 'TAIL-Safe: Another'}],
            'headings': {'news': ' Updates ', 'education': '', 'bogus': 'x'},
            'theme': {'accent': 'javascript:alert(1)'},
            'cv_file': '/etc/passwd',
        })
        self.assertEqual(site['links'][0]['url'], 'mailto:jane@example.com')
        self.assertEqual([p['id'] for p in site['publications']], ['tailsafe', 'tailsafe2'])
        self.assertEqual(site['headings'], {'news': 'Updates'})
        self.assertNotIn('theme', site)
        self.assertNotIn('cv_file', site)
        with self.assertRaises(UserError):
            content.clean_site({'name': 'no lists'})

    def test_clean_sections(self):
        site = content.clean_site({'publications': [], 'sections': [
            {'id': 'News', 'title': 'Clashes with a built-in id', 'layout': 'weird', 'items': [{'bold': 1, 'x': 'dropped'}]},
            {'id': 'Talks & Posters!', 'title': 'Talks', 'layout': 'text', 'paragraphs': ['a', 5]},
            {'id': 'talks-posters', 'title': 'Same id again'},
            'not a section',
        ], 'order': ['talks-posters', 'news']})
        self.assertEqual([s['id'] for s in site['sections']], ['news-2', 'talks-posters', 'talks-posters-2'])
        self.assertEqual(site['sections'][0]['layout'], 'rows')
        self.assertEqual(site['sections'][0]['items'], [{'bold': '1', 'rest': '', 'when': '', 'details': ''}])
        self.assertEqual(site['sections'][1]['paragraphs'], ['a'])
        # 'talks-posters' named the third section, whose id had to become 'talks-posters-2'; the order follows it.
        self.assertEqual(site['order'][:2], ['talks-posters-2', 'news'])
        # Nothing added and nothing moved: site.json stays as tidy as before.
        plain = content.clean_site({'publications': [], 'sections': [], 'order': ['news', 'publications']})
        self.assertNotIn('sections', plain)
        self.assertNotIn('order', plain)

    def test_private_files(self):
        for path in ('.git/config', 'notes.db', 'assets/.DS_Store', '.env', '.claude/settings.json'):
            self.assertTrue(config.is_private(path), path)
        for path in ('index.html', 'assets/uploads/photo-1.jpg', '.nojekyll', '_content/site.json'):
            self.assertFalse(config.is_private(path), path)


class RepoAddressTests(unittest.TestCase):
    def test_what_people_type(self):
        cases = {
            'janedoe': ('https://github.com/janedoe/janedoe.github.io.git', 'https://janedoe.github.io/'),
            '@JaneDoe': ('https://github.com/JaneDoe/JaneDoe.github.io.git', 'https://janedoe.github.io/'),
            'janedoe.github.io': ('https://github.com/janedoe/janedoe.github.io.git', 'https://janedoe.github.io/'),
            'https://janedoe.github.io/blog/': ('https://github.com/janedoe/blog.git', 'https://janedoe.github.io/blog/'),
            'janedoe/portfolio': ('https://github.com/janedoe/portfolio.git', 'https://janedoe.github.io/portfolio/'),
            'https://github.com/JaneDoe/janedoe.github.io.git': ('https://github.com/JaneDoe/janedoe.github.io.git', 'https://janedoe.github.io/'),
            'github.com/janedoe/janedoe.github.io/': ('https://github.com/janedoe/janedoe.github.io.git', 'https://janedoe.github.io/'),
            'git@github.com:janedoe/janedoe.github.io.git': ('git@github.com:janedoe/janedoe.github.io.git', 'https://janedoe.github.io/'),
        }
        for typed, (url, site_url) in cases.items():
            info = link.parse_repo(typed)
            self.assertEqual((info['url'], info['site_url']), (url, site_url), typed)
        for typed in ('', 'not a repo!', 'two words', '--upload-pack=touch /tmp/x@', '-janedoe'):
            with self.assertRaises(UserError):
                link.parse_repo(typed)

    def test_github_addresses(self):
        self.assertEqual(gitops.parse_github('https://github.com/a/b.git'), ('a', 'b'))
        self.assertEqual(gitops.parse_github('git@github.com:a/b.github.io.git'), ('a', 'b.github.io'))
        self.assertEqual(gitops.parse_github('https://user:secret@github.com/a/b'), ('a', 'b'))
        self.assertIsNone(gitops.parse_github('/tmp/somewhere.git'))
        self.assertEqual(gitops.without_password('https://user:secret@github.com/a/b'), 'https://github.com/a/b')


class ConnectAndPublishTests(unittest.TestCase):
    """The whole journey of a new person, with a local folder in place of GitHub."""

    def connect(self, name, **kw):
        self.remote = new_remote(name)
        return link.connect(str(self.remote), author=kw.pop('author', 'Jane Doe'), **kw)

    def test_new_empty_repository_gets_the_starter_site(self):
        state = self.connect('fresh')
        folder = Path(state['folder'])
        self.assertTrue(state['linked'])
        self.assertEqual(folder, (SANDBOX / 'Websites' / 'fresh').resolve())
        self.assertEqual(state['branch'], 'main')
        for f in ('_content/site.json', 'index.html', 'style.css', 'script.js', '.nojekyll', 'assets/icon-48.png'):
            self.assertTrue((folder / f).exists(), f)
        site = content.load_site()
        self.assertEqual(site['name'], 'Jane Doe')
        self.assertIn('**Jane Doe**', site['publications'][0]['authors'])
        self.assertIn('<h1>Jane Doe</h1>', (folder / 'index.html').read_text(encoding='utf-8'))
        self.assertEqual(sh('git', 'config', 'user.name', cwd=folder), 'Jane Doe')
        self.assertTrue(sh('git', 'config', 'user.email', cwd=folder).endswith('@users.noreply.github.com'))
        # The connection is remembered for the next start.
        self.assertEqual(config.load_config()['repo'], str(folder))

    def test_publish_sends_only_website_files(self):
        folder = Path(self.connect('publish')['folder'])
        (folder / 'notes.db').write_bytes(b'private')
        (folder / 'assets' / '.DS_Store').write_bytes(b'junk')
        (folder / 'diary.txt').write_text('not part of the site')

        status = gitops.status()
        self.assertTrue(status['never_published'])
        self.assertIn('Page text', status['changes'])

        result = gitops.publish('first version')
        self.assertTrue(result['published'])
        files = remote_files(self.remote)
        self.assertLessEqual({'index.html', 'style.css', 'script.js', '.nojekyll', '_content/site.json',
                              'assets/placeholder-photo.jpg'}, files)
        self.assertFalse({'notes.db', 'assets/.DS_Store', 'diary.txt'} & files)
        self.assertIn('<!-- build %s -->' % result['build'], remote_file(self.remote, 'index.html'))
        self.assertEqual(gitops.status()['changes'], [])
        self.assertFalse(gitops.publish('')['published'])   # nothing new the second time

    def test_edit_publish_and_undo(self):
        self.connect('edit')
        gitops.publish('')
        site = content.load_site()
        site['bio'][0] = 'A **new** introduction.'
        content.write_site(content.clean_site(site))
        self.assertIn('Page text', gitops.status()['changes'])
        gitops.discard()
        self.assertNotIn('A **new** introduction.', content.load_site()['bio'])
        self.assertEqual(gitops.status()['changes'], [])

        site = content.load_site()
        site['bio'][0] = 'Published introduction.'
        content.write_site(content.clean_site(site))
        self.assertTrue(gitops.publish('intro')['published'])
        self.assertIn('Published introduction.', remote_file(self.remote, 'index.html'))

    def test_changes_made_elsewhere_are_picked_up_before_publishing(self):
        folder = Path(self.connect('elsewhere')['folder'])
        gitops.publish('')
        other = SANDBOX / 'other-computer'
        sh('git', 'clone', '-q', '-b', 'main', str(self.remote), str(other))
        (other / 'extra.txt').write_text('added on github.com')
        sh('git', 'add', 'extra.txt', cwd=other)
        sh('git', '-c', 'user.name=x', '-c', 'user.email=x@x', 'commit', '-q', '-m', 'elsewhere', cwd=other)
        sh('git', 'push', '-q', 'origin', 'HEAD:main', cwd=other)

        site = content.load_site()
        site['looking'] = 'Looking for collaborators.'
        content.write_site(content.clean_site(site))
        self.assertTrue(gitops.publish('')['published'])
        self.assertLessEqual({'extra.txt', 'index.html'}, remote_files(self.remote))
        self.assertTrue((folder / 'extra.txt').exists())

    def test_a_second_computer_gets_the_existing_site_not_the_template(self):
        self.connect('second', author='Jane Doe')
        site = content.load_site()
        site['name'] = 'Dr. Jane Doe'
        content.write_site(content.clean_site(site))
        gitops.publish('')
        laptop = SANDBOX / 'laptop-copy'
        state = link.connect(str(self.remote), folder=str(laptop), author='Somebody Else')
        self.assertEqual(Path(state['folder']), laptop.resolve())
        self.assertEqual(content.load_site()['name'], 'Dr. Jane Doe')

    def test_existing_hand_made_site_needs_a_yes_before_it_is_replaced(self):
        remote = new_remote('handmade')
        seed = SANDBOX / 'handmade-seed'
        sh('git', 'clone', '-q', str(remote), str(seed))
        (seed / 'index.html').write_text('<h1>my old page</h1>')
        sh('git', 'add', '.', cwd=seed)
        sh('git', '-c', 'user.name=x', '-c', 'user.email=x@x', 'commit', '-q', '-m', 'old', cwd=seed)
        sh('git', 'push', '-q', 'origin', 'HEAD:master', cwd=seed)

        before = config.REPO
        answer = link.connect(str(remote), author='Jane')
        self.assertTrue(answer.get('needs_confirm'))
        self.assertEqual(config.REPO, before)   # nothing switched yet
        self.assertEqual((Path(answer['folder']) / 'index.html').read_text(), '<h1>my old page</h1>')

        state = link.connect(str(remote), author='Jane', replace=True)
        self.assertEqual(state['branch'], 'master')   # publishes to the branch the repository already uses
        self.assertIn('<h1>Jane</h1>', (Path(state['folder']) / 'index.html').read_text(encoding='utf-8'))
        self.assertTrue(gitops.publish('')['published'])
        self.assertIn('<h1>Jane</h1>', remote_file(remote, 'index.html', 'master'))

    def test_helpful_errors(self):
        with self.assertRaises(UserError) as missing:
            link.connect(str(SANDBOX / 'github' / 'does-not-exist.git'))
        self.assertIn('could not find', str(missing.exception).lower())
        busy = SANDBOX / 'busy-folder'
        busy.mkdir()
        (busy / 'file.txt').write_text('x')
        with self.assertRaises(UserError) as taken:
            link.connect(str(new_remote('busy')), folder=str(busy))
        self.assertIn('not empty', str(taken.exception))


class NeverHangTests(unittest.TestCase):
    """Git can start helpers (a sign-in window, ssh) that outlive it. The editor must still answer."""

    @unittest.skipUnless(os.name == 'posix', 'uses a POSIX shell to start a helper that outlives its parent')
    def test_a_stuck_helper_cannot_freeze_the_editor(self):
        import time
        start = time.monotonic()
        # The child is stopped at the timeout, but the helper it left behind still holds the output open.
        with self.assertRaises(subprocess.TimeoutExpired):
            gitops.run_program(['sh', '-c', 'sleep 60 & sleep 60'], timeout=1)
        self.assertLess(time.monotonic() - start, 15)

    def test_output_is_read_as_utf8(self):
        r = gitops.run_program([sys.executable, '-c', 'import sys; sys.stdout.buffer.write("José ✓".encode("utf-8"))'])
        self.assertEqual((r.returncode, r.stdout), (0, 'José ✓'))

    def test_missing_github_repository_is_reported_without_asking_git(self):
        calls = []
        real_lookup, real_run = link.github_lookup, gitops.run_git
        link.github_lookup = lambda owner, name: 'missing'
        gitops.run_git = lambda *a, **k: calls.append(a) or real_run(*a, **k)
        config.save_github_token('ghp_' + 'b' * 36)
        try:
            with self.assertRaises(UserError) as e:
                link.connect('janedoe', folder=str(SANDBOX / 'never-made'))
        finally:
            link.github_lookup, gitops.run_git = real_lookup, real_run
            config.save_github_token('')
        self.assertIn('no repository "janedoe/janedoe.github.io"', str(e.exception))
        self.assertEqual(e.exception.extra['create_url'], link.NEW_REPO_URL % 'janedoe.github.io')
        self.assertEqual(calls, [])
        self.assertFalse((SANDBOX / 'never-made').exists())


class TokenTests(unittest.TestCase):
    def tearDown(self):
        config.save_github_token('')

    @unittest.skipUnless(shutil.which('sh'), 'needs a POSIX shell (Git for Windows brings its own)')
    def test_token_is_private_and_only_given_to_network_commands(self):
        with self.assertRaises(UserError):
            config.save_github_token('too short')
        config.save_github_token('ghp_' + 'a' * 36)
        self.assertEqual(config.github_token(), 'ghp_' + 'a' * 36)
        if os.name == 'posix':
            self.assertEqual(config.GITHUB_TOKEN_FILE.stat().st_mode & 0o077, 0)
        self.assertTrue(link.state()['has_token'])
        self.assertNotIn('ghp_', json.dumps(link.state()))
        # The helper hands git the token from the environment; it is never part of a command line.
        script = gitops.TOKEN_HELPER[1:] + ' get'
        out = subprocess.run(['sh', '-c', script], capture_output=True, text=True,
                             env=dict(os.environ, SITE_EDITOR_GIT_TOKEN='tok123')).stdout
        self.assertEqual(out.split(), ['username=x-access-token', 'password=tok123'])
        config.save_github_token('')
        self.assertEqual(config.github_token(), '')


class ServerTests(unittest.TestCase):
    """The editor page's requests, against a real server on a spare port."""

    @classmethod
    def setUpClass(cls):
        config.load_session_token()
        config.use_repo(None, remember=False)
        cls.httpd = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        cls.base = 'http://127.0.0.1:%d' % cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.remote = new_remote('served')

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def call(self, path, body=None, data=None, token=True, method=None):
        headers = {'X-Editor-Token': config.SESSION_TOKEN} if token else {}
        if body is not None:
            data = json.dumps(body).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method or ('POST' if data is not None else 'GET'))
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw, code, ctype = r.read(), r.status, r.headers.get('Content-Type', '')
        except urllib.error.HTTPError as e:
            raw, code, ctype = e.read(), e.code, e.headers.get('Content-Type', '')
        return code, (json.loads(raw) if 'json' in ctype else raw)

    def test_1_before_setup(self):
        code, page = self.call('/', token=False)
        self.assertEqual(code, 200)
        self.assertIn(b'/static/js/main.js', page)
        code, js = self.call('/static/js/main.js', token=False)
        self.assertEqual(code, 200)
        self.assertEqual(self.call('/api/setup', token=False)[0], 403)
        code, state = self.call('/api/setup')
        self.assertEqual((code, state['linked']), (200, False))
        code, answer = self.call('/api/content')
        self.assertEqual(code, 409)
        self.assertTrue(answer['unlinked'])
        self.assertEqual(self.call('/site/', token=False)[0], 404)

    def test_2_connect_edit_upload(self):
        code, answer = self.call('/api/link', {'repo': 'someone/' + 'x' * 30 + '-missing', 'folder': str(SANDBOX / 'nowhere')})
        if code == 400:   # offline, or GitHub says there is no such repository: either way a readable message
            self.assertIn('error', answer)
        code, state = self.call('/api/link', {'repo': str(self.remote), 'author': 'Ada Lovelace'})
        self.assertEqual(code, 200, state)
        self.assertTrue(state['linked'])

        code, data = self.call('/api/content')
        self.assertEqual(data['site']['name'], 'Ada Lovelace')
        site = data['site']
        site['bio'] = ['Hello from the test.']
        code, saved = self.call('/api/content', {'site': site})
        self.assertEqual(code, 200, saved)
        code, page = self.call('/site/', token=False)
        self.assertIn(b'Hello from the test.', page)

        site['bio'] = ['Ring 603-555-0199 now']
        code, refused = self.call('/api/content', {'site': site})
        self.assertEqual(code, 400)
        self.assertIn('phone number', refused['error'])

        # Private files in the website folder are never served to the preview.
        (config.REPO / 'secret.db').write_bytes(b'x')
        self.assertEqual(self.call('/site/secret.db', token=False)[0], 404)
        self.assertEqual(self.call('/site/.git/config', token=False)[0], 404)
        self.assertEqual(self.call('/site/../../etc/passwd', token=False)[0], 404)

        code, cv = self.call('/api/upload?kind=cv&filename=my.pdf', data=b'%PDF-1.4 fake cv')
        self.assertEqual((code, cv['path']), (200, 'cv.pdf'))
        code, bad = self.call('/api/upload?kind=cv&filename=my.pdf', data=b'not a pdf')
        self.assertEqual(code, 400)

        code, result = self.call('/api/publish', {'note': 'from the server test'})
        self.assertEqual(code, 200, result)
        self.assertTrue(result['published'])
        self.assertIn('cv.pdf', remote_files(self.remote))
        code, check = self.call('/api/check-connection', {})
        self.assertEqual(code, 200, check)

    @unittest.skipUnless(Image, 'Pillow is not installed')
    def test_3_pictures(self):
        if not config.linked():
            self.call('/api/link', {'repo': str(self.remote), 'author': 'Ada Lovelace'})
        tall = SANDBOX / 'tall.png'
        Image.new('RGB', (600, 900), '#336699').save(tall)
        code, photo = self.call('/api/upload?kind=photo&filename=tall.png', data=tall.read_bytes())
        self.assertEqual(code, 200, photo)
        with Image.open(config.REPO / photo['path']) as im:
            self.assertEqual(im.size, (480, 480))
        code, pic = self.call('/api/upload?kind=paper-image&filename=tall.png&pub=mypaper', data=tall.read_bytes())
        self.assertEqual(code, 200, pic)
        self.assertTrue(pic['path'].startswith('assets/uploads/mypaper-'))
        with Image.open(config.REPO / pic['path']) as im:
            self.assertEqual(im.size, (640, 360))
        code, bad = self.call('/api/upload?kind=photo&filename=x.jpg', data=b'this is not a picture')
        self.assertEqual(code, 400)
        self.assertIn('not a picture', bad['error'])

    @unittest.skipUnless(media.capabilities()['video'], 'ffmpeg is not installed')
    def test_4_video(self):
        if not config.linked():
            self.call('/api/link', {'repo': str(self.remote), 'author': 'Ada Lovelace'})
        clip = SANDBOX / 'demo.mp4'
        made = subprocess.run([media.FFMPEG, '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=duration=6:size=320x240:rate=12',
                               '-pix_fmt', 'yuv420p', str(clip)], capture_output=True, text=True)
        if made.returncode != 0:
            self.skipTest('this ffmpeg cannot make a test video')
        code, video = self.call('/api/upload?kind=paper-video&filename=demo.mp4&pub=mypaper', data=clip.read_bytes())
        self.assertEqual(code, 200, video)
        for key in ('full_video', 'clip', 'poster'):
            self.assertTrue((config.REPO / video[key]).exists(), key)
        self.assertEqual(video['duration'], '0:06')


if __name__ == '__main__':
    unittest.main()
