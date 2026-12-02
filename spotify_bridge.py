#!/usr/bin/env python3
"""Small stdlib Spotify Web API + OAuth PKCE bridge for NEXUS AUDIO."""

import base64
import hashlib
import json
import os
import secrets
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None

HERE = os.path.dirname(os.path.abspath(__file__))
TOKENS = os.path.join(HERE, "spotify-tokens.toml")
REDIRECT_URI = "http://127.0.0.1:8888/callback"
AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API = "https://api.spotify.com/v1"
SCOPES = "playlist-read-private playlist-read-collaborative user-read-playback-state user-modify-playback-state streaming user-read-currently-playing"

def _toml_string(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'

def _read_tokens():
    if tomllib and os.path.exists(TOKENS):
        try:
            with open(TOKENS, "rb") as f:
                return tomllib.load(f)
        except Exception:
            return {}
    return {}

def _write_tokens(data):
    keys = ["client_id", "access_token", "refresh_token", "expires_at", "scope", "token_type"]
    lines = []
    for key in keys:
        value = data.get(key, "")
        if value == "" or value is None:
            continue
        if key == "expires_at":
            lines.append("expires_at = %d" % int(value))
        else:
            lines.append("%s = %s" % (key, _toml_string(value)))
    tmp = TOKENS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, TOKENS)

def _post_form(url, fields):
    body = urllib.parse.urlencode(fields).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    try:
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=30) as r:
            return json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        raise RuntimeError("Spotify token request failed %s: %s" % (e.code, detail))

def _request(method, path, token, payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(API + path, data=data, method=method, headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=30) as r:
            raw = r.read().decode("utf-8")
            return json.loads(raw or "{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        raise RuntimeError("Spotify API %s failed %s: %s" % (method, e.code, detail))

def _get(path, token):
    return _request("GET", path, token)

def oauth(client_id):
    """Run local Spotify OAuth PKCE login; opens browser and saves tokens."""
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    state = secrets.token_urlsafe(16)
    params = {
        "response_type": "code",
        "client_id": client_id,
        "scope": SCOPES,
        "redirect_uri": REDIRECT_URI,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
        "state": state,
    }
    url = AUTH_URL + "?" + urllib.parse.urlencode(params)
    server = HTTPServer(("127.0.0.1", 8888), _CallbackHandler)
    server.code = None
    server.error = None
    server.state = state
    try:
        webbrowser.open(url)
        server.handle_request()
    finally:
        server.server_close()
    if server.error:
        raise RuntimeError(server.error)
    if not server.code:
        raise RuntimeError("no OAuth code received; check browser callback on " + REDIRECT_URI)
    token = _post_form(TOKEN_URL, {
        "grant_type": "authorization_code",
        "code": server.code,
        "redirect_uri": REDIRECT_URI,
        "client_id": client_id,
        "code_verifier": verifier,
    })
    saved = _read_tokens()
    saved.update({
        "client_id": client_id,
        "access_token": token.get("access_token", ""),
        "refresh_token": token.get("refresh_token", saved.get("refresh_token", "")),
        "expires_at": int(time.time()) + int(token.get("expires_in", 3600)),
        "scope": token.get("scope", SCOPES),
        "token_type": token.get("token_type", "Bearer"),
    })
    _write_tokens(saved)
    return saved["access_token"]

class _CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        if parsed.path != "/callback":
            self.send_response(404); self.end_headers(); return
        if query.get("state", [""])[0] != self.server.state:
            self.server.error = "OAuth state mismatch"
        elif query.get("error"):
            self.server.error = query["error"][0]
        else:
            self.server.code = query.get("code", [None])[0]
        body = b"Spotify connected. You can return to NEXUS AUDIO."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, fmt, *args):
        return

def access_token():
    data = _read_tokens()
    token = data.get("access_token", "")
    expires_at = int(data.get("expires_at", 0) or 0)
    if token and expires_at > int(time.time()) + 30:
        return token
    refresh = data.get("refresh_token", "")
    client_id = data.get("client_id", "")
    if not refresh or not client_id:
        return token
    refreshed = _post_form(TOKEN_URL, {"grant_type": "refresh_token", "refresh_token": refresh, "client_id": client_id})
    data.update({
        "access_token": refreshed.get("access_token", token),
        "refresh_token": refreshed.get("refresh_token", refresh),
        "expires_at": int(time.time()) + int(refreshed.get("expires_in", 3600)),
        "scope": refreshed.get("scope", data.get("scope", SCOPES)),
        "token_type": refreshed.get("token_type", data.get("token_type", "Bearer")),
    })
    _write_tokens(data)
    return data["access_token"]

def playlists(token):
    data = _get("/me/playlists?limit=50", token)
    out = []
    for p in data.get("items", []) or []:
        out.append((p.get("name", "Untitled"), (p.get("tracks") or {}).get("total", 0), p.get("uri", "")))
    return out

def play_playlist(token, uri):
    return _request("PUT", "/me/player/play", token, {"context_uri": uri})
