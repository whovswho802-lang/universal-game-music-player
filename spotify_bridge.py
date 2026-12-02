#!/usr/bin/env python3
"""
NEXUS AUDIO - Spotify bridge (scaffold, pure stdlib).
Spotify Web API OAuth 2.0 PKCE + playlist read + playback control.
NOTE: Requires your Spotify Client ID + open Spotify app + (for playback) Spotify Premium. Not tested without your data.
Usage: python spotify_bridge.py --client-id YOUR_CLIENT_ID
"""
import base64, hashlib, http.server, json, os, secrets, threading, urllib.parse, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
REDIRECT = "http://127.0.0.1:8888/callback"
TOKENS = os.path.join(HERE, "spotify-tokens.toml")
SCOPES = "user-read-playback-state user-modify-playback-state user-read-currently-playing playlist-read-private playlist-read-collaborative"

def _b64url(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def _post(url, data, token=None):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
    if token: req.add_header("Authorization", "Bearer " + token)
    return json.loads(urllib.request.urlopen(req).read())
def _get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    return json.loads(urllib.request.urlopen(req).read())
def _put(url, token, payload=b""):
    req = urllib.request.Request(url, data=payload, method="PUT", headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try: urllib.request.urlopen(req).read(); return True
    except Exception as e: print("spotify put err", e); return False

def load_tokens():
    try: return json.load(open(TOKENS))
    except Exception: return {}
def save_tokens(t):
    json.dump(t, open(TOKENS, "w")); os.replace(TOKENS + ".tmp", TOKENS) if os.path.exists(TOKENS + ".tmp") else None

def oauth(client_id):
    verifier = _b64url(secrets.token_bytes(32)); challenge = _b64url(hashlib.sha256(verifier.encode()).digest()); state = secrets.token_hex(8)
    auth = "https://accounts.spotify.com/authorize?" + urllib.parse.urlencode({
        "response_type":"code","client_id":client_id,"scope":SCOPES,"redirect_uri":REDIRECT,
        "state":state,"code_challenge_method":"S256","code_challenge":challenge})
    code_holder = {}
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def do_GET(self):
            q = urllib.parse.urlparse(self.path).query; params = urllib.parse.parse_qs(q)
            if params.get("state",[None])[0] != state:
                self.send_response(400); self.end_headers(); self.wfile.write(b"state mismatch"); return
            if "code" in params: code_holder["code"] = params["code"][0]
            self.send_response(200); self.end_headers(); self.wfile.write(b"Authorized! You can close this.")
    srv = http.server.HTTPServer(("127.0.0.1", 8888), H)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    webbrowser.open(auth)
    while "code" not in code_holder: threading.Event().wait(0.1)
    srv.server_close()
    tok = _post("https://accounts.spotify.com/api/token", {
        "grant_type":"authorization_code","code":code_holder["code"],"redirect_uri":REDIRECT,
        "client_id":client_id,"code_verifier":verifier})
    tok["client_id"] = client_id; save_tokens(tok); return tok

def access_token():
    t = load_tokens()
    if not t.get("access_token"): return None
    return t["access_token"]

def playlists(token):
    items = _get("https://api.spotify.com/v1/me/playlists?limit=50", token)
    return [(p["name"], p.get("tracks",{}).get("total"), p["uri"]) for p in items.get("items",[])]

def now_playing(token):
    try: return _get("https://api.spotify.com/v1/me/player/currently-playing", token)
    except Exception: return {}
def play(token): _put("https://api.spotify.com/v1/me/player/play", token)
def pause(token): _put("https://api.spotify.com/v1/me/player/pause", token)
def next_track(token): 
    try: urllib.request.urlopen(urllib.request.Request("https://api.spotify.com/v1/me/player/next", data=b"", method="POST", headers={"Authorization":"Bearer "+token})).read()
    except Exception: pass
def prev_track(token):
    try: urllib.request.urlopen(urllib.request.Request("https://api.spotify.com/v1/me/player/previous", data=b"", method="POST", headers={"Authorization":"Bearer "+token})).read()
    except Exception: pass
def set_volume(token, vol): _put("https://api.spotify.com/v1/me/player/volume?volume_percent=%d" % max(0,min(100,int(vol))), token)
def play_playlist(token, uri): _put("https://api.spotify.com/v1/me/player/play", token, json.dumps({"context_uri": uri}).encode())

def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--client-id"); args = ap.parse_args()
    t = load_tokens(); client_id = args.client_id or t.get("client_id")
    if not client_id:
        print("Need --client-id YOUR_SPOTIFY_CLIENT_ID (redirect http://127.0.0.1:8888/callback, Web API)"); return
    tok = oauth(client_id) if not access_token() else t
    access = tok.get("access_token") or access_token()
    print("Connected. Your playlists:")
    for name, count, uri in playlists(access): print(" - %s (%s tracks) %s" % (name, count, uri))

if __name__ == "__main__": main()