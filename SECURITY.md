# Security

- Never commit secrets, tokens, OAuth credentials, `spotify-tokens.toml`, `.env`, game files, personal paths, or generated logs.
- Spotify tokens are local only.
- Theme packs are parsed safely: colors are parsed to numbers; unknown tokens are ignored; zip extraction rejects unsafe paths.
- Use atomic writes and `.bak` for settings/shortcuts.
- Do not run untrusted theme packs with shell execution.
