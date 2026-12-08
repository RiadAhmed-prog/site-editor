@echo off
rem Windows: puts a "Website Editor" shortcut on your desktop.
setlocal
powershell -NoProfile -Command "$s = (New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Website Editor.lnk'); $s.TargetPath = '%~dp0start-editor.bat'; $s.WorkingDirectory = '%~dp0'; $s.Description = 'Edit and publish your website'; $s.Save()"
if errorlevel 1 (
  echo The shortcut could not be made. You can still double-click start-editor.bat in this folder.
) else (
  echo Done: "Website Editor" is on your desktop.
)
pause
