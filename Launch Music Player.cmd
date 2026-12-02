@echo off
REM Universal Game Music Player - one click: start player + open config (2 in 1)
cd /d "%~dp0"
start "" python "universal-music-player.py"
start "" python "configure.py"
