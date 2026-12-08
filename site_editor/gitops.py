"""Git: what changed, publishing to GitHub, and undoing unpublished changes."""
import os
import re
import secrets
import signal
import subprocess
import tempfile
import time
import urllib.request

from . import config, content
from .config import UserError

# With a token saved in the editor, git is told to use it and nothing else. The token travels in
# an environment variable, so it is never written into the website folder or shown in a command line.
TOKEN_HELPER = ('!f() { test "$1" = get && echo username=x-access-token && '
                'echo "password=$SITE_EDITOR_GIT_TOKEN"; }; f')


def kill_tree(proc):
    """Stop a program and everything it started (git starts sign-in helpers and ssh)."""
    try:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)], capture_output=True, timeout=30)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        pass
    try:
        proc.kill()
    except Exception:
        pass


def run_program(cmd, cwd=None, env=None, timeout=60):
    """Run a program and return a CompletedProcess, or raise subprocess.TimeoutExpired.

    Output goes to temporary files, not pipes. With pipes, a helper that git started (on Windows the
    GitHub sign-in window of Git Credential Manager) keeps the pipe open after git itself has been
    stopped, and reading the output then waits forever: the editor hung on "Connecting…".
    """
    extra = {} if os.name == 'nt' else {'start_new_session': True}
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, **extra)
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_tree(proc)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            raise
        out.seek(0)
        err.seek(0)
        return subprocess.CompletedProcess(cmd, proc.returncode, out.read().decode('utf-8', 'replace'),
                                           err.read().decode('utf-8', 'replace'))


def run_git(args, cwd=None, timeout=60, net=False, anonymous=False):
    """Run git and return the finished process.

    `net`: the command talks to GitHub, so the saved access token is used if there is one.
    `anonymous`: use no sign-in at all (enough to download a public repository, and it never
    opens a sign-in window).
    """
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', LC_ALL='C', GIT_ALLOW_PROTOCOL='https:http:ssh:git:file')
    # ssh must never stop to ask a question nobody can see (an unknown host key, a passphrase).
    env.setdefault('GIT_SSH_COMMAND', 'ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new')
    cmd = ['git']
    token = config.github_token() if net and not anonymous else ''
    if anonymous:
        cmd += ['-c', 'credential.helper=', '-c', 'credential.interactive=false']
    elif token:
        env['SITE_EDITOR_GIT_TOKEN'] = token
        cmd += ['-c', 'credential.helper=', '-c', 'credential.helper=' + TOKEN_HELPER]
    try:
        return run_program(cmd + list(args), cwd=str(cwd) if cwd else None, env=env, timeout=timeout)
    except FileNotFoundError:
        raise UserError('Git is not installed on this computer. Install it from https://git-scm.com and start '
                        'the editor again.')
    except subprocess.TimeoutExpired:
        raise UserError('GitHub did not answer in time. If a GitHub sign-in window opened, it may be hidden '
                        'behind your browser: finish signing in there and try again. Or paste a GitHub access '
                        'token (Settings tab, or "More options" when connecting) so no sign-in window is needed.',
                        'git %s (stopped after %d seconds)' % (' '.join(args), timeout))


def git(*args, timeout=60, check=True, net=False):
    """Run git in the connected website folder and return what it printed."""
    r = run_git(args, cwd=config.repo(), timeout=timeout, net=net)
    if check and r.returncode != 0:
        raise UserError(friendly_git_error(r.stderr + r.stdout), 'git %s\n%s%s' % (' '.join(args), r.stdout, r.stderr))
    return r.stdout.rstrip()  # keep leading spaces: `git status --porcelain` lines start with one


def friendly_git_error(text):
    t = text.lower()
    if 'could not resolve host' in t or 'unable to access' in t and 'resolve' in t:
        return 'There is no internet connection right now. Your changes are saved on this computer; try again later.'
    if 'repository not found' in t or 'does not appear to be a git repository' in t or 'not found' in t and 'repository' in t:
        return ('GitHub could not find that repository, or this computer is not allowed to see it. '
                'Check the name, and that the repository exists on github.com.')
    if ('authentication failed' in t or 'could not read username' in t or 'could not read password' in t
            or '403' in t or 'permission denied' in t or 'permission to' in t and 'denied' in t):
        return ('GitHub did not accept the sign-in saved on this computer. Your changes are saved here. '
                'Open the Settings tab and paste a new GitHub access token.')
    if 'file size limit' in t or 'larger than' in t or 'exceeds' in t and 'size' in t:
        return 'One of the files is too big for GitHub (the limit is 100 MB). Use a shorter or smaller video.'
    if 'please tell me who you are' in t or 'unable to auto-detect email' in t:
        return 'Git does not know your name yet. Open the Settings tab, connect the repository again and fill in your name.'
    if 'conflict' in t:
        return ('The website was also changed somewhere else (for example on github.com), and the two versions '
                'clash. Nothing was published. Ask for help merging them.')
    return 'Publishing stopped because of an unexpected problem. Nothing on the live website changed.'


