#!/usr/bin/env python3

"""

NEXUS AUDIO — Universal Game Music Player

Futuristic dark/violet PREMIUM GAMING CONTROL CENTER (Python + Tkinter, no extra deps).

Reads/writes settings.toml. Stays lightweight. (Tkinter can't do CSS blur/gradients/120ms easing; approximated.)

"""

import os

import sys

import shutil

import tkinter as tk
import threading
import importlib.util
import json
import re
import tempfile
import zipfile
import time
import ctypes

from tkinter import ttk, filedialog, messagebox



try:

    import tomllib

except ModuleNotFoundError:

    tomllib = None



HERE = os.path.dirname(os.path.abspath(__file__))

SETTINGS = os.path.join(HERE, "settings.toml")
SETUP_LOG = os.path.join(HERE, "setup.log")
MUSIC_LOG = os.path.join(HERE, "music-player.log")
CMD_FILE = os.path.join(HERE, "cmd.txt")
PROFILES = os.path.join(HERE, "profiles.json")


def _log_setup(msg):
    try:
        line = "%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
        with open(SETUP_LOG, "a", encoding="utf-8") as f: f.write(line)
    except Exception as e:
        print("setup.log write failed:", e)


def _backup(path):
    try:
        if os.path.exists(path):
            bak = path + ".bak"
            shutil.copy2(path, bak)
            return bak
    except Exception as e:
        _log_setup("backup failed %s: %s" % (path, e))
    return None


def _atomic_write(path, text):
    tmp = None
    try:
        _backup(path)
        directory = os.path.dirname(os.path.abspath(path)) or "."
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".nexus-", dir=directory)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        return True
    except Exception as e:
        if tmp:
            try: os.remove(tmp)
            except Exception: pass
        _log_setup("atomic write failed %s: %s" % (path, e))
        return False


def _atomic_json(path, data):
    return _atomic_write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def _atomic_copy(src, dst):
    tmp = None
    try:
        _backup(dst)
        directory = os.path.dirname(os.path.abspath(dst)) or "."
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".nexus-", dir=directory)
        os.close(fd)
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)
        return True
    except Exception as e:
        if tmp:
            try: os.remove(tmp)
            except Exception: pass
        _log_setup("atomic copy failed %s -> %s: %s" % (src, dst, e))
        return False

APP_ICO = os.path.join(HERE, "nexus.ico")

THEMES_DIR = os.path.join(HERE, "themes")

THEME_TOKENS = {"base","accent","background","bg","card","card2","surface","raised","text","fg","muted","line","accent2","hover","on-accent","ok","warn","danger","bad","color-bg","color-solid","color-solid-raised","color-text","color-text-2","color-accent","color-accent-hover","color-on-accent","color-ok","color-warn","color-danger","line-strong"}

BUILTIN_THEMES = [
    {"id":"nexus","name":"NEXUS Dark","colors":{"base":"#12141A","accent":"#1685FF","card":"#1C2029","card2":"#222835","text":"#F4F2FF","muted":"#A5A3B8","line":"#2A3040","accent2":"#4AA3FF","ok":"#22D3A6","warn":"#F5B94C","danger":"#F87171"}},
    {"id":"dusk","name":"Dusk","colors":{"base":"#11131C","accent":"#7C5CFF","card":"#1A1D2A","card2":"#222637","text":"#F4F2FF","muted":"#A5A3B8","line":"#2A3040","accent2":"#A78BFA","ok":"#22D3A6","warn":"#F5B94C","danger":"#F87171"}},
    {"id":"ocean","name":"Ocean","colors":{"base":"#071421","accent":"#1685FF","card":"#0E2030","card2":"#152B3F","text":"#F4F2FF","muted":"#A5A3B8","line":"#1D3850","accent2":"#4AA3FF","ok":"#22D3A6","warn":"#F5B94C","danger":"#F87171"}}
]



# ---- NEXUS AUDIO palette ----

BG="#12141A"; BG2="#181C24"; CARD="#1C2029"; CARD2="#222835"

ACCENT="#1685FF"; ACCENT2="#4AA3FF"; HILITE="#8CC7FF"; OK="#22D3A6"; WARN="#F5B94C"; BAD="#F87171"

FG="#F4F2FF"; MUTED="#A5A3B8"; DISABLED="#666579"; LINE="#2A3040"

FONT=("Segoe UI",11); FONT_SMALL=("Segoe UI",9); FONT_CARD=("Segoe UI",13,"bold"); FONT_TITLE=("Segoe UI",20,"bold")



DEFAULTS = {

    "music_dir":"", "music_dir2":"", "volume":350, "overlay":True, "special_file":"", "startup":False, "theme":"nexus",

    "keyboard":{"play_pause":["/","Ctrl+Shift+Space"],"next":["Ctrl+Shift+Right","]"],"prev":["Ctrl+Shift+Left","["],

        "stop":["Ctrl+Shift+Down"],"volume_up":["Ctrl+Alt+Up"],"volume_down":["Ctrl+Alt+Down"],"play_local1":[],"play_local2":[],"special":[],"overlay_toggle":["F5"]},

    "xbox":{"require_lb_rb":True,"play_pause":["BACK","A"],"next":["DPAD_RIGHT"],"prev":["DPAD_LEFT"],"stop":["START"],

        "play_local1":["Y"],"play_local2":["B"],"special":["X"]},

}

KB_KEYS=["play_pause","next","prev","stop","volume_up","volume_down","play_local1","play_local2","special","overlay_toggle"]

XB_KEYS=["play_pause","next","prev","stop","play_local1","play_local2","special"]



def load():

    d={**DEFAULTS,"keyboard":{**DEFAULTS["keyboard"]},"xbox":{**DEFAULTS["xbox"]}}

    if tomllib and os.path.exists(SETTINGS):

        try:

            disk=tomllib.load(open(SETTINGS,"rb"))

            for k,v in disk.items():

                if k in("keyboard","xbox") and isinstance(v,dict): d[k].update(v)

                else: d[k]=v

        except Exception as e: print("load error",e)

    return d



def save(data):

    def esc(s): return str(s).replace('"',"'")

    L=[]

    L.append('music_dir = "%s"'%esc(data.get("music_dir",""))); L.append('music_dir2 = "%s"'%esc(data.get("music_dir2","")))

    L.append('volume = %d'%int(data.get("volume",350))); L.append('overlay = %s'%("true" if data.get("overlay") else "false"))

    L.append('special_file = "%s"'%esc(data.get("special_file",""))); L.append('startup = %s'%("true" if data.get("startup") else "false")); L.append('theme = "%s"'%esc(data.get("theme","nexus"))); L.append("")

    kb=data["keyboard"]; L.append("[keyboard]")

    for k in KB_KEYS: L.append('%s = [%s]'%(k,", ".join('"%s"'%esc(x) for x in kb.get(k,[]))))

    L.append(""); xb=data["xbox"]; L.append("[xbox]"); L.append("require_lb_rb = %s"%("true" if xb.get("require_lb_rb",True) else "false"))

    for k in XB_KEYS: L.append('%s = [%s]'%(k,", ".join('"%s"'%esc(x) for x in xb.get(k,[]))))

    if not _atomic_write(SETTINGS, "\n".join(L)+"\n"): raise IOError("could not save %s" % SETTINGS)
    _log_setup("saved settings.toml (%d keys)" % len(L))







def send_cmd(cmd):

    try:

        if not _atomic_write(CMD_FILE, cmd): _log_setup("send_cmd failed: %s" % cmd); return False
        _log_setup("cmd -> %s" % cmd); return True

    except Exception as e: _log_setup("send_cmd error %s: %s" % (cmd, e)); return False



def read_state():

    try:

        import json

        with open(os.path.join(HERE,"state.json"),encoding="utf-8") as f: return json.load(f)

    except Exception as e: _log_setup("state.json read failed: %s" % e); return {}



def _fmt_ms(ms):

    s=max(0,int(ms))//1000; return "%d:%02d"%(s//60,s%60)

def mp3_count(d):

    try: return len([x for x in os.listdir(d) if x.lower().endswith(".mp3")])

    except Exception as e: _log_setup("MP3 scan failed %s: %s" % (d,e)); return 0



class RoundedButton(tk.Canvas):

    def __init__(self, master, text="", command=None, icon=None, active=False, **kwargs):

        self.command=command; self.active=active; self._hover=False

        self.bg_color=kwargs.pop("bg", BG2); self.fg_color=kwargs.pop("fg", MUTED)

        self.active_bg=kwargs.pop("activebackground", ACCENT); self.active_fg=kwargs.pop("activeforeground", FG)

        self.hover_bg=kwargs.pop("hoverbackground", CARD2); self.font=kwargs.pop("font", FONT_SMALL)

        self.radius=kwargs.pop("radius",12); self.text=text; self.icon=icon or ""

        kwargs.setdefault("height",36); kwargs.setdefault("width",160)

        super().__init__(master, highlightthickness=0, bd=0, relief="flat", bg=self.bg_color, cursor="hand2", **kwargs)

        self.bind("<Button-1>",lambda e:self.invoke()); self.bind("<Enter>",self._enter); self.bind("<Leave>",self._leave); self.bind("<Configure>",lambda e:self._draw())

        self._draw()



    def _format_text(self):

        return (self.icon + "  " + self.text).strip()



    def _rounded_rect(self,x1,y1,x2,y2,r,**kwargs):

        r=max(1,min(r,(x2-x1)/2,(y2-y1)/2))

        pts=[x1+r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y2-r,x2,y2,x2-r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y1+r,x1,y1]

        self.create_polygon(pts,smooth=True,**kwargs)



    def _draw(self):

        self.delete("all")

        w=max(80,self.winfo_width()); h=max(30,self.winfo_height())

        fill=self.active_bg if self.active else (self.hover_bg if self._hover else self.bg_color)

        fg=self.active_fg if self.active else self.fg_color

        outline=ACCENT if self.active else self.bg_color

        self._rounded_rect(1,1,w-1,h-1,self.radius,fill=fill,outline=outline,width=1)

        self.create_text(12,h//2,text=self._format_text(),fill=fg,font=self.font,anchor="w")



    def _enter(self,e=None): self._hover=True; self._draw()



    def _leave(self,e=None): self._hover=False; self._draw()



    def invoke(self):

        if self.command: self.command()



    def set_active(self,active): self.active=bool(active); self._draw()



    def config(self,**kwargs):

        if "command" in kwargs: self.command=kwargs.pop("command")

        if "active" in kwargs: self.active=bool(kwargs.pop("active"))

        if "text" in kwargs: self.text=kwargs.pop("text")

        if "icon" in kwargs: self.icon=kwargs.pop("icon") or ""

        if "bg" in kwargs: self.bg_color=kwargs.pop("bg")

        if "fg" in kwargs: self.fg_color=kwargs.pop("fg")

        if "activebackground" in kwargs: self.active_bg=kwargs.pop("activebackground")

        if "activeforeground" in kwargs: self.active_fg=kwargs.pop("activeforeground")

        if "font" in kwargs: self.font=kwargs.pop("font")

        if kwargs: super().config(**kwargs)

        self._draw()



    def cget(self,key):

        if key=="text": return self.text

        if key=="bg": return self.bg_color

        if key=="fg": return self.fg_color

        return super().cget(key)



class App(tk.Tk):

    def __init__(self):

        super().__init__()

        self.title("NEXUS AUDIO — Universal Game Music Player"); self.geometry("1240x800"); self.configure(bg=BG); self.minsize(980,640); self.overrideredirect(False)
        

        try:

            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NEXUSAUDIO.UniversalMusicPlayer")

        except Exception: pass

        if os.path.exists(APP_ICO):

            try: self.iconbitmap(APP_ICO)

            except Exception: pass

        try:

            _ico=tk.PhotoImage(file=os.path.join(HERE,"nexus.png"))

            self.iconphoto(True,_ico); self._icon_img=_ico

        except Exception: pass

        self.data=load(); self.page="dashboard"

        self.font=FONT

        self._style()

        self._build()

        self.protocol("WM_DELETE_WINDOW",self._on_close)



        self._start_embedded_player()



        self.show("dashboard")



        self._setup_controller()
        _log_setup("NEXUS AUDIO ready; controller + keyboard navigation enabled")



    def _start_embedded_player(self):



        path=os.path.join(HERE,"universal-music-player.py"); spec=importlib.util.spec_from_file_location("nexus_embedded_player",path); module=importlib.util.module_from_spec(spec); sys.modules[spec.name]=module; spec.loader.exec_module(module); self._player_module=module



        self._overlay_label=None; self._overlay=None; self._build_overlay()



        threading.Thread(target=module.main,kwargs={"overlay":False,"external_app":self,"external_overlay_label":self._overlay_label},daemon=True).start()





    def _build_overlay(self):



        try:

            if not self._player_module.OVERLAY: return



            self._overlay=tk.Toplevel(self); self._overlay.overrideredirect(True); self._overlay.attributes("-topmost",True); self._overlay.attributes("-alpha",0.85); self._overlay.configure(bg="black"); self._overlay.geometry("520x60+%d+20"%(self.winfo_screenwidth()-540)); self._overlay_label=tk.Label(self._overlay,text="Music ready",fg="white",bg="black",font=("Segoe UI",14,"bold"),anchor="w",justify="left",wraplength=500); self._overlay_label.pack(fill="both",expand=True,padx=10,pady=8)

        except Exception: self._overlay=None; self._overlay_label=None



    def _on_close(self):



        try: send_cmd("__quit__")

        except Exception: pass

        try:

            import ctypes; ctypes.windll.winmm.mciSendStringW("close music",None,0,0)

        except Exception: pass

        try: self.destroy()

        except Exception: pass

        os._exit(0)



def _parse_color(value):

    if not isinstance(value,str) or len(value)>40: return None

    s=value.strip(); m=re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})",s)

    if m:

        h=m.group(1); h="".join(c+c for c in h) if len(h)<=4 else h; return (int(h[0:2],16),int(h[2:4],16),int(h[4:6],16))

    m=re.fullmatch(r"rgba?\(\s*([\d.]+)\s*[, ]\s*([\d.]+)\s*[, ]\s*([\d.]+)(?:\s*[,/]\s*[\d.]+)?\s*\)",s,re.I)

    if m:

        try: return tuple(max(0,min(255,int(float(m.group(i))))) for i in (1,2,3))

        except Exception: return None

    return None



