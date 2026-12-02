#!/usr/bin/env python3
"""
Universal Game Music Player
===========================
Standalone, game-agnostic music player that works on TOP of any game (no mod, no injection).
- Plays MP3s from LOCAL FOLDER 1 and LOCAL FOLDER 2
- Global keyboard hotkeys (GetAsyncKeyState) - works inside fullscreen games
- XBOX CONTROLLER support (XInput, pads 0-3)
- Always-on-top on-screen overlay showing current track + status
- Volume control
- Nothing game-specific; run it, launch your game, press a key/button.

SETUP:
  MUSIC_DIR  = local folder 1 (default: ./music)
  MUSIC_DIR2 = local folder 2 (default: ./music2)
  You can override via environment variables MUSIC_DIR / MUSIC_DIR2.

KEYBOARD:
  / or Ctrl+Shift+Space      Play/Pause
  Ctrl+Shift+Right or ]      Next
  Ctrl+Shift+Left  or [      Prev
  Ctrl+Shift+Down            Stop
  Ctrl+Alt+Up / Ctrl+Alt+Down  Volume +/-

XBOX (XInput):
  BACK                       Play/Pause
  LB+RB+A                    Play/Pause
  LB+RB+DpadRight            Next
  LB+RB+DpadLeft             Prev
  LB+RB+START                Stop
  LB+RB+X                    Play special song (SPECIAL.mp3 in folder 1, if present)
  LB+RB+Y                    Play LOCAL FOLDER 1      <- local music
  LB+RB+B                    Play LOCAL FOLDER 2      <- local folder 2
"""
import ctypes
import os
import time
import glob
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
MUSIC_DIR = os.environ.get("MUSIC_DIR", os.path.join(HERE, "music"))      # local folder 1
MUSIC_DIR2 = os.environ.get("MUSIC_DIR2", os.path.join(HERE, "music2"))   # local folder 2
LOG_FILE = os.path.join(HERE, "music-player.log")
SPECIAL_FILE = os.path.join(MUSIC_DIR, "SPECIAL.mp3")
SPECIAL_TITLE = "Special"

user32 = ctypes.windll.user32
winmm = ctypes.windll.winmm

# VK
VK_LCONTROL=0xA2; VK_RCONTROL=0xA3; VK_LSHIFT=0xA0; VK_RSHIFT=0xA1; VK_LALT=0xA4; VK_RALT=0xA5
VK_SPACE=0x20; VK_RIGHT=0x27; VK_LEFT=0x25; VK_DOWN=0x28; VK_UP=0x26
VK_OEM_2=0xBF; VK_OEM_4=0xDB; VK_OEM_6=0xDD

def key_down(vk): return (user32.GetAsyncKeyState(vk) & 0x8000) != 0

# XInput (Xbox controller)
xinput=None
for _d in ("xinput1_4.dll","xinput1_3.dll","xinput9_1_0.dll"):
    try: xinput=ctypes.windll.LoadLibrary(_d); break
    except OSError: xinput=None

XG_DPAD_LEFT=0x0004; XG_DPAD_RIGHT=0x0008; XG_BACK=0x0020; XG_START=0x0010
XG_LB=0x0100; XG_RB=0x0200; XG_A=0x1000; XG_B=0x2000; XG_X=0x4000; XG_Y=0x8000

class XINPUT_GAMEPAD(ctypes.Structure):
    _fields_=[("wButtons",ctypes.c_ushort),("bLeftTrigger",ctypes.c_ubyte),("bRightTrigger",ctypes.c_ubyte),
              ("sThumbLX",ctypes.c_short),("sThumbLY",ctypes.c_short),("sThumbRX",ctypes.c_short),("sThumbRY",ctypes.c_short)]
class XINPUT_STATE(ctypes.Structure):
    _fields_=[("dwPacketNumber",ctypes.c_ulong),("Gamepad",XINPUT_GAMEPAD)]

