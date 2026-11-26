@echo off
setlocal
cd /d "%~dp0"
title Vast - current local game
echo Starting the current game from this folder.
echo A new browser tab will open. Keep this window open while playing.
echo Close this window to stop this game.
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -B play.py --debug --port 0 --open-browser
) else (
    python -B play.py --debug --port 0 --open-browser
)
if errorlevel 1 pause
