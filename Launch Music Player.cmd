@echo off
REM Universal Game Music Player - one click: start player + open config (2 in 1)
cd /d "%~dp0"
start "" "C:\Users\zorog\AppData\Local\Programs\Python\Python312\python.exe" "universal-music-player.py"
start "" "C:\Users\zorog\AppData\Local\Programs\Python\Python312\python.exe" "configure.py"
