"""Connecting a GitHub repository: download it, install the starter site if it is empty, remember it."""
import json
import os
import re
import shutil
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from . import config, content, gitops, media
from .config import UserError

NEW_REPO_URL = 'https://github.com/new?name=%s&visibility=public'
NEW_TOKEN_URL = 'https://github.com/settings/tokens/new?scopes=public_repo&description=Website%20editor'


def parse_repo(text):
    """Understand what the person typed: a username, "owner/name", a github.io address or a full git address.

    Returns {'url', 'owner', 'name', 'site_url', 'github'}.
    """
    t = (text or '').strip().rstrip('/')
    if not t:
        raise UserError('Type your GitHub username, or the address of your repository.')
    if t.startswith('-'):
        raise UserError('A repository address cannot start with "-".')

    def github(owner, name):
        name = re.sub(r'\.git$', '', name)
        pages_root = name.lower() == owner.lower() + '.github.io'
        site_url = 'https://%s.github.io/' % owner.lower() + ('' if pages_root else name + '/')
        return {'url': 'https://github.com/%s/%s.git' % (owner, name), 'owner': owner, 'name': name,
                'site_url': site_url, 'github': True}

    m = re.match(r'(?:https?://)?([\w-]+)\.github\.io(?:/([\w.-]+))?$', t, re.I)      # jane.github.io[/project]
    if m:
        return github(m.group(1), m.group(2) or m.group(1) + '.github.io')
    m = re.match(r'git@github\.com:([\w.-]+)/([\w.-]+?)(?:\.git)?$', t, re.I)          # SSH address
    if m:
        return dict(github(m.group(1), m.group(2)), url=t)
    m = re.match(r'(?:https?://)?(?:www\.)?github\.com/([\w.-]+)/([\w.-]+)$', t, re.I)  # web or https address
    if m:
        return github(m.group(1), m.group(2))
    m = re.match(r'([\w-]+)/([\w.-]+)$', t)                                             # owner/name
    if m and not os.path.exists(os.path.expanduser(t)):
        return github(m.group(1), m.group(2))
    if re.match(r'@?[\w-]+$', t):                                                       # just a username
        owner = t.lstrip('@')
        return github(owner, owner + '.github.io')
    if '://' in t or t.endswith('.git') or '@' in t or os.path.exists(os.path.expanduser(t)):  # any other git address
        name = re.sub(r'\.git$', '', re.split(r'[/:\\]', t)[-1]) or 'website'
        if os.path.exists(os.path.expanduser(t)):
            t = os.path.expanduser(t)
        return {'url': t, 'owner': '', 'name': name, 'site_url': '', 'github': False}
    raise UserError('"%s" does not look like a GitHub username or repository address. '
                    'Examples: janedoe   or   https://github.com/janedoe/janedoe.github.io' % text.strip())


def github_lookup(owner, name):
    """Ask GitHub's website (not git) whether a repository exists. Never opens a sign-in window.

    Returns 'public', 'private', 'missing', or None when GitHub could not be asked (offline). Without a
    saved token, a private repository looks the same as a missing one, so 'missing' is only certain
    for public repositories.
    """
    req = urllib.request.Request('https://api.github.com/repos/%s/%s' % (owner, name),
                                 headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'site-editor'})
    token = config.github_token()
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return 'private' if json.load(r).get('private') else 'public'
    except urllib.error.HTTPError as e:
        return 'missing' if e.code == 404 else None
    except Exception:
        return None


def same_repo(a, b):
    ga, gb = gitops.parse_github(a), gitops.parse_github(b)
    if ga and gb:
        return (ga[0].lower(), ga[1].lower()) == (gb[0].lower(), gb[1].lower())
    return re.sub(r'(\.git)?/*$', '', a) == re.sub(r'(\.git)?/*$', '', b)


def is_git_folder(folder):
    return (Path(folder) / '.git').exists()


