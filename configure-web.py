#!/usr/bin/env python3
"""Universal Game Music Player - STREMIO-STYLE WEB CONFIG.
Serves a clean dark/purple web UI locally. Reads/writes settings.toml.
Run: python configure-web.py  -> opens http://127.0.0.1:8787
"""
import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "settings.toml")

DEFAULTS = {
    "music_dir": "", "music_dir2": "", "volume": 350, "overlay": True,
    "special_file": "", "startup": False,
    "keyboard": {
        "play_pause": ["/", "Ctrl+Shift+Space"], "next": ["Ctrl+Shift+Right", "]"],
        "prev": ["Ctrl+Shift+Left", "["], "stop": ["Ctrl+Shift+Down"],
        "volume_up": ["Ctrl+Alt+Up"], "volume_down": ["Ctrl+Alt+Down"],
        "play_local1": [], "play_local2": [], "special": [],
    },
    "xbox": {
        "require_lb_rb": True, "play_pause": ["BACK", "A"], "next": ["DPAD_RIGHT"],
        "prev": ["DPAD_LEFT"], "stop": ["START"], "play_local1": ["Y"],
        "play_local2": ["B"], "special": ["X"],
    },
}

def load():
    data = {**DEFAULTS, "keyboard": {**DEFAULTS["keyboard"]}, "xbox": {**DEFAULTS["xbox"]}}
    if tomllib and os.path.exists(SETTINGS):
        try:
            with open(SETTINGS, "rb") as f:
                disk = tomllib.load(f)
            for k, v in disk.items():
                if k in ("keyboard", "xbox") and isinstance(v, dict): data[k].update(v)
                else: data[k] = v
        except Exception as e: print("load error", e)
    return data