def _mix(c,to,t):

    return tuple(int(c[i]+(to[i]-c[i])*t) for i in range(3))



def _hex(c): return "#%02X%02X%02X"%(c[0],c[1],c[2])

class _ThemeMixin:





    def _apply_theme(self,name=None):



        global BG,BG2,CARD,CARD2,ACCENT,ACCENT2,HILITE,FG,MUTED,DISABLED,LINE,OK,WARN,BAD

        name=name or self.data.get("theme","nexus"); theme=self._find_theme(name); colors=theme.get("colors",{}) if theme else {}; defaults=BUILTIN_THEMES[0]["colors"]; c={**defaults,**colors}



        def color(*names,fallback=None):

            for n in names:

                if n in c and _parse_color(c[n]): return _parse_color(c[n])

            return _parse_color(fallback) if fallback else None



        base=color("base","background","bg","color-bg",fallback=defaults["base"]); card=color("card","surface","color-solid",fallback=defaults["card"]); raised=color("card2","raised","color-solid-raised",fallback=defaults["card2"]); accent=color("accent","color-accent",fallback=defaults["accent"]); accent2=color("accent2","hover","color-accent-hover",fallback=_mix(accent,(255,255,255),0.18)); text=color("text","fg","color-text",fallback=defaults["text"]); muted=color("muted","color-text-2",fallback=defaults["muted"]); line=color("line","line-strong",fallback=defaults["line"]); ok=color("ok","color-ok",fallback=defaults["ok"]); warn=color("warn","color-warn",fallback=defaults["warn"]); bad=color("danger","bad","color-danger",fallback=defaults["danger"])



        BG=_hex(base); BG2=_hex(_mix(base,(255,255,255),0.04)); CARD=_hex(card); CARD2=_hex(raised); ACCENT=_hex(accent); ACCENT2=_hex(accent2); HILITE=_hex(_mix(accent,(255,255,255),0.55)); FG=_hex(text); MUTED=_hex(muted); DISABLED=_hex(_mix(muted,(0,0,0),0.35)); LINE=_hex(line); OK=_hex(ok); WARN=_hex(warn); BAD=_hex(bad)



        try: self.configure(bg=BG)

        except Exception as e: _log_setup("theme configure failed: %s" % e)

        self._apply_titlebar_color(BG,FG,LINE)

        for w in (getattr(self,"side",None),getattr(self,"main",None),getattr(self,"content",None),getattr(self,"_cv",None)):

            try: w.configure(bg=BG2 if w is getattr(self,"side",None) else BG)

            except Exception: pass



    def _toggle_overlay(self,force=None):
        try:
            ov=getattr(self,"_overlay",None)
            if ov is None or not ov.winfo_exists(): return False
            if force is True:
                ov.deiconify(); visible=True
            elif force is False:
                ov.withdraw(); visible=False
            else:
                if ov.winfo_viewable(): ov.withdraw(); visible=False
                else: ov.deiconify(); visible=True
            ov.attributes("-topmost",visible)
            _log_setup("overlay %s" % ("shown" if visible else "hidden"))
            return visible
        except Exception as e:
            _log_setup("overlay toggle failed: %s" % e); return False


    def _apply_titlebar_color(self,color=None,text=None,border=None):
        try:
            self.update_idletasks()
            hwnd=ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
            dwm=ctypes.windll.dwmapi
            def colorref(c):
                r,g,b=_parse_color(c or BG) or (0x12,0x14,0x1A)
                return ctypes.c_uint(int(r)|(int(g)<<8)|(int(b)<<16))
            attrs=((34,border or LINE),(35,color or BG),(36,text or FG))
            for attr,c in attrs:
                value=colorref(c)
                dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd),ctypes.c_uint(attr),ctypes.byref(value),ctypes.c_uint(4))
        except Exception as e:
            _log_setup("title bar color failed: %s" % e)


    def _find_theme(self,name):



        for theme in self._load_theme_packs():

            if theme.get("id")==name or theme.get("name")==name: return theme

        return BUILTIN_THEMES[0]



    def _load_theme_packs(self):



        packs=[*BUILTIN_THEMES]

        os.makedirs(THEMES_DIR,exist_ok=True)

        for root,dirs,files in os.walk(THEMES_DIR):

            if "theme.json" in files:

                try:

                    with open(os.path.join(root,"theme.json"),encoding="utf-8") as f: data=json.load(f)

                    if data.get("format",1)!=1: continue

                    for theme in data.get("themes",[]):

                        if isinstance(theme,dict) and theme.get("id") and theme.get("name"): packs.append(theme)

                except Exception as e: _log_setup("theme pack load failed: %s" % e)



        return packs



    def _apply_theme_by_name(self,name):



        self.data["theme"]=name; save(self.data); self._apply_theme(name); self._style(); self.show(self.page)



    def _add_theme_pack(self):



        source=filedialog.askdirectory(title="Choose theme pack folder")

        if not source:

            z=filedialog.askopenfilename(title="Choose theme pack zip",filetypes=[("Theme packs","*.zip")])

            if not z: return

            with tempfile.TemporaryDirectory() as tmp:

                try:

                    with zipfile.ZipFile(z) as zf:

                        for member in zf.namelist():

                            if member.startswith("/") or ".." in member.replace("\\","/").split("/"): raise ValueError("unsafe zip path")

                        zf.extractall(tmp)

                    self._install_theme_pack(tmp)

                except Exception as e: messagebox.showwarning("Theme","Invalid theme pack: %s"%e); return

        else: self._install_theme_pack(source)

        self.show("themes")



    def _install_theme_pack(self,source):



        theme_json=os.path.join(source,"theme.json"); found=None

        if os.path.exists(theme_json): found=source

        else:

            for root,dirs,files in os.walk(source):

                if "theme.json" in files: found=root; break

        if not found: raise ValueError("no theme.json found")

        with open(os.path.join(found,"theme.json"),encoding="utf-8") as f: data=json.load(f)

        if data.get("format",1)!=1 or not isinstance(data.get("themes"),list): raise ValueError("format must be 1 with themes list")

        name=re.sub(r"[^A-Za-z0-9._ -]+","",str(data.get("name","theme"))).strip() or "theme"; dest=os.path.join(THEMES_DIR,name); os.makedirs(THEMES_DIR,exist_ok=True)

        if os.path.exists(dest): shutil.rmtree(dest)

        shutil.copytree(found,dest); messagebox.showinfo("Theme","Installed %s"%name)



    def _profile_snapshot(self,name):
        return {"id":name, "name":name, "created":int(time.time()), "data":dict(self.data)}


    def _load_profiles(self):
        try:
            if os.path.exists(PROFILES):
                data=json.load(open(PROFILES,encoding="utf-8"))
                return data if isinstance(data,list) else []
        except Exception as e: _log_setup("profiles load failed: %s" % e)
        return []


    def profile_save(self,name):
        name=(name or "Profile").strip() or "Profile"; profiles=[p for p in self._load_profiles() if p.get("id")!=name]; profiles.append(self._profile_snapshot(name))
        if not _atomic_json(PROFILES,profiles): raise IOError("could not save profile")
        _log_setup("profile saved: %s" % name); return True


    def profile_apply(self,name):
        for p in self._load_profiles():
            if p.get("id")==name or p.get("name")==name:
                data=p.get("data",{}); self.data.update(data); save(self.data); send_cmd("reload"); _log_setup("profile applied: %s" % name); return True
        _log_setup("profile not found: %s" % name); return False


    def _setup_valid(self):
        try:
            dirs = [self.data.get("music_dir",""), self.data.get("music_dir2","")]
            for d in dirs:
                if d and os.path.isdir(d):
                    if any(f.lower().endswith((".mp3",".wav",".ogg",".flac")) for f in os.listdir(d)): return True
            sp = self.data.get("special_file","") or (os.path.join(dirs[0],"SPECIAL.mp3") if dirs[0] else "")
            if sp and os.path.isfile(sp): return True
        except Exception as e: _log_setup("setup check failed: %s" % e)
        return False


    def _play(self):
        if not self._setup_valid():
            _log_setup("Play blocked: setup invalid")
            messagebox.showwarning("Play", "Add a music folder with audio (or SPECIAL.mp3) before Play.")
            return False
        if not send_cmd("play_all"): return False
        _log_setup("Play started")
        return True


    def _pause(self):
        _log_setup("Pause")
        return send_cmd("pause")


    def _continue(self):
        _log_setup("Continue")
        return send_cmd("resume")


    def _setup_controller(self):
        try:
            self.bind("<Key-Return>", lambda e: self._nav_activate())
            self.bind("<Escape>", lambda e: self._nav_back())
            self.bind("<Left>", lambda e: self._nav_move(-1))
            self.bind("<Right>", lambda e: self._nav_move(1))
            self.bind("<Up>", lambda e: self._nav_move(-1))
            self.bind("<Down>", lambda e: self._nav_move(1))
            self.bind("<Prior>", lambda e: self._scroll(-1))
            self.bind("<Next>", lambda e: self._scroll(1))
            self.bind("<F5>", lambda e: self._toggle_overlay())
            kb=self.data.get("keyboard",{}) if isinstance(self.data,dict) else {}
            for key in kb.get("overlay_toggle",[]) or []:
                seq=str(key).strip()
                if not seq: continue
                seq=seq.replace("Ctrl+","Control-").replace("Alt+","Alt-").replace("Shift+","Shift-").replace("Space","space")
                try: self.bind("<%s>"%seq,lambda e:self._toggle_overlay())
                except Exception as e: _log_setup("overlay keybind failed %s: %s"%(key,e))
        except Exception as e: _log_setup("controller keyboard bind failed: %s" % e)
        self._nav_index=0
        self._pad_prev=set()
        try:
            self._hints=tk.Label(self,text="Controller: D-pad/LS navigate · A activate · B back · LB/RB page · LT/RT scroll · right-stick scroll",bg=BG2,fg=MUTED,font=FONT_SMALL,anchor="w")
            self._hints.pack(fill="x",side="bottom")
        except Exception as e: _log_setup("controller hints failed: %s" % e)
        self._poll_controller()


    def _nav_buttons(self):
        try: return [b for b in self.nav_btns.values() if b.winfo_exists()]
        except Exception: return []


    def _nav_move(self,delta):
        buttons=self._nav_buttons(); 
        if not buttons: return
        self._nav_index=(getattr(self,"_nav_index",0)+delta)%len(buttons)
        try: buttons[self._nav_index].focus_set()
        except Exception: pass


    def _nav_activate(self):
        buttons=self._nav_buttons(); 
        if buttons:
            try: buttons[getattr(self,"_nav_index",0)].invoke()
            except Exception as e: _log_setup("nav activate failed: %s" % e)


    def _nav_back(self):
        try: self.show("dashboard")
        except Exception: pass


    def _scroll(self,amount):
        try: self._cv.yview_scroll(amount,"units")
        except Exception: pass


    def _poll_controller(self):
        try:
            xinput=ctypes.windll.xinput1_4.XInputGetState
        except Exception:
            try: xinput=ctypes.windll.xinput9_1_0.XInputGetState
            except Exception: xinput=None
        if xinput is not None:
            try:
                class _Pad(ctypes.Structure):
                    _fields_=[("wButtons",ctypes.c_ushort),("lt",ctypes.c_ubyte),("rt",ctypes.c_ubyte),("lx",ctypes.c_short),("ly",ctypes.c_short),("rx",ctypes.c_short),("ry",ctypes.c_short)]
                class _State(ctypes.Structure): _fields_=[("packet",ctypes.c_ulong),("gamepad",_Pad)]
                st=_State(); pad=None
                for i in range(4):
                    if xinput(i,ctypes.byref(st))==0: pad=st.gamepad; break
                if pad is not None:
                    pressed=set()
                    w=pad.wButtons
                    if (w&0x0001) or pad.ly>12000: pressed.add("up")
                    if (w&0x0002) or pad.ly < -12000: pressed.add("down")
                    if (w&0x0004) or pad.lx < -12000: pressed.add("left")
                    if (w&0x0008) or pad.lx>12000: pressed.add("right")
                    if w&0x1000: pressed.add("a")
                    if w&0x2000: pressed.add("b")
                    if w&0x0100: pressed.add("lb")
                    if w&0x0200: pressed.add("rb")
                    if pad.lt>30: pressed.add("lt")
                    if pad.rt>30: pressed.add("rt")
                    if pad.ry>12000: self._scroll(-1)
                    if pad.ry < -12000: self._scroll(1)
                    new=pressed-getattr(self,"_pad_prev",set())
                    if "up" in new or "left" in new: self._nav_move(-1)
                    if "down" in new or "right" in new: self._nav_move(1)
                    if "a" in new: self._nav_activate()
                    if "b" in new: self._nav_back()
                    if "lb" in new: self.show(self._adjacent_page(-1))
                    if "rb" in new: self.show(self._adjacent_page(1))
                    if "lt" in new: self._scroll(-3)
                    if "rt" in new: self._scroll(3)
                    self._pad_prev=pressed
            except Exception as e: _log_setup("controller poll failed: %s" % e)
        try: self.after(60,self._poll_controller)
        except Exception: pass


    def _adjacent_page(self,delta):
        pages=list(self.nav_btns.keys()); cur=getattr(self,"page","dashboard"); 
        try: i=pages.index(cur)
        except Exception: i=0
        return pages[(i+delta)%len(pages)]


    def _open_theme_folder(self):



        os.makedirs(THEMES_DIR,exist_ok=True); os.startfile(THEMES_DIR)



    def _style(self):

        s=ttk.Style(self)

        try: s.theme_use("clam")

        except Exception: pass

        s.configure(".",background=BG,foreground=FG,fieldbackground=CARD,font=FONT)

        s.configure("TCombobox",fieldbackground=CARD,background=CARD,foreground=FG,arrowcolor=MUTED,bordercolor=LINE)

        s.configure("TScale",background=ACCENT,troughcolor=CARD2,bordercolor=CARD2,lightcolor=ACCENT,darkcolor=ACCENT)



        s.configure("Horizontal.TScale",background=ACCENT,troughcolor=CARD2,bordercolor=CARD2,lightcolor=ACCENT,darkcolor=ACCENT)



        s.map("Horizontal.TScale",background=[("active",ACCENT2)],troughcolor=[("active",CARD2)])



        s.configure("TButton",background=CARD2,foreground=FG,bordercolor=LINE,focuscolor=ACCENT,relief="flat",padding=8,font=FONT_SMALL)



        s.map("TButton",background=[("active",ACCENT)],foreground=[("active",FG)])



        s.configure("TScrollbar",background=CARD2,troughcolor=BG,bordercolor=BG,arrowcolor=MUTED,relief="flat")



        s.configure("Treeview",background=CARD,fieldbackground=CARD,foreground=FG,bordercolor=LINE,rowheight=28,font=FONT)



        s.configure("Treeview.Heading",background=CARD2,foreground=ACCENT,font=FONT_SMALL,relief="flat")



        s.map("Treeview",background=[("selected",ACCENT)],foreground=[("selected",FG)])



        self._apply_theme()





    def check_update(self):
        # in-app update: git pull --ff-only, NO opening GitHub
        try:
            import subprocess
            if os.path.isdir(os.path.join(HERE,".git")):
                r=subprocess.run(["git","-C",HERE,"fetch","--quiet"],capture_output=True,text=True,timeout=30)
                r2=subprocess.run(["git","-C",HERE,"pull","--ff-only"],capture_output=True,text=True,timeout=30)
                msg=(r2.stdout+r2.stderr).strip() or "up to date"
                messagebox.showinfo("Update",msg)
                self._check_update_silent(); return
        except Exception as e:
            messagebox.showwarning("Update","In-app update failed: %s"%e); return
        messagebox.showwarning("Update","Not a git checkout; can't update in-app.")

    def _check_update_silent(self):
        # show Update button only if an update is available; hide otherwise. in-app only, no GitHub opened.
        available=False
        try:
            import subprocess
            if os.path.isdir(os.path.join(HERE,".git")):
                subprocess.run(["git","-C",HERE,"fetch","--quiet"],capture_output=True,timeout=20)
                r=subprocess.run(["git","-C",HERE,"rev-list","--count","HEAD..@{u}"],capture_output=True,text=True,timeout=20)
                out=(r.stdout or "").strip()
                available = out.isdigit() and int(out) > 0
        except Exception: available=False
        try:
            if available:
                self.update_btn.pack(fill="x",pady=(0,6),ipady=5); self._update_visible=True
            else:
                self.update_btn.pack_forget(); self._update_visible=False
        except Exception: pass

    def _custom_titlebar(self):
        bar=tk.Frame(self,bg=BG2,height=30); bar.place(relx=0,rely=0,relwidth=1); bar.pack_propagate(False)
        tk.Label(bar,text="  NEXUS AUDIO",bg=BG2,fg=FG,font=("Segoe UI",9,"bold")).pack(side="left",padx=6)
        # window controls
        def minimize(): self.iconify()
        def maximize():
            if self._maximized: self.geometry(self._restore); self._maximized=False
            else:
                self._restore=self.geometry(); self.geometry("%dx%d+0+0"%(self.winfo_screenwidth(),self.winfo_screenheight())); self._maximized=True
        def close(): self.destroy()
        self._maximized=False
        tk.Button(bar,text="X",bg=BG2,fg=FG,relief="flat",bd=0,width=5,command=close,cursor="hand2",activebackground="#e81123").pack(side="right")
        tk.Button(bar,text="\u25a1",bg=BG2,fg=FG,relief="flat",bd=0,width=5,command=maximize,cursor="hand2",activebackground=CARD2).pack(side="right")
        tk.Button(bar,text="\u2013",bg=BG2,fg=FG,relief="flat",bd=0,width=5,command=minimize,cursor="hand2",activebackground=CARD2).pack(side="right")
        # drag window
        def start_move(e): self._drag_x=e.x; self._drag_y=e.y
        def on_move(e): self.geometry("+%d+%d"%(self.winfo_x()+e.x-self._drag_x, self.winfo_y()+e.y-self._drag_y))
        bar.bind("<Button-1>",start_move); bar.bind("<B1-Motion>",on_move)
    def _build_old(self):

        # left sidebar

        self.side=tk.Frame(self,bg=BG2,width=210); self.side.pack(side="left",fill="y"); self.side.pack_propagate(False)

        # logo

        logo=tk.Frame(self.side,bg=BG2); logo.pack(fill="x",padx=14,pady=(16,10))

        tk.Label(logo,text="♪",bg=ACCENT,fg=FG,font=("Segoe UI",16,"bold"),width=3,height=1).pack(side="left")

        lt=tk.Frame(logo,bg=BG2); lt.pack(side="left",padx=8)

        tk.Label(lt,text="NEXUS",bg=BG2,fg=FG,font=("Segoe UI",12,"bold")).pack(anchor="w")

        tk.Label(lt,text="AUDIO",bg=BG2,fg=ACCENT2,font=("Segoe UI",9,"bold")).pack(anchor="w")

        tk.Label(self.side,text="UNIVERSAL MUSIC PLAYER",bg=BG2,fg=MUTED,font=("Segoe UI",8)).pack(anchor="w",padx=14,pady=(0,12))



        self.nav_btns={}

        items=[("dashboard","Dashboard"),("library","Music Library"),("local1","Local Music 01"),("local2","Local Music 02"),

               ("special","Special Track"),("spotify","Spotify"),("game","Game Controls"),("keys","Keyboard Shortcuts"),("settings","Settings"),("about","About")]

        for key,label in items:

            b=tk.Button(self.side,text="  "+label,anchor="w",bg=BG2,fg=MUTED,relief="flat",bd=0,font=("Segoe UI",11),

                        activebackground=CARD,activeforeground=FG,command=lambda k=key:self.show(k),cursor="hand2")

            b.pack(fill="x",padx=8,pady=2,ipady=7); self.nav_btns[key]=b



        # bottom

        bot=tk.Frame(self.side,bg=BG2); bot.pack(side="bottom",fill="x",padx=12,pady=12)

        # hidden Update button, shown only when an update is available, ABOVE donation
        self.update_btn=tk.Button(bot,text="Update available",bg=OK,fg="#090910",relief="flat",bd=0,font=("Segoe UI",9,"bold"),activebackground=ACCENT2,cursor="hand2",command=self.check_update)
        self._update_visible=False
        self.after(1500,self._check_update_silent)
        tk.Button(bot,text="Buy Me a Coffee",bg=ACCENT,fg=FG,relief="flat",bd=0,font=("Segoe UI",9,"bold"),

                  activebackground=ACCENT2,cursor="hand2",command=lambda:__import__("webbrowser").open("https://buymeacoffee.com/whovswho80g")).pack(fill="x",pady=(0,8),ipady=5)

        tk.Label(bot,text="NEXUS AUDIO  v1.5.3",bg=BG2,fg=DISABLED,font=("Segoe UI",8)).pack(anchor="w")

        tk.Label(bot,text="● System ready",bg=BG2,fg=OK,font=("Segoe UI",8)).pack(anchor="w",pady=(2,0))



        # main

        self.main=tk.Frame(self,bg=BG); self.main.pack(side="left",fill="both",expand=True)

        # top bar

        top=tk.Frame(self.main,bg=BG); top.pack(fill="x",padx=22,pady=(16,8))

        self.title_lbl=tk.Label(top,text="Dashboard",bg=BG,fg=FG,font=("Segoe UI",20,"bold")); self.title_lbl.pack(side="left")

        self.status=tk.Label(top,text="● Playing",bg=CARD,fg=OK,font=("Segoe UI",10,"bold"),padx=10,pady=4); self.status.pack(side="right")

        tk.Button(top,text="⚙ Settings",bg=CARD,fg=FG,relief="flat",bd=0,font=("Segoe UI",10),activebackground=CARD2,command=lambda:self.show("settings"),cursor="hand2").pack(side="right",padx=8)

        # search

        srch=tk.Frame(self.main,bg=BG); srch.pack(fill="x",padx=22,pady=(0,8))

        self.search=tk.Entry(srch,bg=CARD,fg=FG,insertbackground=ACCENT,relief="flat",font=("Segoe UI",11))

        self.search.pack(fill="x",ipady=8,padx=(0,0)); self.search.insert(0,"Search music…")

        self.search.bind("<FocusIn>",lambda e:(self.search.delete(0,tk.END) if self.search.get()=="Search music…" else None))

        # content

        self._cv=tk.Canvas(self.main,bg=BG,highlightthickness=0)
        self._sb=ttk.Scrollbar(self.main,orient="vertical",command=self._cv.yview); self._cv.configure(yscrollcommand=self._sb.set)
        self._sb.pack(side="right",fill="y"); self._cv.pack(fill="both",expand=True,padx=22,pady=(4,18))
        self.content=tk.Frame(self._cv,bg=BG); self._win=self._cv.create_window((0,0),window=self.content,anchor="nw")
        self.content.bind("<Configure>",lambda e:self._cv.configure(scrollregion=self._cv.bbox("all")))
        self._cv.bind("<Configure>",lambda e:self._cv.itemconfig(self._win,width=e.width))
        self._cv.bind_all("<MouseWheel>",lambda e:self._cv.yview_scroll(int(-1*(e.delta/120)),"units"))



    def _build(self):



        self.side=tk.Frame(self,bg=BG2,width=188); self.side.pack(side="left",fill="y"); self.side.pack_propagate(False)



        logo=tk.Frame(self.side,bg=BG2); logo.pack(fill="x",padx=14,pady=(16,12))



        tk.Label(logo,text="♪",bg=ACCENT,fg=FG,font=("Segoe UI",16,"bold"),width=3,height=1).pack(side="left")



        lt=tk.Frame(logo,bg=BG2); lt.pack(side="left",padx=8)



        tk.Label(lt,text="NEXUS",bg=BG2,fg=FG,font=("Segoe UI",12,"bold")).pack(anchor="w")



        tk.Label(lt,text="AUDIO",bg=BG2,fg=ACCENT2,font=FONT_SMALL).pack(anchor="w")



        tk.Label(self.side,text="UNIVERSAL MUSIC PLAYER",bg=BG2,fg=MUTED,font=("Segoe UI",8)).pack(anchor="w",padx=14,pady=(0,10))





        self.nav_btns={}



        items=[("dashboard","Dashboard","⌂"),("library","Music Library","♫"),("local1","Local Music 01","▦"),("local2","Local Music 02","▦"),

               ("special","Special Track","★"),("spotify","Spotify","♬"),("game","Game Controls","✦"),("keys","Keyboard Shortcuts","⌨"),("themes","Themes","◐"),("settings","Settings","⚙"),("about","About","ⓘ")]



        for key,label,icon in items:



            b=RoundedButton(self.side,text=label,icon=icon,command=lambda k=key:self.show(k),bg=BG2,fg=MUTED,activebackground=ACCENT,activeforeground=FG,font=FONT_SMALL,height=36,width=158)



            b.pack(fill="x",padx=10,pady=2); self.nav_btns[key]=b





        bot=tk.Frame(self.side,bg=BG2); bot.pack(side="bottom",fill="x",padx=10,pady=10)



        self.update_btn=tk.Button(bot,text="Update available",bg=OK,fg="#090910",relief="flat",bd=0,font=FONT_SMALL,activebackground=ACCENT2,cursor="hand2",command=self.check_update)



        self._update_visible=False



        self.after(1500,self._check_update_silent)



        tk.Button(bot,text="Buy Me a Coffee",bg=ACCENT,fg=FG,relief="flat",bd=0,font=FONT_SMALL,

                  activebackground=ACCENT2,cursor="hand2",command=lambda:__import__("webbrowser").open("https://buymeacoffee.com/whovswho80g")).pack(fill="x",pady=(0,8),ipady=5)



        tk.Label(bot,text="NEXUS AUDIO  v1.5.3",bg=BG2,fg=DISABLED,font=("Segoe UI",8)).pack(anchor="w")



        tk.Label(bot,text="● System ready",bg=BG2,fg=OK,font=("Segoe UI",8)).pack(anchor="w",pady=(2,0))







        self.main=tk.Frame(self,bg=BG); self.main.pack(side="left",fill="both",expand=True)



        top=tk.Frame(self.main,bg=BG); top.pack(fill="x",padx=18,pady=(14,8)); top.columnconfigure(1,weight=1)



        self.title_lbl=tk.Label(top,text="Dashboard",bg=BG,fg=FG,font=FONT_TITLE); self.title_lbl.grid(row=0,column=0,sticky="w",padx=(0,14))



        self.search_var=tk.StringVar(value="Search music…")



        self.search=tk.Entry(top,textvariable=self.search_var,bg=CARD,fg=FG,insertbackground=ACCENT,relief="flat",font=FONT,highlightthickness=1,highlightbackground=LINE,highlightcolor=ACCENT)



        self.search.grid(row=0,column=1,sticky="ew",ipady=8); self.search.bind("<FocusIn>",self._search_focus_in); self.search.bind("<FocusOut>",self._search_focus_out); self.search.bind("<KeyRelease>",self._search_changed); self.search_query=""



        settings_btn=tk.Button(top,text="⚙ Settings",bg=CARD,fg=FG,relief="flat",bd=0,font=FONT_SMALL,activebackground=CARD2,command=lambda:self.show("settings"),cursor="hand2",padx=12,pady=8)



        settings_btn.grid(row=0,column=2,sticky="e",padx=8)



        self.status=tk.Label(top,text="● Ready",bg=CARD,fg=OK,font=FONT_SMALL,padx=10,pady=8); self.status.grid(row=0,column=3,sticky="e")



        self._cv=tk.Canvas(self.main,bg=BG,highlightthickness=0)



        self._sb=ttk.Scrollbar(self.main,orient="vertical",command=self._cv.yview); self._cv.configure(yscrollcommand=self._sb.set)



        self._sb.pack(side="right",fill="y"); self._cv.pack(fill="both",expand=True,padx=18,pady=(4,18))



        self.content=tk.Frame(self._cv,bg=BG); self._win=self._cv.create_window((0,0),window=self.content,anchor="nw")



        self.content.bind("<Configure>",self._on_content_configure); self._cv.bind("<Configure>",self._on_canvas_configure); self._cv.bind_all("<MouseWheel>",self._on_mousewheel)





    def _search_focus_in(self,e=None):

        if self.search_var.get().strip() in ("Search music","Search music.","Search music…"): self.search_var.set("")





    def _search_focus_out(self,e=None):

        if not self.search_var.get().strip(): self.search_var.set("Search music"); self._search_changed()





    def _search_changed(self,e=None):

        q=self.search_var.get().strip(); self.search_query="" if q in ("Search music","Search music.","Search music…") else q

        if self.page in ("dashboard","library","local1","local2","special","spotify"): self.show(self.page)





    def _on_content_configure(self,e=None):

        self._cv.configure(scrollregion=self._cv.bbox("all")); self._set_scrollbar()





    def _on_canvas_configure(self,e=None):

        self._cv.itemconfig(self._win,width=e.width); self._set_scrollbar()





    def _set_scrollbar(self):

        bbox=self._cv.bbox("all") or (0,0,0,0)

        if bbox[3]-bbox[1] > self._cv.winfo_height()+1: self._sb.pack(side="right",fill="y")

        else: self._sb.pack_forget()





    def _on_mousewheel(self,e):

        if self._sb.winfo_ismapped(): self._cv.yview_scroll(int(-1*(e.delta/120)),"units"); return "break"





    def show(self,page):

        self.page=page

        for k,b in self.nav_btns.items():

            b.set_active(k==page)

        titles={"dashboard":"Dashboard","library":"Music Library","local1":"Local Music 01","local2":"Local Music 02","special":"Special Track","spotify":"Spotify",

                "game":"Game Controls","keys":"Keyboard Shortcuts","themes":"Themes","settings":"Settings","about":"About"}

        self.title_lbl.config(text=titles.get(page,page))

        for w in self.content.winfo_children(): w.destroy()

        {"dashboard":self.p_dashboard,"library":self.p_library,"local1":lambda:self.p_folder(1),"local2":lambda:self.p_folder(2),

         "special":self.p_special,"spotify":self.p_spotify,"game":self.p_game,"keys":self.p_keys,"themes":self.p_themes,"settings":self.p_settings,"about":self.p_about}.get(page,self.p_dashboard)()



    def card(self,parent,title=None):

        c=tk.Frame(parent,bg=CARD,highlightbackground=LINE,highlightthickness=1); c.pack(fill="both",expand=True,pady=8)

        if title: tk.Label(c,text=title.upper(),bg=CARD,fg=ACCENT2,font=FONT_SMALL).pack(anchor="w",padx=16,pady=(12,6))

        inner=tk.Frame(c,bg=CARD); inner.pack(fill="both",expand=True,padx=16,pady=(0,14)); return inner



    # ---- pages ----

    def _dashboard_old(self):

        wrap=tk.Frame(self.content,bg=BG); wrap.pack(fill="both",expand=True)

        wrap.columnconfigure(0,weight=3); wrap.columnconfigure(1,weight=2); wrap.rowconfigure(0,weight=1)

        left=tk.Frame(wrap,bg=BG); left.grid(row=0,column=0,sticky="nsew",padx=(0,10)); right=tk.Frame(wrap,bg=BG); right.grid(row=0,column=1,sticky="nsew")

        hero=self.card(left,"NOW PLAYING · NEXUS AUDIO ENGINE")

        self.live_track=tk.Label(hero,text="—",bg=CARD,fg=FG,font=("Segoe UI",22,"bold")); self.live_track.pack(anchor="w",pady=(4,0))

        self.live_status=tk.Label(hero,text="Universal Music Library",bg=CARD,fg=MUTED,font=("Segoe UI",11)); self.live_status.pack(anchor="w",pady=(2,8))

        self.bar=tk.Canvas(hero,height=6,bg=CARD2,highlightthickness=0); self.bar.pack(fill="x",pady=8); self.bar.create_rectangle(0,0,0,6,fill=ACCENT,outline="",tag="fill")

        self.live_times=tk.Frame(hero,bg=CARD); self.live_times.pack(fill="x")

        self.t_left=tk.Label(self.live_times,text="0:00",bg=CARD,fg=MUTED); self.t_left.pack(side="left"); self.t_right=tk.Label(self.live_times,text="0:00",bg=CARD,fg=MUTED); self.t_right.pack(side="right")

        ctl=tk.Frame(hero,bg=CARD); ctl.pack(pady=12)

        def b(text,cmd,big=False):

            return tk.Button(ctl,text=text,bg=ACCENT if big else CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",16 if big else 12,"bold"),

                             width=4 if big else 3,activebackground=ACCENT2,command=cmd,cursor="hand2")

        b("⏮",lambda:send_cmd("prev")).pack(side="left",padx=4)

        self.play_btn=b("⏯",lambda:send_cmd("toggle"),big=True); self.play_btn.pack(side="left",padx=4); b("Pause",lambda:self._pause()).pack(side="left",padx=4); b("Continue",lambda:self._continue()).pack(side="left",padx=4)

        b("⏭",lambda:send_cmd("next")).pack(side="left",padx=4); b("⏹",lambda:send_cmd("stop")).pack(side="left",padx=4)

        v=tk.Frame(hero,bg=CARD); v.pack(fill="x",pady=(6,0)); tk.Label(v,text="Volume",bg=CARD,fg=MUTED,font=("Segoe UI",10)).pack(side="left")

        self.vol=tk.DoubleVar(value=int(self.data.get("volume",350))/1000*100)

        self.vol_label=tk.Label(v,text="%d%%"%int(self.vol.get()),bg=CARD,fg=HILITE); self.vol_label.pack(side="right")

        def on_vol(val): 

            send_cmd("vol %d"%(int(float(val))/100*1000)); self.vol_label.config(text="%d%%"%int(float(val)))

        tk.Scale(v,from_=0,to=100,orient="horizontal",variable=self.vol,bg=CARD,fg=FG,troughcolor=CARD2,highlightthickness=0,bd=0,length=200,showvalue=False,sliderrelief="flat",command=on_vol).pack(side="left",padx=8,fill="x",expand=True)

        # control panel (live)

        r=self.card(right,"CONTROL PANEL"); self.cp={}

        for k in ["CURRENT SOURCE","MUSIC 01","MUSIC 02","SPECIAL TRACK","VOLUME","AUDIO STATUS","TRACKS"]:

            row=tk.Frame(r,bg=CARD); row.pack(fill="x",pady=4); tk.Label(row,text=k,bg=CARD,fg=MUTED,font=("Segoe UI",9)).pack(anchor="w")

            lbl=tk.Label(row,text="—",bg=CARD,fg=FG,font=("Segoe UI",11)); lbl.pack(anchor="w"); self.cp[k]=lbl

        self._dash_refresh()



    def p_dashboard(self):



        wrap=tk.Frame(self.content,bg=BG); wrap.pack(fill="both",expand=True)



        wrap.columnconfigure(0,weight=3); wrap.columnconfigure(1,weight=2); wrap.rowconfigure(0,weight=3); wrap.rowconfigure(1,weight=2)



        left=tk.Frame(wrap,bg=BG); left.grid(row=0,column=0,sticky="nsew",padx=(0,10)); right=tk.Frame(wrap,bg=BG); right.grid(row=0,column=1,sticky="nsew")



        hero=self.card(left,"NOW PLAYING · NEXUS AUDIO ENGINE"); hero.columnconfigure(1,weight=1)



        art_frame=tk.Frame(hero,bg=CARD2,width=176,height=176,highlightbackground=LINE,highlightthickness=1); art_frame.grid(row=0,column=0,rowspan=3,sticky="nw",padx=(0,16),pady=(2,10)); art_frame.pack_propagate(False)



        self.album_art=tk.Label(art_frame,text="♪",bg=CARD2,fg=ACCENT,font=("Segoe UI",64,"bold"),anchor="center"); self.album_art.pack(fill="both",expand=True); self._art_img=None



        info=tk.Frame(hero,bg=CARD); info.grid(row=0,column=1,sticky="nsew")



        self.live_track=tk.Label(info,text="—",bg=CARD,fg=FG,font=FONT_TITLE,wraplength=420,justify="left"); self.live_track.pack(anchor="w",pady=(4,0))



        self.live_status=tk.Label(info,text="Universal Music Library",bg=CARD,fg=MUTED,font=FONT,wraplength=420,justify="left"); self.live_status.pack(anchor="w",pady=(4,8))



        self.bar=tk.Canvas(hero,height=8,bg=CARD2,highlightthickness=0); self.bar.grid(row=1,column=1,sticky="ew",pady=8); self.bar.create_line(4,4,4,4,fill=ACCENT,width=8,capstyle=tk.ROUND,joinstyle=tk.ROUND,smooth=True,tags="fill")



        self.live_times=tk.Frame(hero,bg=CARD); self.live_times.grid(row=2,column=1,sticky="ew"); self.t_left=tk.Label(self.live_times,text="0:00",bg=CARD,fg=MUTED,font=FONT_SMALL); self.t_left.pack(side="left"); self.t_right=tk.Label(self.live_times,text="0:00",bg=CARD,fg=MUTED,font=FONT_SMALL); self.t_right.pack(side="right")



        ctl=tk.Frame(hero,bg=CARD); ctl.grid(row=3,column=0,columnspan=2,sticky="ew",pady=(12,4)); ctl.columnconfigure(0,weight=1); ctl.columnconfigure(4,weight=1)



        def b(text,cmd,big=False):



            return tk.Button(ctl,text=text,bg=ACCENT if big else CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",18 if big else 13,"bold"),

                             width=5 if big else 4,height=2,activebackground=ACCENT2,command=cmd,cursor="hand2")



        prev_btn=b("⏮",lambda:send_cmd("prev")); prev_btn.grid(row=0,column=1,padx=5)



        self.play_btn=b("⏯",lambda:send_cmd("toggle"),big=True); self.play_btn.grid(row=0,column=2,padx=5)



        next_btn=b("⏭",lambda:send_cmd("next")); next_btn.grid(row=0,column=3,padx=5); stop_btn=b("⏹",lambda:send_cmd("stop")); stop_btn.grid(row=0,column=4,padx=5,sticky="w")



        actions=tk.Frame(hero,bg=CARD); actions.grid(row=5,column=0,columnspan=2,sticky="ew",pady=(8,0))

        for text,cmd in [("Play",self._play),("Pause",self._pause),("Continue",self._continue),("Play All",self._play),("Play Special",lambda:send_cmd("special")),("Play Local 1",lambda:send_cmd("play_local1")),("Play Local 2",lambda:send_cmd("play_local2")),("Refresh",lambda:(send_cmd("reload"),send_cmd("refresh"))),("Open Music",lambda:self.show("local1")),("Themes",lambda:self.show("themes")),("Settings",lambda:self.show("settings")),("Game Controls",lambda:self.show("game")),("Spotify",lambda:self.show("spotify"))]:

            tk.Button(actions,text=text,bg=ACCENT if text in ("Play","Play All") else CARD2,fg=FG,relief="flat",bd=0,font=FONT_SMALL,activebackground=ACCENT2,command=cmd,cursor="hand2",padx=8,pady=4).pack(side="left",padx=3,pady=2)



        v=tk.Frame(hero,bg=CARD); v.grid(row=4,column=0,columnspan=2,sticky="ew",pady=(8,0)); tk.Label(v,text="Volume",bg=CARD,fg=MUTED,font=FONT_SMALL).pack(side="left")



        self.vol=tk.DoubleVar(value=int(self.data.get("volume",350))/1000*100); self.vol_label=tk.Label(v,text="%d%%"%int(self.vol.get()),bg=CARD,fg=HILITE,font=FONT_SMALL); self.vol_label.pack(side="right")



        def on_vol(val):

            v=int(float(val)); send_cmd("vol %d"%(v/100*1000)); self.vol_label.config(text="%d%%"%v)



        ttk.Scale(v,from_=0,to=100,orient="horizontal",variable=self.vol,style="Horizontal.TScale",length=200,command=on_vol).pack(side="left",padx=10,fill="x",expand=True)



        # compact control-panel status cards



        r=self.card(right,"CONTROL PANEL"); self.cp={}; r.columnconfigure(0,weight=1); r.columnconfigure(1,weight=1)



        keys=["CURRENT SOURCE","MUSIC 01","MUSIC 02","SPECIAL TRACK","VOLUME","AUDIO STATUS","TRACKS"]



        for i,k in enumerate(keys):



            cell=tk.Frame(r,bg=CARD2,highlightbackground=LINE,highlightthickness=1); cell.grid(row=i//2,column=i%2,sticky="nsew",padx=4,pady=4)



            tk.Label(cell,text="●",bg=CARD2,fg=ACCENT if k!="AUDIO STATUS" else OK,font=FONT_SMALL).pack(anchor="ne",padx=8,pady=(6,0))



            tk.Label(cell,text=k,bg=CARD2,fg=MUTED,font=("Segoe UI",8,"bold")).pack(anchor="w",padx=10,pady=(0,2))



            lbl=tk.Label(cell,text="—",bg=CARD2,fg=FG,font=FONT_SMALL,wraplength=150,justify="left"); lbl.pack(anchor="w",padx=10,pady=(0,8)); self.cp[k]=lbl





        # use available space: recently played, library, local music, special tracks



        extra=tk.Frame(wrap,bg=BG); extra.grid(row=1,column=0,columnspan=2,sticky="nsew",pady=(12,0)); extra.columnconfigure(0,weight=1); extra.columnconfigure(1,weight=1); extra.columnconfigure(2,weight=1); extra.columnconfigure(3,weight=1)



        self.recent_lbl=self._small_card(extra,0,"RECENTLY PLAYED","♫","No recent tracks yet")



        self.library_count=self._small_card(extra,1,"MUSIC LIBRARY","▦","0 tracks")



        self.local_count=self._small_card(extra,2,"LOCAL MUSIC","♪","Local 01 · Local 02")



        self.special_lbl=self._small_card(extra,3,"SPECIAL TRACKS","★","No special track")



        self._dash_refresh()





    def _small_card(self,parent,col,title,icon,value):



        c=tk.Frame(parent,bg=CARD,highlightbackground=LINE,highlightthickness=1); c.grid(row=0,column=col,sticky="nsew",padx=5,pady=4)



        tk.Label(c,text=icon,bg=CARD,fg=ACCENT,font=("Segoe UI",18,"bold")).pack(anchor="w",padx=14,pady=(12,4)); tk.Label(c,text=title,bg=CARD,fg=ACCENT2,font=FONT_SMALL).pack(anchor="w",padx=14)



        lbl=tk.Label(c,text=value,bg=CARD,fg=FG,font=FONT_SMALL,wraplength=180,justify="left"); lbl.pack(anchor="w",padx=14,pady=(4,12)); return lbl





    def _dash_refresh(self):



        try:



            st=read_state(); track=st.get("track","") or "No track"; status=st.get("status","Ready") or ("Playing" if st.get("playing") else "Ready")



            self.live_track.config(text=track); self.live_status.config(text="%s · %s"%(status, os.path.basename(st.get("source","")) or "Universal Music Library"),fg=OK if st.get("playing") else MUTED); self.play_btn.config(text="⏸" if st.get("playing") else "⏯")



            self.status.config(text="● Playing" if st.get("playing") else "● Ready",fg=OK if st.get("playing") else MUTED)



            pos=int(st.get("position_ms",0) or 0); dur=int(st.get("duration_ms",0) or 0); self.t_left.config(text=_fmt_ms(pos)); self.t_right.config(text=_fmt_ms(dur))



            w=self.bar.winfo_width(); frac=max(0.0,min(1.0,(pos/dur) if dur>0 else 0.0)); self.bar.coords("fill",4,4,max(4,int((w-4)*frac)),4); self.bar.itemconfig("fill",fill=ACCENT)



            self.cp["CURRENT SOURCE"].config(text=os.path.basename(st.get("source","")) or "—"); self.cp["MUSIC 01"].config(text=self.data.get("music_dir") or "./music"); self.cp["MUSIC 02"].config(text=self.data.get("music_dir2") or "./music2")



            self.cp["SPECIAL TRACK"].config(text="enabled" if st.get("track") else "—"); self.cp["VOLUME"].config(text="%d / 1000"%int(st.get("volume",350))); self.cp["AUDIO STATUS"].config(text="MCI %s · XInput ready"%("playing" if st.get("playing") else "ready")); self.cp["TRACKS"].config(text=str(st.get("tracks",0)))



            music_dir=self.data.get("music_dir") or os.path.join(HERE,"music"); music_dir2=self.data.get("music_dir2") or os.path.join(HERE,"music2"); count1=mp3_count(music_dir); count2=mp3_count(music_dir2)



            recent=st.get("recently_played") or st.get("recent") or []; recent_text=track if st.get("track") else "No recent tracks yet"



            if isinstance(recent,list) and recent:

                first=recent[0]; recent_text=first.get("track") or first.get("title") or first.get("name") or str(first) if isinstance(first,dict) else str(first)



            self.recent_lbl.config(text=recent_text); self.library_count.config(text="%d tracks"%(count1+count2)); self.local_count.config(text="Local 01 · %d    Local 02 · %d"%(count1,count2))



            sp=self.data.get("special_file") or st.get("special_file") or os.path.join(HERE,"music","SPECIAL.mp3"); self.special_lbl.config(text=os.path.basename(sp) if os.path.exists(sp) else "No special track"); self._set_album_art(st)



        except Exception as e: _log_setup("dashboard refresh failed: %s" % e)



        if self.page=="dashboard":



            try: self.after(250,self._dash_refresh)



            except Exception as e: _log_setup("dashboard schedule failed: %s" % e)





    def _set_album_art(self,st):



        path=st.get("artwork") or st.get("art_path") or st.get("album_art") or st.get("cover") or ""



        if path and os.path.exists(path) and path.lower().endswith((".png",".gif",".ppm",".pgm")):



            try:

                img=tk.PhotoImage(file=path); factor=max(1,max(img.width()//176,img.height()//176)); img=img.subsample(factor,factor); self._art_img=img; self.album_art.config(image=img,text=""); return

            except Exception as e: _log_setup("album art load failed: %s" % e)



        self._art_img=None; self.album_art.config(image="",text="♪")





    def _dash_refresh_old(self):

        try:

            st=read_state()

            track=st.get("track","") or "No track"

            status=st.get("status","Ready") or ("Playing" if st.get("playing") else "Ready")

            self.live_track.config(text=track)

            self.live_status.config(text="%s · %s"%(status, os.path.basename(st.get("source","")) or "Universal Music Library"), fg=OK if st.get("playing") else MUTED)

            self.play_btn.config(text="⏸" if st.get("playing") else "⏯")

            pos=int(st.get("position_ms",0) or 0); dur=int(st.get("duration_ms",0) or 0)

            self.t_left.config(text=_fmt_ms(pos)); self.t_right.config(text=_fmt_ms(dur))

            w=self.bar.winfo_width(); self.bar.coords("fill",0,0,int(w*(pos/dur)) if dur>0 else 0,6)

            self.cp["CURRENT SOURCE"].config(text=os.path.basename(st.get("source","")) or "—")

            self.cp["MUSIC 01"].config(text=self.data.get("music_dir") or "./music")

            self.cp["MUSIC 02"].config(text=self.data.get("music_dir2") or "./music2")

            self.cp["SPECIAL TRACK"].config(text="enabled" if st.get("track") else "—")

            self.cp["VOLUME"].config(text="%d / 1000"%int(st.get("volume",350)))

            self.cp["AUDIO STATUS"].config(text="MCI %s · XInput ready"%("playing" if st.get("playing") else "ready"))

            self.cp["TRACKS"].config(text=str(st.get("tracks",0)))

        except Exception: pass

        if self.page=="dashboard":

            try: self.after(250,self._dash_refresh)

            except Exception: pass



    def scan_mp3(self,d):

        try: return sorted(os.path.join(d,x) for x in os.listdir(d) if x.lower().endswith(".mp3") and os.path.isfile(os.path.join(d,x)))

        except Exception: return []





    def _matches(self,name):

        q=getattr(self,"search_query","").strip().lower(); return not q or q in name.lower()





    def p_library(self):

        self.p_folder(1); self.p_folder(2); self.p_special()



    def p_folder(self,n):



        d=self.data.get("music_dir" if n==1 else "music_dir2") or os.path.join(HERE,"music" if n==1 else "music2")



        c=self.card(self.content,"MUSIC 0%d · %s"%(n,"PRIMARY" if n==1 else "SECONDARY")); c.pack(fill="both",expand=True)



        tk.Label(c,text=d,bg=CARD,fg=MUTED,font=("Segoe UI",10),wraplength=700,justify="left").pack(anchor="w",pady=(2,8))



        bar=tk.Frame(c,bg=CARD); bar.pack(fill="x",pady=4)



        def browse():



            p=filedialog.askdirectory()



            if p:

                self.data["music_dir" if n==1 else "music_dir2"]=p; save(self.data); send_cmd("reload"); send_cmd("refresh"); self.show("local%d"%n)



        def add():



            os.makedirs(d,exist_ok=True); files=filedialog.askopenfilenames(filetypes=[("MP3","*.mp3")]); n2=0



            for f in files:



                if f.lower().endswith(".mp3"):

                    if _atomic_copy(f,os.path.join(d,os.path.basename(f))): n2+=1



            messagebox.showinfo("Add music","Copied %d MP3(s)"%n2); send_cmd("reload"); send_cmd("refresh"); self.show("local%d"%n)



        def refresh(): send_cmd("refresh"); self.show("local%d"%n)



        def play_all(): send_cmd("play_all_in_folder "+d)



        for txt,cmd in [("Browse",browse),("Add Music",add),("Scan / Refresh",refresh)]:



            tk.Button(bar,text=txt,bg=CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",10),activebackground=ACCENT,command=cmd,cursor="hand2",padx=10,pady=5).pack(side="left",padx=(0,6))



        tk.Button(bar,text="Play All",bg=ACCENT,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),command=play_all,cursor="hand2",padx=10,pady=5).pack(side="left",padx=(0,6))



        all_tracks=self.scan_mp3(d); tracks=[p for p in all_tracks if self._matches(os.path.basename(p))]; shown=tracks[:200]



        tk.Label(c,text="● Connected · %d MP3 tracks · showing %d%s"%(len(all_tracks),len(shown)," · filtered" if len(tracks)!=len(all_tracks) else ""),bg=CARD,fg=OK,font=("Segoe UI",10)).pack(anchor="w",pady=(8,0))



        if not shown: tk.Label(c,text="No MP3 tracks match. Add MP3s or clear search.",bg=CARD,fg=MUTED,font=("Segoe UI",10)).pack(anchor="w",pady=8)



        for path in shown:



            row=tk.Frame(c,bg=CARD2); row.pack(fill="x",pady=2); tk.Label(row,text=os.path.basename(path),bg=CARD2,fg=FG,font=("Segoe UI",10),anchor="w").pack(side="left",fill="x",expand=True,padx=8,pady=5)



            tk.Button(row,text="Play",bg=ACCENT,fg=FG,relief="flat",bd=0,command=lambda p=path:send_cmd("play_file "+p),cursor="hand2",padx=10,pady=4).pack(side="right",padx=6,pady=3)





    def _p_folder_old(self,n):

        d=self.data.get("music_dir" if n==1 else "music_dir2") or os.path.join(HERE,"music" if n==1 else "music2")

        c=self.card(self.content,"MUSIC 0%d · %s"%(n,"PRIMARY" if n==1 else "SECONDARY"))

        tk.Label(c,text=d,bg=CARD,fg=MUTED,font=("Segoe UI",10)).pack(anchor="w",pady=(2,8))

        bar=tk.Frame(c,bg=CARD); bar.pack(fill="x",pady=4)

        def browse():

            p=filedialog.askdirectory()

            if p: self.data["music_dir" if n==1 else "music_dir2"]=p; save(self.data); self.show("local%d"%n)

        def add():

            os.makedirs(d,exist_ok=True); files=filedialog.askopenfilenames(filetypes=[("MP3","*.mp3")]); n2=0

            for f in files:

                if f.lower().endswith(".mp3"): shutil.copy(f,os.path.join(d,os.path.basename(f))); n2+=1

            messagebox.showinfo("Add music","Copied %d MP3(s)"%n2); self.show("local%d"%n)

        for txt,cmd in [("Browse",browse),("Add Music",add),("Scan / Refresh",lambda:self.show("local%d"%n))]:

            tk.Button(bar,text=txt,bg=CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",10),activebackground=ACCENT,command=cmd,cursor="hand2",padx=10,pady=5).pack(side="left",padx=(0,6))

        tk.Button(bar,text="Play All",bg=ACCENT,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),command=lambda:send_cmd("play_all_in_folder "+d),cursor="hand2",padx=10,pady=5).pack(side="left",padx=(0,6))

        tk.Label(c,text="● Connected · %d MP3 tracks"%mp3_count(d),bg=CARD,fg=OK,font=("Segoe UI",10)).pack(anchor="w",pady=(8,0))



    def _p_special_old(self):

        c=self.card(self.content,"SPECIAL TRACK")

        sp=self.data.get("special_file") or os.path.join(HERE,"music","SPECIAL.mp3")

        c.config(highlightbackground=ACCENT,highlightthickness=1)

        tk.Label(c,text=sp,bg=CARD,fg=HILITE,font=("Segoe UI",11)).pack(anchor="w",pady=4)

        tk.Label(c,text="Status: %s"%("ready" if os.path.exists(sp) else "add a SPECIAL.mp3 or set a file"),bg=CARD,fg=OK if os.path.exists(sp) else MUTED,font=("Segoe UI",10)).pack(anchor="w")

        tk.Button(c,text="Browse",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda:self._pick_special(),cursor="hand2",padx=10,pady=5).pack(anchor="w",pady=8)

    def p_special(self):



        c=self.card(self.content,"SPECIAL TRACK"); sp=self.data.get("special_file") or os.path.join(HERE,"music","SPECIAL.mp3"); ready=os.path.exists(sp) and self._matches(os.path.basename(sp))



        c.config(highlightbackground=ACCENT,highlightthickness=1); tk.Label(c,text=sp,bg=CARD,fg=HILITE,font=("Segoe UI",11),wraplength=700,justify="left").pack(anchor="w",pady=4)



        tk.Label(c,text="Status: %s"%("ready" if ready else "add a SPECIAL.mp3 or set a file"),bg=CARD,fg=OK if ready else MUTED,font=("Segoe UI",10)).pack(anchor="w")



        bar=tk.Frame(c,bg=CARD); bar.pack(anchor="w",pady=8); tk.Button(bar,text="Browse",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda:self._pick_special(),cursor="hand2",padx=10,pady=5).pack(side="left",padx=(0,6)); tk.Button(bar,text="Play Special",bg=ACCENT,fg=FG,relief="flat",bd=0,command=lambda:send_cmd("special"),cursor="hand2",padx=10,pady=5).pack(side="left")





    def _pick_special(self):

        f=filedialog.askopenfilename(filetypes=[("MP3","*.mp3")])

        if f: self.data["special_file"]=f; save(self.data); send_cmd("reload"); send_cmd("refresh"); self.show("special")



    def p_spotify(self):

        c=self.card(self.content,"SPOTIFY")

        tk.Label(c,text="Connect Spotify to see playlists + control playback.",bg=CARD,fg=MUTED,font=("Segoe UI",10)).pack(anchor="w",pady=4)

        tk.Label(c,text="Requires: Spotify Client ID + OAuth + open Spotify app + active device.",bg=CARD,fg=MUTED,font=("Segoe UI",9)).pack(anchor="w")

        tk.Label(c,text="Playback control requires Spotify Premium. Listing playlists needs playlist-read scopes.",bg=CARD,fg=WARN,font=("Segoe UI",9)).pack(anchor="w",pady=(2,8))

        r=tk.Frame(c,bg=CARD); r.pack(fill="x",pady=4)

        tk.Label(r,text="Spotify Client ID",bg=CARD,fg=MUTED,width=16,anchor="w").pack(side="left")

        self.v_spotify_client=tk.StringVar(value=self._spotify_client()); tk.Entry(r,textvariable=self.v_spotify_client,bg=CARD2,fg=FG,insertbackground=ACCENT,relief="flat").pack(side="left",fill="x",expand=True)

        bar=tk.Frame(c,bg=CARD); bar.pack(fill="x",pady=8)

        tk.Button(bar,text="Connect Spotify",bg=ACCENT,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),command=self._spotify_connect,cursor="hand2",padx=12,pady=6).pack(side="left",padx=(0,6))

        tk.Button(bar,text="Refresh playlists",bg=CARD2,fg=FG,relief="flat",bd=0,command=self._spotify_playlists,cursor="hand2",padx=12,pady=6).pack(side="left")

        self.sp_list=tk.Frame(c,bg=CARD); self.sp_list.pack(fill="x",pady=8)

        tk.Label(c,text="Separate existing mod: gta6-spotify-radio-mod (VIper + viper.exe). Not merged into local playback.",bg=CARD,fg=DISABLED,font=("Segoe UI",8)).pack(anchor="w",pady=(8,0))



    def _spotify_client_old(self):

        try:

            import json

            return json.load(open(os.path.join(HERE,"spotify-tokens.toml"))).get("client_id","")

        except Exception:

            return ""



    def _spotify_client(self):



        try:



            import tomllib



            with open(os.path.join(HERE,"spotify-tokens.toml"),"rb") as f: data=tomllib.load(f)



            return data.get("client_id","")



        except Exception as e: _log_setup("spotify client id read failed: %s" % e); return ""





    def _spotify_connect(self):

        cid=self.v_spotify_client.get().strip()

        if not cid: messagebox.showwarning("Spotify","Enter your Spotify Client ID."); return

        try:

            import spotify_bridge

            spotify_bridge.oauth(cid)

            messagebox.showinfo("Spotify","Authorized! Check redirect. Refresh playlists.")

        except Exception as e:

            _log_setup("spotify connect failed: %s" % e); messagebox.showwarning("Spotify","Connect failed (need OAuth + app + network): %s"%e)

        self._spotify_playlists()



    def _spotify_playlists_old(self):

        for w in self.sp_list.winfo_children(): w.destroy()

        try:

            import spotify_bridge

            tok=spotify_bridge.access_token()

            if not tok: tk.Label(self.sp_list,text="Not connected.",bg=CARD,fg=MUTED).pack(anchor="w"); return

            pls=spotify_bridge.playlists(tok)

            for name,count,uri in pls:

                r=tk.Frame(self.sp_list,bg=CARD); r.pack(fill="x",pady=2)

                tk.Label(r,text="%s (%s)"%(name,count),bg=CARD,fg=FG).pack(side="left")

                tk.Button(r,text="Play",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda u=uri:spotify_bridge.play_playlist(tok,u),cursor="hand2").pack(side="right")

            if not pls: tk.Label(self.sp_list,text="No playlists.",bg=CARD,fg=MUTED).pack(anchor="w")

        except Exception as e:

            tk.Label(self.sp_list,text="Can't list playlists (Premium/OAuth/network): %s"%e,bg=CARD,fg=WARN,wraplength=500,justify="left").pack(anchor="w")

    def _spotify_playlists(self):



        for w in self.sp_list.winfo_children(): w.destroy()



        try:



            import spotify_bridge; tok=spotify_bridge.access_token()



            if not tok: tk.Label(self.sp_list,text="Not connected. Connect Spotify first.",bg=CARD,fg=MUTED).pack(anchor="w"); return



            pls=spotify_bridge.playlists(tok); q=getattr(self,"search_query","").lower()



            for name,count,uri in pls:



                if q and q not in name.lower(): continue



                r=tk.Frame(self.sp_list,bg=CARD2); r.pack(fill="x",pady=2); tk.Label(r,text="%s (%s)"%(name,count),bg=CARD2,fg=FG).pack(side="left",fill="x",expand=True,padx=8,pady=4); tk.Button(r,text="Play",bg=ACCENT,fg=FG,relief="flat",bd=0,command=lambda u=uri:self._spotify_play(u),cursor="hand2",padx=10,pady=4).pack(side="right",padx=6,pady=3)



            if not pls: tk.Label(self.sp_list,text="No playlists.",bg=CARD,fg=MUTED).pack(anchor="w")



        except Exception as e:



            _log_setup("spotify playlists failed: %s" % e); tk.Label(self.sp_list,text="Can't list playlists (OAuth/network/active device): %s"%e,bg=CARD,fg=WARN,wraplength=500,justify="left").pack(anchor="w")





    def _spotify_play(self,uri):



        try:



            import spotify_bridge; tok=spotify_bridge.access_token(); spotify_bridge.play_playlist(tok,uri); messagebox.showinfo("Spotify","Playlist sent to active Spotify device.")



        except Exception as e: _log_setup("spotify playback failed: %s" % e); messagebox.showwarning("Spotify","Playback failed (need Premium + active device): %s"%e)





    def p_about(self):
        c=self.card(self.content,"ABOUT NEXUS AUDIO")
        rows=[("Application","Universal Game Music Player",None),
              ("Design identity","NEXUS AUDIO",None),
              ("Version","1.5.3",None),
              ("Platform","Windows 10/11, Python 3, no extra pip deps",None),
              ("Engine","Windows winmm (MCI) - XInput - GetAsyncKeyState",None),
              ("Sources","Local folder 1 + local folder 2 - MP3 - optional Special track",None),
              ("Spotify","Separate page + pure-stdlib spotify_bridge.py (OAuth PKCE; needs Client ID + Premium to play)",None),
              ("Playback","Standalone - no game mod - global keyboard + Xbox - always-on-top overlay",None),
              ("Settings","settings.toml - live state.json + cmd.txt",None),
              ("Support","Buy Me a Coffee",("https://buymeacoffee.com/whovswho80g","external")),
              ("Discord","Join our Discord",("https://discord.gg/ZhF4tGt67x","external")),("Repository","universal-game-music-player",("https://github.com/whovswho802-lang/universal-game-music-player","external")),
              ("Separate mods","gta6-local-music-mod - gta6-spotify-radio-mod",("https://github.com/whovswho802-lang","external")),
              ("Icon","Unique generated NEXUS AUDIO icon - no copyrighted branding",None),
              ("License","MIT",None)]

        tk.Label(c,text="ABOUT",bg=CARD,fg=ACCENT2,font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(4,6))

        # proper table: ttk.Treeview, two columns
        tree=ttk.Treeview(c,columns=("value",),show="tree headings",height=len(rows))
        tree.heading("#0",text="Property",anchor="w"); tree.heading("value",text="Details",anchor="w")
        tree.column("#0",width=190,anchor="w",stretch=False); tree.column("value",anchor="w",stretch=True)
        for k,v,link in rows:
            disp = v + ("  \u2197" if link else "")
            tree.insert("","end",text=k,values=(disp,))
        tree.pack(fill="x",pady=4)

        # redirection (external links)
        links=tk.Frame(c,bg=CARD); links.pack(fill="x",pady=8)
        def ext(url):
            __import__("webbrowser").open(url)
        tk.Button(links,text="Discord  \u2197",bg=CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),activebackground=ACCENT,cursor="hand2",command=lambda:ext("https://discord.gg/ZhF4tGt67x"),padx=10,pady=5).pack(side="left",padx=(0,6))
        tk.Button(links,text="Support  \u2197",bg=ACCENT,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),activebackground=ACCENT2,cursor="hand2",
                  command=lambda:ext("https://buymeacoffee.com/whovswho80g"),padx=10,pady=5).pack(side="left",padx=(0,6))
        tk.Button(links,text="Repository  \u2197",bg=CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),activebackground=ACCENT,cursor="hand2",
                  command=lambda:ext("https://github.com/whovswho802-lang/universal-game-music-player"),padx=10,pady=5).pack(side="left",padx=(0,6))
        tk.Button(links,text="Separate mods  \u2197",bg=CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),activebackground=ACCENT,cursor="hand2",
                  command=lambda:ext("https://github.com/whovswho802-lang"),padx=10,pady=5).pack(side="left",padx=(0,6))

        tk.Label(c,text="Honest: Tkinter can't do native CSS blur/gradients/120ms easing; approximated. No copyrighted songs/logos bundled.",
                 bg=CARD,fg=DISABLED,font=("Segoe UI",8),wraplength=600,justify="left").pack(anchor="w",pady=(8,0))

    def p_game(self):

        c=self.card(self.content,"XBOX CONTROLLER · XInput")

        tk.Label(c,text="Controller: pads 0–3 · separate process · does NOT block game input",bg=CARD,fg=MUTED,font=("Segoe UI",10)).pack(anchor="w",pady=4)

        mapping=[("BACK","Play / Pause"),("LB+RB+A","Play / Pause"),("LB+RB+D-pad Right","Next"),("LB+RB+D-pad Left","Previous"),

                 ("LB+RB+START","Stop"),("LB+RB+Y","Music 01"),("LB+RB+B","Music 02"),("LB+RB+X","Special Track")]

        for b,a in mapping:

            r=tk.Frame(c,bg=CARD); r.pack(fill="x",pady=3); tk.Label(r,text=a,bg=CARD,fg=FG,font=("Segoe UI",11)).pack(side="left"); tk.Label(r,text=b,bg=CARD2,fg=ACCENT2,font=("Segoe UI",10,"bold"),padx=8,pady=2).pack(side="right")

        tk.Label(c,text="(Rebind on Keyboard Shortcuts page; full Xbox rebind in Settings→Xbox.)",bg=CARD,fg=DISABLED,font=("Segoe UI",9)).pack(anchor="w",pady=(8,0))



    def p_keys(self):

        c=self.card(self.content,"KEYBOARD · GLOBAL SHORTCUTS")

        defaults={"play_pause":["/","Ctrl+Shift+Space"],"next":["Ctrl+Shift+Right","]"],"prev":["Ctrl+Shift+Left","["],"stop":["Ctrl+Shift+Down"],

                  "volume_up":["Ctrl+Alt+Up"],"volume_down":["Ctrl+Alt+Down"],"play_local1":[],"play_local2":[],"special":[],"overlay_toggle":["F5"]}

        kb=self.data["keyboard"]

        self.kb_vars={}

        labels={"play_pause":"Play / Pause","next":"Next Track","prev":"Previous Track","stop":"Stop","volume_up":"Volume Up","volume_down":"Volume Down",

                "play_local1":"Play Local 01","play_local2":"Play Local 02","special":"Special Track","overlay_toggle":"Toggle Overlay"}

        for k in KB_KEYS:

            r=tk.Frame(c,bg=CARD); r.pack(fill="x",pady=3); tk.Label(r,text=labels[k],bg=CARD,fg=FG,font=("Segoe UI",11)).pack(side="left")

            var=tk.StringVar(value=", ".join(kb.get(k,defaults[k]))); ent=tk.Entry(r,textvariable=var,bg=CARD2,fg=FG,insertbackground=ACCENT,relief="flat",width=32); ent.pack(side="right"); self.kb_vars[k]=var

        tk.Label(c,text="Comma-separated. Click + type a combo. Conflicts are validated on Save.",bg=CARD,fg=DISABLED,font=("Segoe UI",9)).pack(anchor="w",pady=(8,0))

        self._save_buttons(c,self.save_keys)



    def save_keys(self):

        kb=self.data["keyboard"]

        seen={}; conflicts=[]

        for k,var in self.kb_vars.items():

            vals=[x.strip() for x in var.get().split(",") if x.strip()]; kb[k]=vals

            for v in vals:

                if v in seen: conflicts.append(v)

                seen[v]=k

        save(self.data)

        send_cmd("reload")



        if conflicts: messagebox.showwarning("Conflict","Duplicate binding(s): %s"%", ".join(set(conflicts)))

        else: messagebox.showinfo("Saved","Keyboard saved + applied.")



    def p_themes(self):



        c=self.card(self.content,"THEMES · Recompia-style packs"); current=self.data.get("theme","nexus"); packs=self._load_theme_packs()



        bar=tk.Frame(c,bg=CARD); bar.pack(fill="x",pady=(0,8)); tk.Button(bar,text="Add theme pack",bg=ACCENT,fg=FG,relief="flat",bd=0,command=self._add_theme_pack,cursor="hand2",padx=12,pady=6).pack(side="left",padx=(0,6)); tk.Button(bar,text="Open folder",bg=CARD2,fg=FG,relief="flat",bd=0,command=self._open_theme_folder,cursor="hand2",padx=12,pady=6).pack(side="left",padx=(0,6)); tk.Button(bar,text="Refresh",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda:self.show("themes"),cursor="hand2",padx=12,pady=6).pack(side="left",padx=(0,6)); tk.Button(bar,text="Reset NEXUS",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda:self._apply_theme_by_name("nexus"),cursor="hand2",padx=12,pady=6).pack(side="left")



        tk.Label(c,text="Folder or .zip with theme.json · format 1 · base + accent + tokens · safe paths",bg=CARD,fg=MUTED,font=FONT_SMALL).pack(anchor="w",pady=(0,8))



        grid=tk.Frame(c,bg=CARD); grid.pack(fill="x"); grid.columnconfigure(0,weight=1); grid.columnconfigure(1,weight=1); grid.columnconfigure(2,weight=1)



        for i,theme in enumerate(packs):



            tid=theme.get("id","nexus"); colors=theme.get("colors",{}); cell=tk.Frame(grid,bg=CARD2,highlightbackground=ACCENT if tid==current else LINE,highlightthickness=1); cell.grid(row=i//3,column=i%3,sticky="nsew",padx=5,pady=5); tk.Label(cell,text=theme.get("name",tid),bg=CARD2,fg=FG,font=FONT_CARD).pack(anchor="w",padx=10,pady=(10,4)); tk.Label(cell,text="base %s · accent %s"%(colors.get("base",BG),colors.get("accent",ACCENT)),bg=CARD2,fg=MUTED,font=FONT_SMALL).pack(anchor="w",padx=10); tk.Button(cell,text="Apply" if tid!=current else "Applied",bg=ACCENT if tid!=current else CARD2,fg=FG,relief="flat",bd=0,command=lambda n=tid:self._apply_theme_by_name(n),cursor="hand2",padx=10,pady=5).pack(anchor="w",padx=10,pady=8)



    def p_settings(self):

        d=self.data

        # general

        g=self.card(self.content,"GENERAL")

        self.v_music=tk.StringVar(value=d.get("music_dir","")); self.v_music2=tk.StringVar(value=d.get("music_dir2",""))

        self.v_special=tk.StringVar(value=d.get("special_file","")); self.v_volume=tk.IntVar(value=int(d.get("volume",350)))

        self.v_overlay=tk.BooleanVar(value=bool(d.get("overlay",True))); self.v_startup=tk.BooleanVar(value=bool(d.get("startup",False)))

        def labeled(parent,text,var,width=44):

            r=tk.Frame(parent,bg=CARD); r.pack(fill="x",pady=4); tk.Label(r,text=text,bg=CARD,fg=MUTED,font=("Segoe UI",10),width=16,anchor="w").pack(side="left")

            tk.Entry(r,textvariable=var,bg=CARD2,fg=FG,insertbackground=ACCENT,relief="flat",width=width).pack(side="left",fill="x",expand=True)

        labeled(g,"Music 01 folder",self.v_music); labeled(g,"Music 02 folder",self.v_music2); labeled(g,"Special track",self.v_special)

        r=tk.Frame(g,bg=CARD); r.pack(fill="x",pady=4); tk.Label(r,text="Default volume",bg=CARD,fg=MUTED,font=("Segoe UI",10)).pack(side="left")

        ttk.Scale(r,from_=0,to=1000,orient="horizontal",variable=self.v_volume,style="Horizontal.TScale",length=300).pack(side="left",padx=8)

        self._check(g,"On-screen overlay",self.v_overlay); self._check(g,"Auto-start at Windows logon",self.v_startup); tk.Button(g,text="Toggle overlay (F5)",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda:self._toggle_overlay(),cursor="hand2",padx=10,pady=5).pack(anchor="w",pady=6); tk.Button(g,text="Themes",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda:self.show("themes"),cursor="hand2",padx=10,pady=5).pack(anchor="w",pady=6)



        # keyboard (compact) — reuse p_keys grid

        kc=self.card(self.content,"KEYBOARD"); kb=d["keyboard"]; self.kb_vars={}

        for k in KB_KEYS:

            r=tk.Frame(kc,bg=CARD); r.pack(fill="x",pady=2); tk.Label(r,text=k,bg=CARD,fg=FG,font=("Segoe UI",10),width=14,anchor="w").pack(side="left")

            var=tk.StringVar(value=", ".join(kb.get(k,[]))); tk.Entry(r,textvariable=var,bg=CARD2,fg=FG,insertbackground=ACCENT,relief="flat").pack(side="left",fill="x",expand=True); self.kb_vars[k]=var



        # xbox

        xc=self.card(self.content,"XBOX CONTROLLER"); xb=d["xbox"]; self.v_req=tk.BooleanVar(value=bool(xb.get("require_lb_rb",True)))

        self._check(xc,"Require holding LB+RB + button",self.v_req); self.xb_vars={}

        for k in XB_KEYS:

            r=tk.Frame(xc,bg=CARD); r.pack(fill="x",pady=2); tk.Label(r,text=k,bg=CARD,fg=FG,font=("Segoe UI",10),width=14,anchor="w").pack(side="left")

            var=tk.StringVar(value=", ".join(xb.get(k,[]))); tk.Entry(r,textvariable=var,bg=CARD2,fg=FG,insertbackground=ACCENT,relief="flat").pack(side="left",fill="x",expand=True); self.xb_vars[k]=var



        pc=self.card(self.content,"PROFILES"); self.v_profile=tk.StringVar(value="Default"); pr=tk.Frame(pc,bg=CARD); pr.pack(fill="x",pady=4); tk.Label(pr,text="Profile",bg=CARD,fg=MUTED,font=("Segoe UI",10),width=14,anchor="w").pack(side="left"); tk.Entry(pr,textvariable=self.v_profile,bg=CARD2,fg=FG,insertbackground=ACCENT,relief="flat").pack(side="left",fill="x",expand=True); tk.Button(pc,text="Save profile",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda:self.profile_save(self.v_profile.get()),cursor="hand2",padx=10,pady=5).pack(anchor="w",pady=(4,2)); tk.Button(pc,text="Apply profile",bg=ACCENT,fg=FG,relief="flat",bd=0,command=lambda:self.profile_apply(self.v_profile.get()),cursor="hand2",padx=10,pady=5).pack(anchor="w",pady=2)



        self._save_buttons(self.content,self.save_settings)



    def _check(self,parent,text,var):

        tk.Checkbutton(parent,text=text,variable=var,bg=CARD,fg=FG,selectcolor=ACCENT,activebackground=CARD,activeforeground=ACCENT,font=("Segoe UI",10)).pack(anchor="w",pady=3)



    def _save_buttons(self,parent,cmd):

        bar=tk.Frame(parent,bg=BG); bar.pack(fill="x",pady=10)

        tk.Button(bar,text="SAVE SETTINGS",bg=ACCENT,fg=FG,relief="flat",bd=0,font=("Segoe UI",11,"bold"),activebackground=ACCENT2,command=cmd,cursor="hand2",padx=16,pady=8).pack(side="right",padx=4)

        tk.Button(bar,text="SAVE + APPLY",bg=CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",11,"bold"),activebackground=ACCENT,command=cmd,cursor="hand2",padx=16,pady=8).pack(side="right",padx=4)



    def save_settings(self):

        d=self.data

        d["music_dir"]=self.v_music.get().strip(); d["music_dir2"]=self.v_music2.get().strip(); d["special_file"]=self.v_special.get().strip()

        d["volume"]=int(self.v_volume.get()); d["overlay"]=bool(self.v_overlay.get()); d["startup"]=bool(self.v_startup.get())

        d["keyboard"]={k:[x.strip() for x in v.get().split(",") if x.strip()] for k,v in self.kb_vars.items()}

        d["xbox"]={"require_lb_rb":bool(self.v_req.get()),**{k:[x.strip() for x in v.get().split(",") if x.strip()] for k,v in self.xb_vars.items()}}

        save(d)

        # apply Windows startup

        try:

            import winreg

            key=winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run",0,winreg.KEY_SET_VALUE)

            player=os.path.join(HERE,"universal-music-player.py")

            if d["startup"]: winreg.SetValueEx(key,"UniversalMusicPlayer",0,winreg.REG_SZ,'"%s" "%s"'%(sys.executable,player))

            else:

                try: winreg.DeleteValue(key,"UniversalMusicPlayer")

                except FileNotFoundError: pass

            winreg.CloseKey(key)

        except Exception as e: print("startup apply:",e)

        send_cmd("reload"); messagebox.showinfo("Saved","settings.toml saved + applied.")



def _crash_hook(exc_type, exc, tb):
    import traceback
    _log_setup("CRASH %s: %s\n%s" % (exc_type.__name__, exc, "".join(traceback.format_tb(tb))))


sys.excepthook=_crash_hook

App.__bases__ = (tk.Tk, _ThemeMixin)


if __name__=="__main__":

    _log_setup("NEXUS AUDIO starting args=%s" % sys.argv)
    app=App()
    if "--play" in sys.argv or "-p" in sys.argv:
        app.after(1800, app._play)
    app.mainloop()
