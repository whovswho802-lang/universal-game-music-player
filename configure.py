#!/usr/bin/env python3
"""
Universal Game Music Player - CONFIGURATION LAYER (tkinter)
Edit everything: folders, add music, keybindings (keyboard + Xbox), volume, special, overlay, auto-start.
Writes settings.toml. Restart the player to apply.
"""
import os
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import tomllib  # py3.11+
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
                if k in ("keyboard", "xbox") and isinstance(v, dict):
                    data[k].update(v)
                else:
                    data[k] = v
        except Exception as e:
            print("load error", e)
    return data

def save(data):
    def esc(s):
        return str(s).replace('"', "'")
    lines = []
    lines.append('music_dir = "%s"' % esc(data.get("music_dir", "")))
    lines.append('music_dir2 = "%s"' % esc(data.get("music_dir2", "")))
    lines.append('volume = %d' % int(data.get("volume", 350)))
    lines.append('overlay = %s' % ("true" if data.get("overlay") else "false"))
    lines.append('special_file = "%s"' % esc(data.get("special_file", "")))
    lines.append('startup = %s' % ("true" if data.get("startup") else "false"))
    lines.append("")
    kb = data["keyboard"]
    lines.append("[keyboard]")
    for k in ["play_pause","next","prev","stop","volume_up","volume_down","play_local1","play_local2","special"]:
        arr = kb.get(k, [])
        lines.append('%s = [%s]' % (k, ", ".join('"%s"' % esc(x) for x in arr)))
    lines.append("")
    xb = data["xbox"]
    lines.append("[xbox]")
    lines.append("require_lb_rb = %s" % ("true" if xb.get("require_lb_rb", True) else "false"))
    for k in ["play_pause","next","prev","stop","play_local1","play_local2","special"]:
        arr = xb.get(k, [])
        lines.append('%s = [%s]' % (k, ", ".join('"%s"' % esc(x) for x in arr)))
    with open(SETTINGS, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

class ConfigureApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Universal Game Music Player - Configure")
        self.geometry("760x640")
        self.data = load()

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        # ---- Tab: Folders & General ----
        gen = ttk.Frame(nb); nb.add(gen, text="Folders & General")
        self.var_music = tk.StringVar(value=self.data.get("music_dir",""))
        self.var_music2 = tk.StringVar(value=self.data.get("music_dir2",""))
        self.var_special = tk.StringVar(value=self.data.get("special_file",""))
        self.var_volume = tk.IntVar(value=int(self.data.get("volume",350)))
        self.var_overlay = tk.BooleanVar(value=bool(self.data.get("overlay",True)))
        self.var_startup = tk.BooleanVar(value=bool(self.data.get("startup",False)))

        r=0
        ttk.Label(gen,text="Local folder 1 (music):").grid(row=r,column=0,sticky="w"); 
        ttk.Entry(gen,textvariable=self.var_music,width=55).grid(row=r,column=1,sticky="w")
        ttk.Button(gen,text="Browse",command=lambda:self.pick_dir(self.var_music)).grid(row=r,column=2); r+=1
        ttk.Button(gen,text="Add music (copy MP3s here)",command=lambda:self.add_music(self.var_music)).grid(row=r,column=1,sticky="w"); r+=1

        ttk.Label(gen,text="Local folder 2:").grid(row=r,column=0,sticky="w")
        ttk.Entry(gen,textvariable=self.var_music2,width=55).grid(row=r,column=1,sticky="w")
        ttk.Button(gen,text="Browse",command=lambda:self.pick_dir(self.var_music2)).grid(row=r,column=2); r+=1
        ttk.Button(gen,text="Add music (copy MP3s here)",command=lambda:self.add_music(self.var_music2)).grid(row=r,column=1,sticky="w"); r+=1

        ttk.Label(gen,text="Special song file:").grid(row=r,column=0,sticky="w")
        ttk.Entry(gen,textvariable=self.var_special,width=55).grid(row=r,column=1,sticky="w")
        ttk.Button(gen,text="Browse",command=lambda:self.pick_file(self.var_special)).grid(row=r,column=2); r+=1

        ttk.Label(gen,text="Volume (0-1000):").grid(row=r,column=0,sticky="w")
        ttk.Scale(gen,from_=0,to=1000,orient="horizontal",variable=self.var_volume,length=400).grid(row=r,column=1,sticky="w"); r+=1
        ttk.Checkbutton(gen,text="On-screen overlay",variable=self.var_overlay).grid(row=r,column=1,sticky="w"); r+=1
        ttk.Checkbutton(gen,text="Auto-start at Windows logon",variable=self.var_startup).grid(row=r,column=1,sticky="w"); r+=1

        # ---- Tab: Keyboard ----
        kbtab = ttk.Frame(nb); nb.add(kbtab, text="Keyboard bindings")
        self.kb_vars={}
        ttk.Label(kbtab,text="Comma-separated keys per action. e.g. / , Ctrl+Shift+Space ; ] ; Ctrl+Alt+Up").pack(anchor="w",padx=6,pady=4)
        for k in ["play_pause","next","prev","stop","volume_up","volume_down","play_local1","play_local2","special"]:
            row=ttk.Frame(kbtab); row.pack(fill="x",padx=6,pady=2)
            ttk.Label(row,text=k,width=14).pack(side="left")
            var=tk.StringVar(value=", ".join(self.data["keyboard"].get(k,[])))
            ttk.Entry(row,textvariable=var,width=50).pack(side="left")
            self.kb_vars[k]=var

        # ---- Tab: Xbox ----
        xbtab = ttk.Frame(nb); nb.add(xbtab, text="Xbox controller")
        self.xb_vars={}
        self.var_require_lbrb=tk.BooleanVar(value=bool(self.data["xbox"].get("require_lb_rb",True)))
        ttk.Checkbutton(xbtab,text="Require holding LB+RB + button",variable=self.var_require_lbrb).pack(anchor="w",padx=6,pady=4)
        ttk.Label(xbtab,text="Buttons per action (comma-separated). e.g. BACK,A ; DPAD_RIGHT ; START ; Y ; B ; X").pack(anchor="w",padx=6,pady=2)
        for k in ["play_pause","next","prev","stop","play_local1","play_local2","special"]:
            row=ttk.Frame(xbtab); row.pack(fill="x",padx=6,pady=2)
            ttk.Label(row,text=k,width=14).pack(side="left")
            var=tk.StringVar(value=", ".join(self.data["xbox"].get(k,[])))
            ttk.Entry(row,textvariable=var,width=50).pack(side="left")
            self.xb_vars[k]=var

        # ---- buttons ----
        bar=ttk.Frame(self); bar.pack(fill="x",padx=8,pady=8)
        ttk.Button(bar,text="Save settings.toml",command=self.on_save).pack(side="right",padx=4)
        ttk.Button(bar,text="Save + Apply startup",command=self.on_save_apply).pack(side="right",padx=4)

    def pick_dir(self,var):
        d=filedialog.askdirectory()
        if d: var.set(d)
    def pick_file(self,var):
        f=filedialog.askopenfilename(filetypes=[("MP3","*.mp3"),("All","*.*")])
        if f: var.set(f)
    def add_music(self,var):
        d=var.get() or os.path.join(HERE,"music")
        os.makedirs(d,exist_ok=True)
        files=filedialog.askopenfilenames(filetypes=[("MP3","*.mp3"),("All","*.*")])
        n=0
        for f in files:
            if f.lower().endswith(".mp3"):
                shutil.copy(f, os.path.join(d, os.path.basename(f))); n+=1
        messagebox.showinfo("Add music","Copied %d MP3(s) to %s"%(n,d))
    def parse_list(self,s): return [x.strip() for x in s.split(",") if x.strip()]

    def collect(self):
        data={
            "music_dir":self.var_music.get().strip(),
            "music_dir2":self.var_music2.get().strip(),
            "volume":int(self.var_volume.get()),
            "overlay":bool(self.var_overlay.get()),
            "special_file":self.var_special.get().strip(),
            "startup":bool(self.var_startup.get()),
            "keyboard":{k:self.parse_list(v.get()) for k,v in self.kb_vars.items()},
            "xbox":{"require_lb_rb":bool(self.var_require_lbrb.get()), **{k:self.parse_list(v.get()) for k,v in self.xb_vars.items()}},
        }
        return data

    def on_save(self):
        save(self.collect()); messagebox.showinfo("Saved","settings.toml saved. Restart player.")

    def on_save_apply(self):
        data=self.collect(); save(data)
        # apply Windows startup
        try:
            import winreg
            key=winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run",0,winreg.KEY_SET_VALUE)
            player=os.path.join(HERE,"universal-music-player.py")
            import sys
            if data["startup"]:
                winreg.SetValueEx(key,"UniversalMusicPlayer",0,winreg.REG_SZ,'"%s" "%s"'%(sys.executable,player))
            else:
                try: winreg.DeleteValue(key,"UniversalMusicPlayer")
                except FileNotFoundError: pass
            winreg.CloseKey(key)
        except Exception as e:
            messagebox.showwarning("Startup","Couldn't set startup: %s"%e)
        messagebox.showinfo("Saved","settings.toml saved + startup applied. Restart player.")

if __name__=="__main__":
    app=ConfigureApp(); app.mainloop()