def save(data):
    def esc(s): return str(s).replace('"', "'")
    L = []
    L.append('music_dir = "%s"' % esc(data.get("music_dir", "")))
    L.append('music_dir2 = "%s"' % esc(data.get("music_dir2", "")))
    L.append('volume = %d' % int(data.get("volume", 350)))
    L.append('overlay = %s' % ("true" if data.get("overlay") else "false"))
    L.append('special_file = "%s"' % esc(data.get("special_file", "")))
    L.append('startup = %s' % ("true" if data.get("startup") else "false"))
    L.append("")
    kb = data.get("keyboard", {}); L.append("[keyboard]")
    for k in ["play_pause","next","prev","stop","volume_up","volume_down","play_local1","play_local2","special"]:
        L.append('%s = [%s]' % (k, ", ".join('"%s"' % esc(x) for x in kb.get(k, []))))
    L.append("")
    xb = data.get("xbox", {}); L.append("[xbox]")
    L.append("require_lb_rb = %s" % ("true" if xb.get("require_lb_rb", True) else "false"))
    for k in ["play_pause","next","prev","stop","play_local1","play_local2","special"]:
        L.append('%s = [%s]' % (k, ", ".join('"%s"' % esc(x) for x in xb.get(k, []))))
    with open(SETTINGS, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")

PAGE = """<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Universal Game Music Player - Configure</title>
<style>
:root{--bg:#0d0d12;--panel:#1a1a24;--panel2:#22222e;--fg:#f4f4f8;--muted:#9aa0b4;--accent:#7B5BF5;--accent2:#8a7bff;--line:#2a2a38;}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font-family:system-ui,Segoe UI,Roboto,Helvetica,Arial,sans-serif;}
.app{display:flex;min-height:100vh}.side{width:240px;background:var(--panel);border-right:1px solid var(--line);padding:20px;}
.side .brand{font-size:20px;font-weight:800;margin-bottom:18px}.side .brand span{color:var(--accent)}
.nav a{display:block;padding:10px 12px;border-radius:10px;color:var(--muted);text-decoration:none;margin-bottom:4px;font-weight:600}
.nav a.active,.nav a:hover{background:var(--panel2);color:var(--fg)}
.main{flex:1;padding:28px 34px}.h1{font-size:26px;font-weight:800;margin:0 0 4px}.sub{color:var(--muted);margin:0 0 22px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px;margin-bottom:16px}
.card h3{margin:0 0 14px;font-size:15px;color:var(--accent2);letter-spacing:.4px;text-transform:uppercase}
label{display:block;font-size:13px;color:var(--muted);margin:12px 0 6px}
input[type=text],input[type=number]{width:100%;background:var(--panel2);border:1px solid var(--line);border-radius:10px;color:var(--fg);padding:10px 12px;font-size:14px}
input:focus{outline:none;border-color:var(--accent)}
.row{display:flex;gap:8px}.row input{flex:1}
.btn{background:var(--accent);color:#fff;border:0;border-radius:10px;padding:10px 16px;font-weight:700;cursor:pointer;font-size:14px}
.btn:hover{background:var(--accent2)}.btn.ghost{background:var(--panel2);color:var(--fg);border:1px solid var(--line)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.switch{display:flex;align-items:center;gap:8px;margin:10px 0}.switch input{width:18px;height:18px}
.keys{display:grid;grid-template-columns:150px 1fr;gap:8px;align-items:center}.keys label{margin:0}
.save{margin-top:8px}.hint{color:var(--muted);font-size:12px;margin-top:4px}
@media(max-width:800px){.app{flex-direction:column}.side{width:100%}.grid2{grid-template-columns:1fr}}
</style></head>
<body><div class="app">
<aside class="side"><div class="brand">MUSIC <span>PLAYER</span></div>
<nav class="nav"><a class="active" href="#">Configure</a><a href="#keys">Keybindings</a><a href="#xbox">Xbox</a></nav>
<div class="hint" style="margin-top:18px">Stremio-style dark UI · Universal Game Music Player</div></aside>
<main class="main">
<div class="h1">Configure</div><div class="sub">Everything. Saved to settings.toml. Restart player to apply.</div>

<div class="card"><h3>Folders</h3><div class="grid2">
<div><label>Local folder 1</label><input id="music_dir" type="text"></div>
<div><label>Local folder 2</label><input id="music_dir2" type="text"></div>
</div><label>Special song file</label><input id="special_file" type="text"></div>

<div class="card"><h3>General</h3>
<label>Volume (0-1000)</label><input id="volume" type="number" min="0" max="1000">
<div class="switch"><input id="overlay" type="checkbox"><label style="margin:0">On-screen overlay</label></div>
<div class="switch"><input id="startup" type="checkbox"><label style="margin:0">Auto-start at Windows logon</label></div>
</div>

<div class="card" id="keys"><h3>Keyboard bindings</h3><div class="hint">Comma-separated. e.g. / , Ctrl+Shift+Space ; ] ; Ctrl+Alt+Up</div><div class="keys" id="kb"></div></div>

<div class="card" id="xbox"><h3>Xbox controller</h3>
<div class="switch"><input id="require_lb_rb" type="checkbox"><label style="margin:0">Require holding LB+RB + button</label></div>
<div class="hint">Buttons per action. e.g. BACK,A ; DPAD_RIGHT ; START ; Y ; B ; X</div><div class="keys" id="xb"></div></div>

<button class="btn save" onclick="save()">Save settings.toml</button>
<div id="msg" class="hint"></div>
</main></div>
<script>
const KB=["play_pause","next","prev","stop","volume_up","volume_down","play_local1","play_local2","special"];
const XB=["play_pause","next","prev","stop","play_local1","play_local2","special"];
function el(t,id){let d=document.createElement('div');d.innerHTML=t;return d.firstChild;}
async function load(){let s=await(await fetch('/api/settings')).json();
 music_dir.value=s.music_dir||'';music_dir2.value=s.music_dir2||'';special_file.value=s.special_file||'';
 volume.value=s.volume??350;overlay.checked=!!s.overlay;startup.checked=!!s.startup;
 kb.innerHTML='';for(const k of KB){kb.appendChild(el('<label>'+k+'</label>'));kb.appendChild(el('<input id="kb_'+k+'" type="text" value="'+((s.keyboard[k]||[]).join(', '))+'">'));}
 xb.innerHTML='';for(const k of XB){xb.appendChild(el('<label>'+k+'</label>'));xb.appendChild(el('<input id="xb_'+k+'" type="text" value="'+((s.xbox[k]||[]).join(', '))+'">'));}
 require_lb_rb.checked=!!(s.xbox.require_lb_rb);
}
async function save(){let s={music_dir:music_dir.value,music_dir2:music_dir2.value,volume:+volume.value,overlay:overlay.checked,special_file:special_file.value,startup:startup.checked,keyboard:{},xbox:{require_lb_rb:require_lb_rb.checked}};
 for(const k of KB)s.keyboard[k]=document.getElementById('kb_'+k).value.split(',').map(x=>x.trim()).filter(Boolean);
 for(const k of XB)s.xbox[k]=document.getElementById('xb_'+k).value.split(',').map(x=>x.trim()).filter(Boolean);
 await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(s)});
 msg.textContent='Saved! Restart player.';}
load();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, body, ctype="text/html", code=200):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/api/settings":
            self._send(json.dumps(load()), "application/json"); return
        self._send(PAGE)
    def do_POST(self):
        if self.path == "/api/settings":
            n = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(n) or b"{}")
                save(data); self._send(json.dumps({"ok": True}), "application/json"); return
            except Exception as e:
                self._send(json.dumps({"ok": False, "error": str(e)}), "application/json", 500); return
        self._send("not found", "text/plain", 404)

def main():
    port = 8787
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    url = "http://127.0.0.1:%d" % port
    print("Stremio-style web config at", url)
    threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    srv.serve_forever()

if __name__ == "__main__":
    main()