def install_template(target, info, author, replace=False):
    """Copy the starter site into a website folder and fill in the name and address."""
    target = Path(target)
    for src in sorted(config.TEMPLATE.rglob('*')):
        rel = src.relative_to(config.TEMPLATE)
        dest = target / rel
        if src.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
        elif replace or not dest.exists() or rel.as_posix() in ('style.css', 'script.js'):
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)

    raw = (config.TEMPLATE / config.CONTENT).read_text(encoding='utf-8')
    author = (author or '').strip() or info.get('owner') or 'Your Name'
    site = json.loads(raw.replace('Your Name', json.dumps(author)[1:-1])
                         .replace('your-username', info.get('owner') or 'your-username'))
    site['site_url'] = info.get('site_url', '')
    site['news'] = [{'date': datetime.now().strftime('%b %Y'), 'text': 'Launched this website.'}]
    site['updated'] = datetime.now().strftime('%B %Y')
    content.write_json(target / config.CONTENT, site)


def git_identity(cwd):
    return {key: gitops.run_git(['config', 'user.' + key], cwd=cwd).stdout.strip() for key in ('name', 'email')}


def set_identity(cwd, info, author, email):
    """Commits need a name and an e-mail address. Use what is given; otherwise keep what git already
    knows; otherwise fall back to GitHub's private "noreply" address so no real e-mail is published."""
    have = git_identity(cwd)
    name = (author or '').strip()
    email = (email or '').strip()
    if email and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        raise UserError('"%s" is not an e-mail address. Leave the box empty to use a private GitHub address.' % email)
    if name and name != have['name'] or not have['name']:
        gitops.run_git(['config', 'user.name', name or info.get('owner') or 'Website editor'], cwd=cwd)
    if email and email != have['email'] or not have['email']:
        fallback = '%s@users.noreply.github.com' % (info.get('owner') or 'website-editor')
        gitops.run_git(['config', 'user.email', email or fallback], cwd=cwd)


def connect(repo_text, folder='', author='', email='', token=None, replace=False):
    """Connect the editor to a repository. Safe to call again with the same answers."""
    with config.LOCK:
        info = parse_repo(repo_text)
        if token is not None and token.strip():
            config.save_github_token(token)
        target = Path(folder.strip()).expanduser().resolve() if (folder or '').strip() else config.SITES_DIR / info['name']

        if is_git_folder(target):
            # Already on this computer: use it as it is.
            existing = gitops.remote_url(target)
            if not existing:
                gitops.run_git(['remote', 'add', 'origin', info['url']], cwd=target)
            elif not same_repo(existing, info['url']):
                raise UserError('The folder %s already belongs to a different repository (%s). '
                                'Choose another folder under "More options".' % (target, gitops.without_password(existing)))
        elif target.exists() and any(target.iterdir()):
            raise UserError('The folder %s already exists and is not empty. Choose another folder under '
                            '"More options", or move that folder away first.' % target)
        else:
            create = {'create_url': NEW_REPO_URL % info['name'], 'repo_name': info['name']} if info['github'] else {}
            found = github_lookup(info['owner'], info['name']) if info['github'] else None
            if found == 'missing' and config.github_token():
                raise UserError('There is no repository "%s/%s" on GitHub yet.' % (info['owner'], info['name']), **create)
            # A public repository downloads without signing in, so no sign-in window can get in the way.
            public = found == 'public' and info['url'].startswith('https://')
            if not public:
                # Private, or not on GitHub, or GitHub could not be asked: git finds out, signing in if it must.
                check = gitops.run_git(['ls-remote', '--', info['url']], timeout=240, net=True)
                if check.returncode != 0:
                    message = gitops.friendly_git_error(check.stderr + check.stdout)
                    if found == 'missing':
                        message = ('GitHub has no public repository "%s/%s". Check the name, or create it.'
                                   % (info['owner'], info['name']))
                    raise UserError(message, 'git ls-remote %s\n%s' % (info['url'], check.stderr), **create)
            target.parent.mkdir(parents=True, exist_ok=True)
            clone = gitops.run_git(['clone', '-q', '--', info['url'], str(target)], timeout=900, net=True, anonymous=public)
            if clone.returncode != 0:
                raise UserError(gitops.friendly_git_error(clone.stderr + clone.stdout),
                                'git clone %s\n%s' % (info['url'], clone.stderr))

        branch = gitops.current_branch(target)
        empty = gitops.run_git(['rev-parse', '--verify', '-q', 'HEAD'], cwd=target).returncode != 0
        if empty:
            # Nothing checked out does not always mean an empty repository: the download can also
            # arrive without a default branch. If the website is there, switch to it.
            refs = gitops.run_git(['for-each-ref', '--format=%(refname:strip=3)', 'refs/remotes/origin'], cwd=target)
            names = [n for n in refs.stdout.split() if n != 'HEAD']
            if names:
                branch = next((n for n in ('main', 'master', 'gh-pages') if n in names), names[0])
                switch = gitops.run_git(['checkout', '-q', '-B', branch, '--track', 'origin/' + branch], cwd=target)
                if switch.returncode != 0:
                    raise UserError('The repository was downloaded to %s, but its files could not be opened.' % target,
                                    switch.stderr)
                empty = False
        if empty and branch != 'main':
            gitops.run_git(['symbolic-ref', 'HEAD', 'refs/heads/main'], cwd=target)
            branch = 'main'
        if not branch:
            raise UserError('The website folder %s is not on a branch, so the editor cannot publish from it.' % target)

        if not (target / config.CONTENT).exists():
            if (target / 'index.html').exists() and not replace:
                return {'needs_confirm': True, 'folder': str(target),
                        'message': 'This repository already has a website (an index.html file) that was not made '
                                   'with this editor. Connecting will replace its front page with the starter '
                                   'site. The old version stays in the repository\'s history on GitHub.'}
            install_template(target, info, author, replace=replace)
        set_identity(target, info, author, email)

        config.use_repo(target, branch)
        content.rebuild()
        config.log('connected', gitops.without_password(info['url']), 'folder', target, 'branch', branch)
        return state()


