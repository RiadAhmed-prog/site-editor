#!/bin/sh
# Opens the website editor in your web browser.
# If it is already running, this just opens the browser tab again.
cd "$(dirname "$0")" || exit 1

# Use a Python that has Pillow (needed for pictures): this folder's own .venv, the one named in
# SITE_EDITOR_PYTHON, or whichever installed Python already has it.
for py in "$SITE_EDITOR_PYTHON" .venv/bin/python python3 "$HOME/miniconda3/bin/python3" "$HOME/anaconda3/bin/python3" \
          /usr/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  [ -n "$py" ] || continue
  if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys, PIL; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
    exec "$py" editor.py "$@"
  fi
done

# None found: the first run makes a private Python environment in this folder.
PY=$(command -v python3 || command -v python) || {
  echo "Python 3 is not installed. Get it from https://www.python.org/downloads/ and run this again."
  exit 1
}
echo "First run: setting up the picture tools (this takes a minute)..."
if "$PY" -m venv .venv && .venv/bin/python -m pip install --quiet -r requirements.txt; then
  exec .venv/bin/python editor.py "$@"
fi
echo "The picture tools could not be installed automatically. The editor starts anyway;"
echo "pictures will work after you run:   $PY -m pip install -r requirements.txt"
exec "$PY" editor.py "$@"