def any_controller():
    s=set()
    if not xinput: return s
    for i in range(4):
        st=XINPUT_STATE()
        try:
            if xinput.XInputGetState(i,ctypes.byref(st))!=0: continue
        except Exception: continue
        w=st.Gamepad.wButtons
        for name,bit in [("DPAD_LEFT",XG_DPAD_LEFT),("DPAD_RIGHT",XG_DPAD_RIGHT),("BACK",XG_BACK),("START",XG_START),
                         ("LB",XG_LB),("RB",XG_RB),("A",XG_A),("B",XG_B),("X",XG_X),("Y",XG_Y)]:
            if w&bit: s.add(name)
    return s

def log(m):
    print(m,flush=True)
    try:
        with open(LOG_FILE,"a",encoding="utf-8") as f: f.write(m+"\n")
    except Exception: pass

def mci(cmd):
    buf=ctypes.create_unicode_buffer(256); r=winmm.mciSendStringW(cmd,buf,256,0); return r,buf.value

def scan_dir(d): return glob.glob(os.path.join(d,"*.mp3"))
def scan_tracks(): return sorted(scan_dir(MUSIC_DIR)+scan_dir(MUSIC_DIR2))
def scan_folder1(): return sorted(scan_dir(MUSIC_DIR))
def scan_folder2(): return sorted(scan_dir(MUSIC_DIR2))

class Player:
    def __init__(self,on_update=None):
        self.tracks=scan_tracks(); self.current=0; self.playing=False; self.loaded=False; self.on_update=on_update; self.volume=max(0,min(1000,int(os.environ.get("MUSIC_VOLUME","350"))))

    def name(self,i): return os.path.basename(self.tracks[i]).replace(".mp3","")
    def _notify(self,status,title=None):
        if self.on_update:
            if title is None: title=self.name(self.current) if self.tracks and 0<=self.current<len(self.tracks) else ""
            self.on_update(status,title)
    def _apply_volume(self): mci("setaudio music volume to %d"%self.volume)
    def set_volume(self,v): self.volume=max(0,min(1000,int(v))); self._apply_volume(); log("volume=%d"%self.volume)
    def vol_up(self,s=100): self.set_volume(self.volume+s)
    def vol_down(self,s=100): self.set_volume(self.volume-s)

    def play(self,idx=None):
        if not self.tracks: log("No tracks"); self._notify("No tracks"); return
        if idx is None: idx=self.current
        if idx>=len(self.tracks): idx=0
        mci("close music"); r,_=mci('open "%s" type mpegvideo alias music'%self.tracks[idx])
        if r==0:
            mci("play music"); self._apply_volume(); self.current=idx; self.playing=True; self.loaded=True
            log("Now Playing: %s"%self.name(idx)); self._notify("Playing")
        else: log("Failed err=%d"%r); self.playing=False; self._notify("Error")

    def pause(self): mci("pause music"); self.playing=False; log("Paused"); self._notify("Paused")
    def resume(self):
        r,_=mci("resume music")
        if r!=0: self.play(self.current)
        else: self.playing=True; self._apply_volume()
        log("Resumed"); self._notify("Playing")
    def toggle(self):
        if self.playing: self.pause()
        else:
            if self.loaded: self.resume()
            else: self.play(self.current)
    def next(self):
        if self.tracks: self.play((self.current+1)%len(self.tracks))
    def prev(self):
        if self.tracks: self.play((self.current-1)%len(self.tracks) if self.current>0 else len(self.tracks)-1)

    def _play_from(self, files):
        if not files: return
        self.tracks=scan_tracks()
        target=os.path.dirname(files[0])
        for i,t in enumerate(self.tracks):
            if os.path.dirname(t)==target: self.play(i); return
        self.play(0)

    def play_local1(self):  # local folder 1
        f=scan_folder1(); self._play_from(f) if f else log("local folder 1 empty: "+MUSIC_DIR)
    def play_local2(self):  # local folder 2
        f=scan_folder2(); self._play_from(f) if f else log("local folder 2 empty: "+MUSIC_DIR2)

    def play_special(self):
        if os.path.exists(SPECIAL_FILE):
            mci("close music"); r,_=mci('open "%s" type mpegvideo alias music'%SPECIAL_FILE)
            if r==0: mci("play music"); self._apply_volume(); self.current=-1; self.playing=True; self.loaded=True; self._notify("Playing",SPECIAL_TITLE)
        else: log("no SPECIAL.mp3")

    def stop(self): mci("stop music"); mci("close music"); self.playing=False; self.loaded=False; log("Stopped"); self._notify("Stopped")

