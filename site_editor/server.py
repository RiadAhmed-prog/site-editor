"""The small web server the editor page talks to. It only listens on this computer (127.0.0.1)."""
import argparse
import json
import mimetypes
import os
import re
import secrets
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import config, content, gitops, link, media
from .config import UserError

LAST_SEEN = {'t': time.monotonic()}  # monotonic: time asleep (laptop lid closed) does not count
IDLE_EXIT_SECONDS = 30 * 60  # the open editor page checks in every minute

# Do not trust the operating system's table for these: on some Windows machines ".js" is listed as
# plain text, and browsers refuse to run JavaScript modules served that way.
CONTENT_TYPES = {'.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.html': 'text/html',
                 '.json': 'application/json', '.svg': 'image/svg+xml'}


class Handler(BaseHTTPRequestHandler):
    server_version = 'SiteEditor/' + config.VERSION

    def log_message(self, fmt, *args):
        pass

    # -- helpers
    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def fail(self, err):
        if isinstance(err, UserError):
            config.log('error:', err, err.details)
            body = dict(err.extra, error=str(err), details=err.details)
            self.send_json(body, 409 if err.extra.get('unlinked') else 400)
        else:
            config.log('crash:', repr(err))
            self.send_json({'error': 'Something went wrong inside the editor. Your last saved changes are safe.',
                            'details': repr(err)}, 500)

    def host_ok(self):
        host = (self.headers.get('Host') or '').split(':')[0]
        return host in ('127.0.0.1', 'localhost')

    def token_ok(self):
        return secrets.compare_digest(self.headers.get('X-Editor-Token', ''), config.SESSION_TOKEN)

    def read_json(self):
        n = int(self.headers.get('Content-Length') or 0)
        data = json.loads(self.rfile.read(n).decode('utf-8') or '{}')
        return data if isinstance(data, dict) else {}

    def send_file(self, path):
        size = path.stat().st_size
        ctype = CONTENT_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
        if ctype.startswith('text/') or ctype in ('application/javascript', 'application/json'):
            ctype += '; charset=utf-8'
        start, end = 0, size - 1
        m = re.match(r'bytes=(\d*)-(\d*)$', self.headers.get('Range') or '')
        if m and size:
            if m.group(1):
                start = int(m.group(1))
                end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else:
                start = max(0, size - int(m.group(2) or 0))
            if start > end:
                self.send_response(416)
                self.send_header('Content-Range', 'bytes */%d' % size)
                self.end_headers()
                return
            self.send_response(206)
            self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
        else:
            self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(end - start + 1 if size else 0))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        if self.command == 'HEAD' or not size:
            return
        with open(path, 'rb') as f:
            f.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = f.read(min(256 * 1024, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def send_page(self):
        page = (config.STATIC / 'editor.html').read_text(encoding='utf-8').replace('__TOKEN__', config.SESSION_TOKEN)
        body = page.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def send_site_file(self, rel):
        """The preview: files straight from the website folder, minus anything private."""
        if not config.linked():
            return self.send_error(404)
        repo = config.REPO
        f = (repo / (rel or 'index.html')).resolve()
        if f.is_dir():
            f = f / 'index.html'
        inside = f.relative_to(repo) if (repo == f or repo in f.parents) else None
        if inside is not None and f.is_file() and not config.is_private(inside):
            return self.send_file(f)
        return self.send_error(404)

    # -- routes
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.host_ok():
            return self.send_error(403)
        LAST_SEEN['t'] = time.monotonic()
        url = urlparse(self.path)
        path = unquote(url.path)
        try:
            if path in ('/', '/index.html'):
                return self.send_page()
            if path.startswith('/static/'):
                f = (config.STATIC / path[len('/static/'):]).resolve()
                if config.STATIC in f.parents and f.is_file():
                    return self.send_file(f)
                return self.send_error(404)
            if path == '/site' or path.startswith('/site/'):
                return self.send_site_file(path[len('/site/'):] if path.startswith('/site/') else '')
            if path == '/api/ping':
                return self.send_json({'app': config.APP_ID})
            if not path.startswith('/api/'):
                return self.send_error(404)
            if not self.token_ok():
                return self.send_error(403)
            if path == '/api/setup':
                return self.send_json(link.state())
            if path == '/api/content':
                return self.send_json({'site': content.load_for_editor(), 'status': gitops.status()})
            if path == '/api/status':
                return self.send_json(gitops.status())
            if path == '/api/live':
                bid = parse_qs(url.query).get('build', [''])[0]
                return self.send_json({'live': bool(bid) and gitops.live_check(bid)})
            if path == '/api/cv':
                return self.send_json(media.cv_info())
            return self.send_error(404)
        except Exception as err:
            self.fail(err)

    def do_POST(self):
        if not self.host_ok() or not self.token_ok():
            return self.send_error(403)
        LAST_SEEN['t'] = time.monotonic()
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == '/api/content':
                site = content.clean_site(self.read_json().get('site'))
                content.write_site(site)
                return self.send_json({'ok': True, 'site': site, 'status': gitops.status()})
            if url.path == '/api/upload':
                return self.send_json(self.handle_upload(q))
            if url.path == '/api/make-clip':
                body = self.read_json()
                return self.send_json(media.make_clip(body.get('video', ''), body.get('pub', 'paper'), body.get('start', 0)))
            if url.path == '/api/publish':
                return self.send_json(gitops.publish(str(self.read_json().get('note') or '')))
            if url.path == '/api/discard':
                gitops.discard()
                return self.send_json({'ok': True, 'site': content.load_site(), 'status': gitops.status()})
            if url.path == '/api/link':
                body = self.read_json()
                return self.send_json(link.connect(
                    str(body.get('repo') or ''), folder=str(body.get('folder') or ''), author=str(body.get('author') or ''),
                    email=str(body.get('email') or ''), token=str(body.get('token') or ''), replace=bool(body.get('replace'))))
            if url.path == '/api/github-token':
                config.save_github_token(str(self.read_json().get('token') or ''))
                return self.send_json(link.state())
            if url.path == '/api/check-connection':
                return self.send_json(link.check_connection())
            if url.path == '/api/quit':
                self.send_json({'ok': True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            return self.send_error(404)
        except Exception as err:
            self.fail(err)

    def handle_upload(self, q):
        config.repo()  # refuse early when no website is connected
        length = int(self.headers.get('Content-Length') or 0)
        if not length:
            raise UserError('The file was empty.')
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=config.DATA_DIR, suffix='-' + media.safe_slug(q.get('filename', 'upload')))
        try:
            with os.fdopen(fd, 'wb') as f:
                left = length
                while left > 0:
                    chunk = self.rfile.read(min(1024 * 1024, left))
                    if not chunk:
                        break
                    f.write(chunk)
                    left -= len(chunk)
            return media.save_upload(q.get('kind'), tmp, q)
        finally:
            try:
                Path(tmp).unlink()
            except OSError:
                pass   # a leftover temporary file must never turn a good upload into an error


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != 'nt'


def already_running(port):
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % port, timeout=2) as r:
            return json.load(r).get('app') == config.APP_ID
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser(description='Website editor for a personal GitHub Pages site')
    ap.add_argument('--repo', default=os.environ.get('SITE_REPO', ''),
                    help='use this website folder just for this run (normally the editor remembers the connected one)')
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args()

    config.load_session_token()
    if args.repo:
        folder = Path(args.repo).expanduser().resolve()
        if not (folder / config.CONTENT).exists():
            sys.exit('Cannot find %s. Is the website folder right?' % (folder / config.CONTENT))
        config.use_repo(folder, remember=False)
        config.BRANCH = gitops.current_branch() or 'main'
    else:
        config.restore()

    port = args.port
    if already_running(port):
        if not args.no_browser:
            webbrowser.open('http://127.0.0.1:%d/' % port)
        print('The editor is already running: http://127.0.0.1:%d/' % port)
        return
    for candidate in range(port, port + 20):
        try:
            server = Server(('127.0.0.1', candidate), Handler)
            break
        except OSError:
            continue
    else:
        sys.exit('No free port for the editor.')
    url = 'http://127.0.0.1:%d/' % server.server_address[1]
    config.log('started', url, 'repo', config.REPO)
    print('Website editor is running at %s  (close this window or press Ctrl+C to stop it)' % url, flush=True)
    if not config.linked():
        print('No website is connected yet: the page that opens will help you connect your GitHub repository.', flush=True)
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    def stop_when_idle():
        # Quietly stop about half an hour after the editor page was closed, but never mid-publish.
        while True:
            time.sleep(min(60, IDLE_EXIT_SECONDS / 3))
            if time.monotonic() - LAST_SEEN['t'] > IDLE_EXIT_SECONDS and config.LOCK.acquire(blocking=False):
                try:
                    config.log('stopping: editor page closed')
                    server.shutdown()
                finally:
                    config.LOCK.release()
                return
    threading.Thread(target=stop_when_idle, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    config.log('stopped')