# ---------------------------------------------------------------- what the repository is

def current_branch(cwd=None):
    """Name of the checked-out branch; also works in a brand-new repository with no commits."""
    r = run_git(['symbolic-ref', '--short', '-q', 'HEAD'], cwd=cwd or config.repo())
    return r.stdout.strip()


def remote_url(cwd=None):
    r = run_git(['remote', 'get-url', 'origin'], cwd=cwd or config.repo())
    return r.stdout.strip() if r.returncode == 0 else ''


def parse_github(url):
    """('owner', 'name') for a github.com address, else None."""
    m = re.match(r'(?:https?://(?:[^@/]+@)?github\.com/|git@github\.com:|ssh://git@github\.com/)'
                 r'([\w.-]+)/([\w.-]+?)(?:\.git)?/?$', (url or '').strip(), re.I)
    return (m.group(1), m.group(2)) if m else None


def without_password(url):
    return re.sub(r'(https?://)[^@/]+@', r'\1', url or '')


def has_commits():
    return bool(git('rev-parse', '--verify', '-q', 'HEAD', check=False))


def upstream():
    return 'origin/' + config.BRANCH


def upstream_known():
    return bool(git('rev-parse', '--verify', '-q', upstream(), check=False))


# ---------------------------------------------------------------- what would be published

def publish_paths(site):
    """Only these are ever committed. Anything else in the website folder stays on this computer."""
    return ['index.html', 'style.css', 'script.js', '.nojekyll', '_content', 'assets', 'videos', content.cv_file(site)]


def existing_paths(site):
    repo = config.repo()
    return [p for p in publish_paths(site) if (repo / p).exists() or git('ls-files', '--', p, check=False)]


def describe(path, site):
    labels = [
        ('_content/', 'Page text'), ('index.html', None), ('.nojekyll', None), ('style.css', 'Website files'),
        ('script.js', 'Website files'), (content.cv_file(site), 'CV (PDF)'), ('assets/icon-', 'Website files'),
        ('assets/uploads/photo-', 'Photo'), ('assets/uploads/', 'Picture or video'), ('videos/', 'Video'),
        ('assets/placeholder-photo', 'Website files'), ('assets/', 'Picture or video'),
    ]
    for prefix, label in labels:
        if path.startswith(prefix):
            return label
    return path


def status():
    with config.LOCK:
        site = content.load_site()
        lines = git('status', '--porcelain', '-uall', '--', *existing_paths(site)).splitlines()
        changes, seen = [], set()
        for line in lines:
            path = line[3:].strip().strip('"')
            if ' -> ' in path:
                path = path.split(' -> ')[1]
            if config.is_private(path):
                continue
            label = describe(path, site)
            if label and label not in seen:
                seen.add(label)
                changes.append(label)
        ahead = 0
        if upstream_known():
            ahead = int(git('rev-list', '--count', upstream() + '..HEAD', check=False) or 0)
        elif has_commits():
            ahead = int(git('rev-list', '--count', 'HEAD', check=False) or 0)
        if ahead:
            changes.append('%d earlier update%s saved but not yet sent to GitHub' % (ahead, 's' if ahead > 1 else ''))
        last = git('log', '-1', '--format=%cr', upstream(), check=False) if upstream_known() else ''
        github = parse_github(remote_url())
        return {'changes': changes, 'last_published': last, 'site_url': site.get('site_url', ''),
                'never_published': not upstream_known(),
                'pages_settings': 'https://github.com/%s/%s/settings/pages' % github if github else ''}


def remove_unused_uploads(site):
    """Delete pictures and videos the editor made that the page no longer uses (for example a replaced
    picture). Only the editor's own two folders are touched; nothing else in the website folder is."""
    repo = config.repo()
    referenced = set(content.iter_strings(site))
    files = git('ls-files', '--cached', '--others', '--exclude-standard', '--',
                config.UPLOADS.as_posix(), config.VIDEOS.as_posix(), check=False)
    for rel in set(files.splitlines()):
        f = repo / rel
        if rel and rel not in referenced and f.exists() and time.time() - f.stat().st_mtime > 60:
            f.unlink()


