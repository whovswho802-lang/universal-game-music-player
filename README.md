# Universal Game Music Player

A standalone, **game-agnostic** music player that plays on top of *any* game. No mods, no injection, no viper.exe, no game-specific setup.

- Plays MP3s from **local folder 1** and **local folder 2**
- **Global keyboard hotkeys** (work inside fullscreen games, no window focus needed)
- **Xbox controller support** (XInput, pads 0-3)
- **Always-on-top on-screen overlay** showing current track + status
- **Volume control**
- Runs as a separate process; launch your game, press a key/button

## Setup
```sh
python universal-music-player.py
```
Put MP3s in `music/` (local folder 1) and `music2/` (local folder 2), created automatically.

### Configure folders (optional)
```sh
# environment variables
MUSIC_DIR=C:\path\to\folder1 MUSIC_DIR2=C:\path\to\folder2 python universal-music-player.py
```

## Controls

### Keyboard
| Key | Action |
|---|---|
| `/` or Ctrl+Shift+Space | Play / Pause |
| Ctrl+Shift+Right or `]` | Next |
| Ctrl+Shift+Left or `[` | Previous |
| Ctrl+Shift+Down | Stop |
| Ctrl+Alt+Up / Ctrl+Alt+Down | Volume + / - |

### Xbox (XInput)
| Button | Action |
|---|---|
| BACK | Play / Pause |
| LB + RB + A | Play / Pause |
| LB + RB + D-pad Right | Next |
| LB + RB + D-pad Left | Previous |
| LB + RB + START | Stop |
| **LB + RB + Y** | Play **local folder 1** |
| **LB + RB + B** | Play **local folder 2** |
| LB + RB + X | Play special song (`music/SPECIAL.mp3`, if present) |

## Requirements
- Windows 10/11 x64
- Python 3.x
- MP3 files

## How it works
Polled global input + `GetAsyncKeyState`, Windows MCI (`winmm`) for MP3 playback, **XInput** for Xbox controllers, **tkinter** always-on-top overlay. No external dependencies. Game input isn't blocked (can't block a game's own controls from a separate process); use modifier combos to avoid conflicts.


## Support

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-whovswho80g-yellow?style=for-the-badge&logo=buymeacoffee&logoColor=white)](https://buymeacoffee.com/whovswho80g)

**Buy Me a Coffee:** https://buymeacoffee.com/whovswho80g

## License
MIT
### Configurable volume default
Set `MUSIC_VOLUME=0-1000` (default `350`, lower than max so not too loud). Adjust live with Ctrl+Alt+Up/Down (keyboard).

### Special song
Optional `music/SPECIAL.mp3` played with LB+RB+X. Not bundled (no copyrighted audio included). Add your own.

## Platform
**Windows 10/11 only.** Uses `winmm` (MCI), `XInput`, and `GetAsyncKeyState`. Not Linux/macOS.



## Community
Join our Discord: https://discord.gg/ZhF4tGt67x

