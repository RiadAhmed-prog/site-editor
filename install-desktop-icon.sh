#!/bin/sh
# Linux: puts a "Website Editor" icon in the app menu and on the desktop.
HERE=$(cd "$(dirname "$0")" && pwd) || exit 1
ICON="$HERE/template/assets/icon-180.png"
ENTRY="[Desktop Entry]
Type=Application
Name=Website Editor
Comment=Edit and publish your website
Exec=\"$HERE/start-editor.sh\"
Icon=$ICON
Terminal=false
Categories=Office;
StartupNotify=false"

mkdir -p "$HOME/.local/share/applications"
for target in "$HOME/.local/share/applications/website-editor.desktop" "$HOME/Desktop/website-editor.desktop"; do
  [ -d "$(dirname "$target")" ] || continue
  printf '%s\n' "$ENTRY" > "$target"
  chmod +x "$target"
  echo "Wrote $target"
done
echo "Done. If the desktop icon shows a warning the first time, right-click it and choose \"Allow Launching\"."