def iter_files(folder):
    return [p for p in folder.rglob('*') if p.is_file()] if folder.exists() else []


# ---------------------------------------------------------------- publish, undo

def publish(note):
    with config.LOCK:
        repo, branch = config.repo(), config.BRANCH
        on = current_branch()
        if on != branch:
            raise UserError('The website folder is not on its main version (it is on "%s", not "%s"), so nothing '
                            'was published.' % (on or 'no branch', branch))
        site = content.load_site()
        content.check_phone(site, 'nothing was published')
        build_id = content.rebuild(site)
        remove_unused_uploads(site)
        for f in iter_files(repo / config.VIDEOS) + iter_files(repo / config.UPLOADS):
            if f.stat().st_size > 99 * 1024 * 1024:
                raise UserError('"%s" is %d MB, which is too big for GitHub (100 MB limit).' % (f.name, f.stat().st_size >> 20))

        git('add', '-A', '--', *existing_paths(site))
        private = [s for s in git('diff', '--cached', '--name-only').splitlines() if config.is_private(s)]
        if private:
            git('reset', '-q', '--', *private, check=False)
        staged = git('diff', '--cached', '--name-only').splitlines()
        if any(config.is_private(s) for s in staged):
            raise UserError('A file that must never be published was about to be included, so publishing stopped.')
        if staged:
            message = 'Update website'
            if note.strip():
                message += '\n\n' + note.strip()
            git('commit', '-q', '-m', message)

        # A repository that was just created on GitHub has no branch yet; the first push makes it.
        if git('ls-remote', '--heads', 'origin', branch, timeout=240, net=True):
            git('fetch', '-q', 'origin', branch, timeout=90, net=True)
            behind = int(git('rev-list', '--count', 'HEAD..' + upstream()) or 0) if has_commits() else 0
            if behind:
                r = run_git(['pull', '-q', '--rebase', '--autostash', 'origin', branch], cwd=repo, timeout=120, net=True)
                if r.returncode != 0:
                    git('rebase', '--abort', check=False)
                    raise UserError(friendly_git_error('conflict ' + r.stderr), r.stderr)
                build_id = content.rebuild()
                git('add', '--', 'index.html')
                if git('diff', '--cached', '--name-only'):
                    git('commit', '-q', '-m', 'Update website')
            ahead = int(git('rev-list', '--count', upstream() + '..HEAD') or 0)
        else:
            ahead = int(git('rev-list', '--count', 'HEAD', check=False) or 0)

        if not ahead:
            return {'published': False, 'message': 'Everything is already on the website.', 'build': None}
        git('push', '-q', '-u', 'origin', 'HEAD:' + branch, timeout=600, net=True)
        commit = git('rev-parse', '--short', 'HEAD')
        config.log('published', commit, build_id)
        return {'published': True, 'commit': commit, 'build': build_id}


def discard():
    """Put the editor's files back to the last published version."""
    with config.LOCK:
        content_rel = config.CONTENT.as_posix()
        if not git('ls-files', '--', content_rel, check=False) or not has_commits():
            raise UserError('Undo becomes available after your first Publish. Until then there is no '
                            'published version of the page text to go back to.')
        site = content.load_site()
        content.backup_current()
        editor_paths = [content_rel, 'index.html', config.UPLOADS.as_posix(), config.VIDEOS.as_posix(),
                        content.cv_file(site), 'assets/icon-48.png', 'assets/icon-180.png']
        tracked = [p for p in editor_paths if git('ls-files', '--', p, check=False)]
        git('checkout', '-q', 'HEAD', '--', *tracked)
        git('clean', '-fdq', '--', config.UPLOADS.as_posix(), config.VIDEOS.as_posix(), check=False)
        content.rebuild()


def live_check(build_id):
    """True once the public website serves the page that was just published."""
    base = (content.load_site().get('site_url') or '').rstrip('/')
    if not base.lower().startswith(('http://', 'https://')):
        return False
    url = base + '/?check=' + secrets.token_hex(4)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'Cache-Control': 'no-cache'}), timeout=15) as r:
            return ('<!-- build %s -->' % build_id) in r.read().decode('utf-8', 'replace')
    except Exception:
        return False
