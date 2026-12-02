# NEXUS AUDIO

Standalone Windows game-agnostic music player. No game mod, no injection, no game files.

NEXUS AUDIO plays your own MP3s over fullscreen games with global hotkeys, XInput, an always-on-top overlay, local music folders, optional Spotify, saved profiles, safe atomic settings, diagnostics, and Recompia-style theme packs.

## Features

- **One-click launcher**: `Launch Music Player.vbs` / `Launch Music Player.cmd`, no terminal
- **`--play` shortcut**: `Launch Music Player --play.vbs`
- **Local MP3**: local folder 1 + local folder 2, `Play All`, `Play All in Folder`, `Play Special`, `SPECIAL.mp3`
- **Play gating**: Play waits until a music folder or special track is valid
- **Pause + Continue**, volume, next, previous, stop
- **Pause/resume state** saved to `state.json`
- **Global keyboard hotkeys**, no focus required
- **Xbox XInput**, pads 0-3, LB/RB, D-pad, triggers, right-stick support
- **Overlay**: always-on-top, `F5`, `overlay_toggle`, `hide_overlay`, `show_overlay`
- **Saved profiles**: `profiles.json`
- **Atomic writes + backups**: tmp + `os.replace`, `.bak`
- **Diagnostics**: `setup.log`, `music-player.log`, crash context, `state.json`, no silent exceptions
- **Update checks**: in-app `git pull --ff-only`, no GitHub browser
- **Recompia-style themes**: `theme.json`, `format=1`, `base`, `accent`, `_ThemeMixin`, `_apply_theme`, `_load_theme_packs`, `_apply_theme_by_name`, `_install_theme_pack`
- **Title bar color** follows active UI theme via Windows `DwmSetWindowAttribute`
- **Scrollable content** + stable header + `scrollregion`
- **Optional Spotify** via `spotify_bridge.py` (Spotify Premium, OAuth, active device)

## Requirements

- Windows 10/11 x64
- Python 3.11+
- Tkinter
- MP3 files

No Python packages. Uses standard library plus Windows `winmm`/MCI, `XInput`, `GetAsyncKeyState`, and `dwmapi`.

## Setup

```powershell
python -m pip install --upgrade pip
python -m py_compile configure.py universal-music-player.py spotify_bridge.py
```

Double-click `Launch Music Player.vbs` or `Launch Music Player.cmd`.

Put MP3s in `music/` or `music2/`, or choose folders in **Settings**. Optional `music/SPECIAL.mp3` or `SPECIAL.mp3` in local folder 1.

### One-click `--play`

Double-click `Launch Music Player --play.vbs` or run:

```powershell
pythonw.exe configure.py --play
```

Play starts only when setup is valid.

## Controls

### Keyboard

| Key | Action |
|---|---|
| `/` or `Ctrl+Shift+Space` | Play / Pause |
| `Ctrl+Shift+Right` or `]` | Next |
| `Ctrl+Shift+Left` or `[` | Previous |
| `Ctrl+Shift+Down` | Stop |
| `Ctrl+Alt+Up` / `Ctrl+Alt+Down` | Volume up / down |
| `F5` | Toggle overlay |
| `F1` | (reserved by OS; not bound) |

`overlay_toggle` in `[keyboard]` can rebind `F5`. `hide_overlay`, `show_overlay`, `toggle_overlay`, `overlay` commands supported.

### Xbox (XInput)

Default requires holding **LB+RB** unless `require_lb_rb=false`.

| Button | Action |
|---|---|
| BACK | Play / Pause |
| LB+RB+A | Play / Pause |
| LB+RB+D-pad Right | Next |
| LB+RB+D-pad Left | Previous |
| LB+RB+START | Stop |
| LB+RB+Y | Local folder 1 |
| LB+RB+B | Local folder 2 |
| LB+RB+X | Special track |

Launcher controller navigation: D-pad/left-stick, **A**, **B**, **LB/RB**, **LT/RT**, right-stick scroll. Game input is not blocked.

## Settings

`settings.toml` is preserved. `save_keys` and `save_settings` write atomically and keep `.bak`. `recent`, `recent.json`, `recently_played`, `state.json`, `profiles.json`, `cmd.txt`, `nexus.ico`, `nexus.png`, `Launch Music Player*`, and `NEXUS AUDIO.lnk` are not rewritten destructively.

## Themes

Themes folder: `themes/`. Add a folder or `.zip` with `theme.json`:

```json
{
  "format": 1,
  "name": "Example",
  "id": "example",
  "colors": {
    "base": "#12141A",
    "accent": "#1685FF",
    "card": "#1C2029",
    "text": "#F4F2FF",
    "line": "#2A3040"
  }
}
```

Current `#1685FF`, `#12141A`, `#1C2029`, `Segoe UI`. Theme packs may set `base`, `accent`, `card`, `card2`, `text`, `muted`, `line`, `accent2`, `ok`, `warn`, `danger`, and Recompia `color-*` tokens. Unsafe colors are ignored; unknown tokens are ignored. `_apply_theme_by_name`, `_add_theme_pack`, `_install_theme_pack`, `_open_theme_folder`, `_style` are available.

## Spotify

`spotify_bridge.py` uses Spotify PKCE OAuth. Requires Spotify Premium, Client ID, OAuth redirect `http://127.0.0.1:8888/callback`, and an active device. Tokens are stored in `spotify-tokens.toml`. No token is bundled.

## Diagnostics

- `setup.log`
- `music-player.log`
- `state.json`
- `recent.json`
- `profiles.json`
- `cmd.txt`
- `.bak` backups

Crash context is appended. No silent exceptions.

## Release

See `CHANGELOG.md`. Releases are tagged `vX.Y.Z` with `nexus-audio-vX.Y.Z-windows.zip`. No generated logs, `__pycache__`, temp backups, personal paths, user MP3s, or test theme packs.

## License

MIT. See `LICENSE`. No copyrighted audio or game files are included.