def main():
    for d in (MUSIC_DIR,MUSIC_DIR2): os.makedirs(d,exist_ok=True)
    try:
        with open(LOG_FILE,"w",encoding="utf-8") as f: f.write("")
    except Exception: pass

    ov={"status":"Ready","track":""}; root=None; label=None
    try:
        import tkinter as tk
        root=tk.Tk(); root.overrideredirect(True); root.attributes("-topmost",True); root.attributes("-alpha",0.85); root.configure(bg="black")
        w,h=520,60; sw=root.winfo_screenwidth(); root.geometry("%dx%d+%d+20"%(w,h,sw-w-20))
        label=tk.Label(root,text="Music ready",fg="white",bg="black",font=("Segoe UI",14,"bold"),anchor="w",justify="left",wraplength=500)
        label.pack(fill="both",expand=True,padx=10,pady=8)
    except Exception as e: log("overlay disabled: %s"%e); root=None; label=None

    def on_update(status,track): ov["status"]=status; ov["track"]=track
    def render():
        if label:
            st=ov["status"]; tr=ov["track"]; icon="||" if st=="Paused" else ("*" if st=="Playing" else "")
            try: label.config(text=((icon+" "+tr).strip() if tr else "Music %s"%st))
            except Exception: pass
        if root:
            try: root.after(200,render)
            except Exception: pass

    player=Player(on_update=on_update)
    log("Universal Music Player ready. tracks=%d folder1=%d folder2=%d XInput=%s"%(len(player.tracks),len(scan_folder1()),len(scan_folder2()),bool(xinput)))

    def input_loop():
        prev={k:False for k in ("play","next","prev","stop","special","local1","local2","volup","voldown")}
        while True:
            ctrl=key_down(VK_LCONTROL) or key_down(VK_RCONTROL); shift=key_down(VK_LSHIFT) or key_down(VK_RSHIFT); alt=key_down(VK_LALT) or key_down(VK_RALT); cs=ctrl and shift
            kb_play=key_down(VK_OEM_2) or (cs and key_down(VK_SPACE))
            kb_next=(cs and key_down(VK_RIGHT)) or key_down(VK_OEM_6); kb_prev=(cs and key_down(VK_LEFT)) or key_down(VK_OEM_4); kb_stop=cs and key_down(VK_DOWN)
            kb_volup=ctrl and alt and key_down(VK_UP); kb_voldown=ctrl and alt and key_down(VK_DOWN)

            pad=any_controller(); combo=("LB" in pad) and ("RB" in pad)
            pad_play=("BACK" in pad) or (combo and "A" in pad)
            pad_next=combo and "DPAD_RIGHT" in pad; pad_prev=combo and "DPAD_LEFT" in pad; pad_stop=combo and "START" in pad
            pad_special=combo and "X" in pad; pad_local1=combo and "Y" in pad; pad_local2=combo and "B" in pad

            play_key=kb_play or pad_play; next_key=kb_next or pad_next; prev_key=kb_prev or pad_prev; stop_key=kb_stop or pad_stop
            if play_key and not prev["play"]: player.toggle()
            if next_key and not prev["next"]: player.next()
            if prev_key and not prev["prev"]: player.prev()
            if stop_key and not prev["stop"]: player.stop()
            if pad_special and not prev["special"]: player.play_special()
            if pad_local1 and not prev["local1"]: player.play_local1()
            if pad_local2 and not prev["local2"]: player.play_local2()
            if kb_volup and not prev["volup"]: player.vol_up()
            if kb_voldown and not prev["voldown"]: player.vol_down()

            prev={"play":play_key,"next":next_key,"prev":prev_key,"stop":stop_key,"special":pad_special,"local1":pad_local1,"local2":pad_local2,"volup":kb_volup,"voldown":kb_voldown}
            time.sleep(0.03)

    threading.Thread(target=input_loop,daemon=True).start()
    if root: render(); root.mainloop()
    else:
        while True: time.sleep(1)

if __name__=="__main__": main()
