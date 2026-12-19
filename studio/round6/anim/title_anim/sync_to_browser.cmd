@echo off
set PAGE=
if not "%~1"=="" set PAGE=--page "%~1"
"C:\Users\user\work\video-lab\.venv\Scripts\python.exe" -I "C:\Users\user\.cline\worktrees\3818f\video-lab\studio\tools\vector_bridge.py" sync "D:\video-studio-out\round6\anim\title_anim" %PAGE%
pause
