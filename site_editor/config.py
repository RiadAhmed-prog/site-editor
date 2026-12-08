"""Where things live, the per-user settings, and which website folder is connected.

Nothing personal is stored in the editor's own folder, so the folder can be shared on GitHub
as it is. Per-user data (which site is connected, the GitHub token, backups, the log) lives in
~/.local/share/site-editor, or in $SITE_EDITOR_HOME when that is set.
"""
import json
import os
import secrets
import threading
from datetime import datetime
from pathlib import Path

VERSION = '2.0'
APP_ID = 'site-editor'

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / 'static'
TEMPLATE = ROOT / 'template'

DATA_DIR = Path(os.environ.get('SITE_EDITOR_HOME') or Path.home() / '.local' / 'share' / 'site-editor')
BACKUPS = DATA_DIR / 'backups'
LOG = DATA_DIR / 'editor.log'
CONFIG_FILE = DATA_DIR / 'config.json'
SESSION_TOKEN_FILE = DATA_DIR / 'token'
GITHUB_TOKEN_FILE = DATA_DIR / 'github-token'
# New websites are downloaded here unless the person picks another folder.
SITES_DIR = Path(os.environ.get('SITE_EDITOR_SITES') or Path.home() / 'Websites')

# Paths inside the website folder.
CONTENT = Path('_content') / 'site.json'
UPLOADS = Path('assets') / 'uploads'
VIDEOS = Path('videos')

# Never shown in the preview and never published, wherever they are in the website folder.
PRIVATE_SUFFIXES = ('.db', '.sqlite', '.sqlite3', '.env', '.key', '.pem', '.tmp', '.log')
PUBLIC_DOTFILES = ('.nojekyll',)

GITHUB_SAFE_BYTES = 90 * 1024 * 1024  # GitHub refuses files over 100 MB

REPO = None            # Path of the connected website folder, or None before setup
BRANCH = 'main'        # the branch GitHub Pages publishes from
SESSION_TOKEN = None   # proves a request comes from the editor page; set in server.main()
LOCK = threading.RLock()


class UserError(Exception):
    """An error with a message meant for the person using the editor."""

    def __init__(self, message, details='', **extra):
        super().__init__(message)
        self.details = details
        self.extra = extra


def log(*parts):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(datetime.now().strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(str(p) for p in parts) + '\n')


def write_private(path, text):
    """Write a file only this user can read (tokens)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(text)


def is_private(rel):
    """True for files that must stay on this computer (hidden files, databases, keys)."""
    parts = Path(rel).parts
    if any(p.startswith('.') and p not in PUBLIC_DOTFILES for p in parts):
        return True
    return bool(parts) and parts[-1].lower().endswith(PRIVATE_SUFFIXES)


# ---------------------------------------------------------------- the connected website

def linked():
    return REPO is not None and (REPO / CONTENT).exists()


def repo():
    """The connected website folder. Raises a readable error before setup is done."""
    if not linked():
        raise UserError('No website is connected yet. Connect your GitHub repository first.', unlinked=True)
    return REPO


def load_config():
    try:
        with open(CONFIG_FILE, encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def use_repo(path, branch=None, remember=True):
    """Point the editor at a website folder, and remember it for next time."""
    global REPO, BRANCH
    REPO = Path(path).expanduser().resolve() if path else None
    BRANCH = branch or 'main'
    if remember:
        data = load_config()
        data.update({'repo': str(REPO) if REPO else '', 'branch': BRANCH})
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_FILE.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        tmp.replace(CONFIG_FILE)


def restore():
    """Load the website that was connected last time."""
    data = load_config()
    if data.get('repo'):
        use_repo(data['repo'], data.get('branch'), remember=False)


# ---------------------------------------------------------------- tokens

def load_session_token():
    """Kept in a private file so an open editor tab survives a restart of the program."""
    global SESSION_TOKEN
    try:
        token = SESSION_TOKEN_FILE.read_text().strip()
    except OSError:
        token = ''
    if len(token) < 32:
        token = secrets.token_urlsafe(32)
        write_private(SESSION_TOKEN_FILE, token)
    SESSION_TOKEN = token
    return token


def github_token():
    try:
        return GITHUB_TOKEN_FILE.read_text(encoding='utf-8').strip()
    except OSError:
        return ''


def save_github_token(token):
    token = (token or '').strip()
    if token:
        if any(c.isspace() for c in token) or len(token) < 20:
            raise UserError('That does not look like a GitHub access token. Copy the whole token (it usually '
                            'starts with "ghp_" or "github_pat_") and paste it again.')
        write_private(GITHUB_TOKEN_FILE, token + '\n')
    else:
        try:
            GITHUB_TOKEN_FILE.unlink()
        except OSError:
            pass
