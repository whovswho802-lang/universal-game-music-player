# Changelog

## v1.5.5

- Fix search bar placeholder mismatch and clearing.
- Search now filters Music Library, Local Music, Special Track, Dashboard, and Spotify playlists.
- Placeholder variants Search music, Search music., Search music… are ignored.

## v1.5.4

- Functional dashboard actions: Play, Pause, Continue, Play All, Play Special, Play Local 1/2, Refresh, Open Music, Themes, Settings, Game Controls, Spotify.
- No placeholder TODO/scaffold text.
- Fixed overlay_toggle key label.
- Fixed state.json atomic replace retry and read handling.

## v1.5.3

- Fix _ThemeMixin attachment order so App._style exists before App() when run with pythonw.exe configure.py or desktop wscript.exe.

## v1.5.2

- Log update check failures to setup.log.

## v1.5.1

- Remove unused generated icon sources, assets, gen_icon.py, configure-web.py, pp.ico, pp-icon.png, logo.png, source-image.png.
- Keep 
exus.ico, 
exus.png, required launchers, source, settings.toml, .gitignore, .gitattributes, LICENSE, README, CHANGELOG, CONTRIBUTING, SECURITY.

## v1.5.0

- Pause + Continue, pause/resume state
- Atomic `_atomic_write`, `_atomic_json`, `_atomic_copy`, `.bak` backups, tmp + `os.replace`
- `setup.log`, `music-player.log`, crash context, no silent exceptions
- Play gating, saved profiles, `--play`, update checks
- Overlay hide/show, `F5`, configured `overlay_toggle`
- Controller navigation: D-pad/left-stick, A/B, LB/RB, LT/RT, right-stick scroll, hints
- Scrollable content, stable header, `scrollregion`
- Recompia-style `_ThemeMixin`, theme packs `format=1`, `base`, `accent`, `_apply_theme`, `_load_theme_packs`, `_apply_theme_by_name`, `_install_theme_pack`, `_style`
- `#1685FF`, `#12141A`, `#1C2029`, `Segoe UI`
- Windows title bar color follows active UI theme
- `nexus.ico`, `nexus.png`, `Launch Music Player`, `Launch Music Player --play`
- `.gitignore`, `.gitattributes`, `LICENSE`, `CHANGELOG`, `CONTRIBUTING`, `SECURITY`

## v1.1.0

- Universal game-agnostic MP3 player
- Global hotkeys, XInput, overlay
- Local folder 1 + local folder 2
- Volume, special track
