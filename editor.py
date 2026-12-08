#!/usr/bin/env python3
"""Website editor for a personal GitHub Pages site.

Runs a small web app on this computer (http://127.0.0.1:8765). The page text lives in
_content/site.json inside your website folder; every save rebuilds index.html from it,
and "Publish" commits the website files and pushes them to GitHub.

Start it with start-editor.bat (Windows), start-editor.command (macOS) or ./start-editor.sh (Linux).
The first time, the page that opens helps you connect your GitHub repository.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from site_editor.server import main  # noqa: E402

if __name__ == '__main__':
    main()
