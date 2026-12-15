@echo off
rem One-command preview of the hand animation: export from Blender, import in Godot, rebuild, bake the pages, render.
rem Double-click, or run from a terminal. Prints the path of the preview MP4 at the end.
cd /d "%~dp0..\.."
"C:\Users\user\work\video-lab\.venv\Scripts\python.exe" -I tools\anim_preview.py %*
pause
