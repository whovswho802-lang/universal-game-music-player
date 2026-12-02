#!/usr/bin/env python3
"""
Universal Game Music Player
Standalone, game-agnostic. Plays MP3s from local folder 1 + local folder 2.
Global keyboard + Xbox (XInput) + always-on-top overlay. No game mod.
READS settings.toml (see configure.py to edit visually) + env overrides.
"""
import ctypes
import os
import time
import glob
import threading

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "settings.toml")

# ---- defaults ----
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

def load_settings():
    data = {**DEFAULTS, "keyboard": {**DEFAULTS["keyboard"]}, "xbox": {**DEFAULTS["xbox"]}}
    if tomllib and os.path.exists(SETTINGS):
        try:
            with open(SETTINGS, "rb") as f:
                disk = tomllib.load(f)
            for k, v in disk.items():
                if k in ("keyboard", "xbox") and isinstance(v, dict):
                    data[k].update(v)
                else:
                    data[k] = v
        except Exception as e:
            print("settings load error", e)
    return data

SET = load_settings()

MUSIC_DIR = os.environ.get("MUSIC_DIR") or SET["music_dir"] or os.path.join(HERE, "music")
MUSIC_DIR2 = os.environ.get("MUSIC_DIR2") or SET["music_dir2"] or os.path.join(HERE, "music2")
LOG_FILE = os.path.join(HERE, "music-player.log")
STATE_FILE = os.path.join(HERE, "state.json")
CMD_FILE = os.path.join(HERE, "cmd.txt")
SPECIAL_FILE = SET["special_file"] or os.path.join(MUSIC_DIR, "SPECIAL.mp3")
SPECIAL_TITLE = "Special"
OVERLAY = bool(SET["overlay"])
try:
    BASE_VOLUME = max(0, min(1000, int(os.environ.get("MUSIC_VOLUME", SET["volume"]))))
except Exception:
    BASE_VOLUME = 350

user32 = ctypes.windll.user32
winmm = ctypes.windll.winmm

# ---- keyboard ----
VK = {
    "BACKSPACE":0x08,"TAB":0x09,"ENTER":0x0D,"RETURN":0x0D,"SHIFT":0x10,"CTRL":0x11,"CONTROL":0x11,"ALT":0x12,
    "PAUSE":0x13,"CAPSLOCK":0x14,"ESC":0x1B,"ESCAPE":0x1B,"SPACE":0x20,"PAGEUP":0x21,"PAGEDOWN":0x22,"END":0x23,"HOME":0x24,
    "LEFT":0x25,"UP":0x26,"RIGHT":0x27,"DOWN":0x28,"INSERT":0x2D,"DELETE":0x2E,
    "0":0x30,"1":0x31,"2":0x32,"3":0x33,"4":0x34,"5":0x35,"6":0x36,"7":0x37,"8":0x38,"9":0x39,
    "/":0xBF,"SLASH":0xBF,"OEM_2":0xBF,"[":0xDB,"OEM_4":0xDB,"]":0xDD,"OEM_6":0xDD,",":0xBC,"COMMA":0xBC,".":0xBE,"PERIOD":0xBE,"-":0xBD,"MINUS":0xBD,
    "F1":0x70,"F2":0x71,"F3":0x72,"F4":0x73,"F5":0x74,"F6":0x75,"F7":0x76,"F8":0x77,"F9":0x78,"F10":0x79,"F11":0x7A,"F12":0x7B,
    "LSHIFT":0xA0,"RSHIFT":0xA1,"LCTRL":0xA2,"RCTRL":0xA3,"LALT":0xA4,"RALT":0xA5,
}
for _ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    VK[_ch] = ord(_ch)

VK_LCONTROL=0xA2; VK_RCONTROL=0xA3; VK_LSHIFT=0xA0; VK_RSHIFT=0xA1; VK_LALT=0xA4; VK_RALT=0xA5; VK_F5=0x74

def key_down(vk): return (user32.GetAsyncKeyState(vk) & 0x8000) != 0

def parse_binding(s):
    """'Ctrl+Shift+Space' -> (need_ctrl, need_shift, need_alt, vk) or None"""
    s = s.strip()
    if not s: return None
    ctrl = shift = alt = False
    key = None
    for part in s.split("+"):
        p = part.strip().upper()
        if not p: continue
        if p in ("CTRL", "CONTROL", "LCTRL", "RCTRL"): ctrl = True
        elif p in ("SHIFT", "LSHIFT", "RSHIFT"): shift = True
        elif p in ("ALT", "LALT", "RALT"): alt = True
        else: key = p
    if key is None: return None
    # single char
    if len(key) == 1 and key.isalpha():
        vk = ord(key)
    else:
        vk = VK.get(key, VK.get(key.upper()))
    if vk is None: return None
    return (ctrl, shift, alt, vk)