def check_connection():
    """Can this computer reach the repository, and is it allowed to publish?"""
    with config.LOCK:
        url = gitops.remote_url()
        if not url:
            raise UserError('The website folder is not connected to GitHub yet. Use "Connect a different repository".')
        r = gitops.run_git(['ls-remote', 'origin'], cwd=config.repo(), timeout=240, net=True)
        if r.returncode != 0:
            raise UserError(gitops.friendly_git_error(r.stderr + r.stdout), r.stderr)
        if gitops.has_commits():
            r = gitops.run_git(['push', '--dry-run', 'origin', 'HEAD:' + config.BRANCH], cwd=config.repo(), timeout=240, net=True)
            if r.returncode != 0 and 'rejected' not in (r.stderr + r.stdout).lower():
                raise UserError(gitops.friendly_git_error(r.stderr + r.stdout), r.stderr)
            return {'ok': True, 'message': 'Connected. This computer is allowed to publish to the repository.'}
        return {'ok': True, 'message': 'Connected. Sign-in is checked for real the first time you press Publish.'}


def state():
    """Everything the editor page needs to know about the connection."""
    out = {'linked': config.linked(), 'version': config.VERSION, 'has_git': bool(shutil.which('git')),
           'has_token': bool(config.github_token()), 'default_folder': str(config.SITES_DIR),
           'capabilities': media.capabilities(), 'new_token_url': NEW_TOKEN_URL,
           'folder': '', 'remote': '', 'repo': '', 'branch': config.BRANCH, 'repo_web': '',
           'git_name': '', 'git_email': '', 'missing_folder': ''}
    if config.REPO is not None and not config.linked():
        out['missing_folder'] = str(config.REPO)
    if not out['has_git']:
        return out
    if config.linked():
        url = gitops.remote_url()
        github = gitops.parse_github(url)
        out.update(folder=str(config.REPO), remote=gitops.without_password(url),
                   repo='%s/%s' % github if github else gitops.without_password(url),
                   repo_web='https://github.com/%s/%s' % github if github else '')
        out.update({'git_' + k: v for k, v in git_identity(config.REPO).items()})
    else:
        out.update({'git_' + k: v for k, v in git_identity(None).items()})
    return out
