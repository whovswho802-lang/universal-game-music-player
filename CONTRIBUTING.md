# Contributing

Keep changes small and verified.

- Run `python -m py_compile configure.py universal-music-player.py spotify_bridge.py`.
- Test `_apply_theme`, `_load_theme_packs`, `_apply_theme_by_name`, `_add_theme_pack`, `_install_theme_pack`, `_style`.
- Do not commit `__pycache__`, `*.pyc`, `*.log`, `setup.log`, `music-player.log`, `state.json`, `recent.json`, `cmd.txt`, `*.bak`, `*.tmp`, `profiles.json`, generated temp packs, personal paths, user MP3s, or secrets.
- Preserve `settings.toml`, `state.json`, `recent`, `recent.json`, `nexus.ico`, `nexus.png`, `Launch Music Player*`.
- Write settings atomically: tmp + `os.replace` + `.bak`.
- No silent exceptions.
- No AI-generated prompt artifacts.