def kb_pressed(bindings, ctrl, shift, alt):
    for b in bindings:
        pb = parse_binding(b)
        if pb is None: continue
        nc, ns, na, vk = pb
        if ctrl == nc and shift == ns and alt == na and key_down(vk):
            return True
    return False

# ---- XInput ----
xinput = None
for _d in ("xinput1_4.dll", "xinput1_3.dll", "xinput9_1_0.dll"):
    try: xinput = ctypes.windll.LoadLibrary(_d); break
    except OSError: xinput = None

XG = {"DPAD_UP":0x0001,"DPAD_DOWN":0x0002,"DPAD_LEFT":0x0004,"DPAD_RIGHT":0x0008,"START":0x0010,"BACK":0x0020,
      "LTHUMB":0x0040,"RTHUMB":0x0080,"LB":0x0100,"RB":0x0200,"A":0x1000,"B":0x2000,"X":0x4000,"Y":0x8000}

class XINPUT_GAMEPAD(ctypes.Structure):
    _fields_=[("wButtons",ctypes.c_ushort),("bLeftTrigger",ctypes.c_ubyte),("bRightTrigger",ctypes.c_ubyte),
              ("sThumbLX",ctypes.c_short),("sThumbLY",ctypes.c_short),("sThumbRX",ctypes.c_short),("sThumbRY",ctypes.c_short)]
class XINPUT_STATE(ctypes.Structure):
    _fields_=[("dwPacketNumber",ctypes.c_ulong),("Gamepad",XINPUT_GAMEPAD)]

def any_controller():
    s = set()
    if not xinput: return s
    for i in range(4):
        st = XINPUT_STATE()
        try:
            if xinput.XInputGetState(i, ctypes.byref(st)) != 0: continue
        except Exception: continue
        w = st.Gamepad.wButtons
        for name, bit in XG.items():
            if w & bit: s.add(name)
    return s

def pad_pressed(pad, names, require_lb_rb):
    if require_lb_rb and not (("LB" in pad) and ("RB" in pad)): return False
    for n in names:
        if n.upper() in pad: return True
    return False

def log(m):
    print(m, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f: f.write(m + "\n")
    except Exception: pass

def mci(cmd):
    buf = ctypes.create_unicode_buffer(256); r = winmm.mciSendStringW(cmd, buf, 256, 0); return r, buf.value

def scan_dir(d): return glob.glob(os.path.join(d, "*.mp3"))
def scan_tracks(): return sorted(scan_dir(MUSIC_DIR) + scan_dir(MUSIC_DIR2))
def scan_folder1(): return sorted(scan_dir(MUSIC_DIR))
def scan_folder2(): return sorted(scan_dir(MUSIC_DIR2))

class Player:
    def __init__(self, on_update=None):
        self.tracks = scan_tracks(); self.current = 0; self.playing = False; self.loaded = False; self.on_update = on_update; self.volume = BASE_VOLUME

    def name(self, i): return os.path.basename(self.tracks[i]).replace(".mp3", "")
    def _notify(self, status, title=None):
        self._write_state(status)
        if self.on_update:
            if title is None: title = self.name(self.current) if self.tracks and 0 <= self.current < len(self.tracks) else ""
            self.on_update(status, title)
    def _apply_volume(self): mci("setaudio music volume to %d" % self.volume)
    def set_volume(self, v): self.volume = max(0, min(1000, int(v))); self._apply_volume(); log("volume=%d" % self.volume)
    def vol_up(self, s=100): self.set_volume(self.volume + s)
    def vol_down(self, s=100): self.set_volume(self.volume - s)

    def play(self, idx=None):
        if not self.tracks: log("No tracks"); self._notify("No tracks"); return
        if idx is None: idx = self.current
        if idx >= len(self.tracks): idx = 0
        mci("close music"); r, _ = mci('open "%s" type mpegvideo alias music' % self.tracks[idx])
        if r == 0:
            mci("play music"); self._apply_volume(); self.current = idx; self.playing = True; self.loaded = True
            log("Now Playing: %s" % self.name(idx)); self._notify("Playing")
        else: log("Failed err=%d" % r); self.playing = False; self._notify("Error")
    def pause(self): mci("pause music"); self.playing = False; log("Paused"); self._notify("Paused")
    def resume(self):
        r, _ = mci("resume music")
        if r != 0: self.play(self.current)
        else: self.playing = True; self._apply_volume()
        log("Resumed"); self._notify("Playing")
    def toggle(self):
        if self.playing: self.pause()
        else:
            if self.loaded: self.resume()
            else: self.play(self.current)
    def next(self):
        if self.tracks: self.play((self.current + 1) % len(self.tracks))
    def prev(self):
        if self.tracks: self.play((self.current - 1) % len(self.tracks) if self.current > 0 else len(self.tracks) - 1)
    def _play_from(self, files):
        if not files: return
        self.tracks = scan_tracks(); target = os.path.dirname(files[0])
        for i, t in enumerate(self.tracks):
            if os.path.dirname(t) == target: self.play(i); return
        self.play(0)
    def play_local1(self): self._play_from(scan_folder1()) or log("local folder 1 empty: " + MUSIC_DIR)
    def play_local2(self): self._play_from(scan_folder2()) or log("local folder 2 empty: " + MUSIC_DIR2)
    def play_special(self):
        if os.path.exists(SPECIAL_FILE):
            mci("close music"); r, _ = mci('open "%s" type mpegvideo alias music' % SPECIAL_FILE)
            if r == 0: mci("play music"); self._apply_volume(); self.current = -1; self.playing = True; self.loaded = True; self._notify("Playing", SPECIAL_TITLE)
        else: log("no special file: " + SPECIAL_FILE)


    def _write_state(self, status):
        try:
            import json
            st = {"track": (self.name(self.current) if self.tracks and 0 <= self.current < len(self.tracks) else ""),
                  "status": status, "playing": self.playing, "volume": self.volume,
                  "source": (os.path.dirname(self.tracks[self.current]) if self.tracks and 0 <= self.current < len(self.tracks) else ""),
                  "file": (self.tracks[self.current] if self.tracks and 0 <= self.current < len(self.tracks) else ""),
                  "tracks": len(self.tracks), "position_ms": 0, "duration_ms": 0}
            # MCI position/length (best-effort)
            try:
                _, pos = mci("status music position"); _, ln = mci("status music length")
                st["position_ms"] = int(pos) if pos.strip().isdigit() else 0
                st["duration_ms"] = int(ln) if ln.strip().isdigit() else 0
            except Exception: pass
            with open(STATE_FILE, "w", encoding="utf-8") as f: json.dump(st, f)
        except Exception: pass
    def stop(self): mci("stop music"); mci("close music"); self.playing = False; self.loaded = False; log("Stopped"); self._notify("Stopped")

def main():
    for d in (MUSIC_DIR, MUSIC_DIR2): os.makedirs(d, exist_ok=True)
    try:
        with open(LOG_FILE, "w", encoding="utf-8") as f: f.write("")
    except Exception: pass

    ov = {"status": "Ready", "track": ""}; root = None; label = None
    if OVERLAY:
        try:
            import tkinter as tk
            root = tk.Tk(); root.overrideredirect(True); root.attributes("-topmost", True); root.attributes("-alpha", 0.85); root.configure(bg="black")
            w, h = 520, 60; sw = root.winfo_screenwidth(); root.geometry("%dx%d+%d+20" % (w, h, sw - w - 20))
            label = tk.Label(root, text="Music ready", fg="white", bg="black", font=("Segoe UI", 14, "bold"), anchor="w", justify="left", wraplength=500)
            label.pack(fill="both", expand=True, padx=10, pady=8)
        except Exception as e: log("overlay disabled: %s" % e); root = None; label = None

    def on_update(status, track): ov["status"] = status; ov["track"] = track
    def toggle_overlay():
        if not root: return
        try:
            if root.winfo_viewable(): root.withdraw()
            else: root.deiconify(); root.attributes("-topmost", True)
        except Exception: pass
    def render():
        if label:
            st = ov["status"]; tr = ov["track"]; icon = "||" if st == "Paused" else ("*" if st == "Playing" else "")
            try: label.config(text=((icon + " " + tr).strip() if tr else "Music %s" % st))
            except Exception: pass
        if root:
            try: root.after(200, render)
            except Exception: pass

    kb = SET["keyboard"]; xb = SET["xbox"]; req = bool(xb.get("require_lb_rb", True))
    player = Player(on_update=on_update)
    log("Universal Music Player ready. tracks=%d f1=%d f2=%d XInput=%s volume=%d overlay=%s" % (
        len(player.tracks), len(scan_folder1()), len(scan_folder2()), bool(xinput), player.volume, OVERLAY))
    log("folder1=%s folder2=%s settings=%s" % (MUSIC_DIR, MUSIC_DIR2, os.path.exists(SETTINGS)))

    def input_loop():
        keys = ["play","next","prev","stop","local1","local2","special","volup","voldown","ovl"]
        prev = {k: False for k in keys}
        while True:
            ctrl = key_down(VK_LCONTROL) or key_down(VK_RCONTROL); shift = key_down(VK_LSHIFT) or key_down(VK_RSHIFT); alt = key_down(VK_LALT) or key_down(VK_RALT)
            pad = any_controller()

            kb_play = kb_pressed(kb.get("play_pause", []), ctrl, shift, alt)
            kb_next = kb_pressed(kb.get("next", []), ctrl, shift, alt)
            kb_prev = kb_pressed(kb.get("prev", []), ctrl, shift, alt)
            kb_stop = kb_pressed(kb.get("stop", []), ctrl, shift, alt)
            kb_l1 = kb_pressed(kb.get("play_local1", []), ctrl, shift, alt)
            kb_l2 = kb_pressed(kb.get("play_local2", []), ctrl, shift, alt)
            kb_special = kb_pressed(kb.get("special", []), ctrl, shift, alt)
            kb_volup = kb_pressed(kb.get("volume_up", []), ctrl, shift, alt)
            kb_voldown = kb_pressed(kb.get("volume_down", []), ctrl, shift, alt)
            kb_overlay_toggle = key_down(VK_F5)

            pad_play = pad_pressed(pad, xb.get("play_pause", []), req)
            pad_next = pad_pressed(pad, xb.get("next", []), req)
            pad_prev = pad_pressed(pad, xb.get("prev", []), req)
            pad_stop = pad_pressed(pad, xb.get("stop", []), req)
            pad_l1 = pad_pressed(pad, xb.get("play_local1", []), req)
            pad_l2 = pad_pressed(pad, xb.get("play_local2", []), req)
            pad_special = pad_pressed(pad, xb.get("special", []), req)

            play_key = kb_play or pad_play; next_key = kb_next or pad_next; prev_key = kb_prev or pad_prev; stop_key = kb_stop or pad_stop
            l1 = kb_l1 or pad_l1; l2 = kb_l2 or pad_l2; special_key = kb_special or pad_special

            if play_key and not prev["play"]: player.toggle()
            if next_key and not prev["next"]: player.next()
            if prev_key and not prev["prev"]: player.prev()
            if stop_key and not prev["stop"]: player.stop()
            if l1 and not prev["local1"]: player.play_local1()
            if l2 and not prev["local2"]: player.play_local2()
            if special_key and not prev["special"]: player.play_special()
            if kb_volup and not prev["volup"]: player.vol_up()
            if kb_voldown and not prev["voldown"]: player.vol_down()
            if kb_overlay_toggle and not prev["ovl"]: toggle_overlay()

            prev = {"play": play_key, "next": next_key, "prev": prev_key, "stop": stop_key, "local1": l1, "local2": l2, "special": special_key, "volup": kb_volup, "voldown": kb_voldown, "ovl": kb_overlay_toggle}

            # external command file (dashboard/UI -> player)
            try:
                if os.path.exists(CMD_FILE):
                    with open(CMD_FILE, encoding="utf-8") as _f: _cmd = _f.read().strip()
                    os.remove(CMD_FILE)
                    if _cmd == "play": player.play()
                    elif _cmd == "pause": player.pause()
                    elif _cmd == "toggle": player.toggle()
                    elif _cmd == "next": player.next()
                    elif _cmd == "prev": player.prev()
                    elif _cmd == "stop": player.stop()
                    elif _cmd == "local1": player.play_local1()
                    elif _cmd == "local2": player.play_local2()
                    elif _cmd == "special": player.play_special()
                    elif _cmd.startswith("vol "):
                        try: player.set_volume(int(_cmd[4:]))
                        except ValueError: pass
            except Exception: pass
            time.sleep(0.03)

    threading.Thread(target=input_loop, daemon=True).start()
    if root: render(); root.mainloop()
    else:
        while True: time.sleep(1)

if __name__ == "__main__":
    main()
