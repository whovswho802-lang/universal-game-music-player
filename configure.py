#!/usr/bin/env python3
"""Universal Game Music Player - CONFIGURATION LAYER (tkinter) — GTA VI style."""
import os
import shutil
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "settings.toml")
LOGO_PNG = os.path.join(HERE, "logo.png")
APP_ICO = os.path.join(HERE, "app.ico")

BG = "#0b0b12"
PANEL = "#15151f"
FG = "#f0f0f5"
ACCENT = "#7B5BF5"   # Stremio-inspired purple (unique app icon, not copied logo)
ACCENT2 = "#8a7bff"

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
    def esc(s): return str(s).replace('"', "'")
    L = []
    L.append('music_dir = "%s"' % esc(data.get("music_dir", "")))
    L.append('music_dir2 = "%s"' % esc(data.get("music_dir2", "")))
    L.append('volume = %d' % int(data.get("volume", 350)))
    L.append('overlay = %s' % ("true" if data.get("overlay") else "false"))
    L.append('special_file = "%s"' % esc(data.get("special_file", "")))
    L.append('startup = %s' % ("true" if data.get("startup") else "false"))
    L.append("")
    kb = data["keyboard"]; L.append("[keyboard]")
    for k in ["play_pause","next","prev","stop","volume_up","volume_down","play_local1","play_local2","special"]:
        L.append('%s = [%s]' % (k, ", ".join('"%s"' % esc(x) for x in kb.get(k, []))))
    L.append("")
    xb = data["xbox"]; L.append("[xbox]")
    L.append("require_lb_rb = %s" % ("true" if xb.get("require_lb_rb", True) else "false"))
    for k in ["play_pause","next","prev","stop","play_local1","play_local2","special"]:
        L.append('%s = [%s]' % (k, ", ".join('"%s"' % esc(x) for x in xb.get(k, []))))
    with open(SETTINGS, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

class ConfigureApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UNIVERSAL GAME MUSIC PLAYER - CONFIGURE")
        if os.path.exists(APP_ICO):
            try: self.iconbitmap(APP_ICO)
            except Exception: pass
        self.geometry("820x700"); self.configure(bg=BG)
        self.data = load()

        style = ttk.Style(self)
        try: style.theme_use("clam")
        except Exception: pass
        style.configure(".", background=BG, foreground=FG, fieldbackground=PANEL)
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=FG, font=("Segoe UI", 11, "bold"))
        style.configure("TCheckbutton", background=BG, foreground=FG)
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=PANEL, foreground="#9aa0b4", padding=(14, 8), font=("Segoe UI", 11, "bold"))
        style.map("TNotebook.Tab", background=[("selected", BG)], foreground=[("selected", ACCENT)])
        style.configure("TButton", background=ACCENT, foreground="white", padding=(12, 7), font=("Segoe UI", 11, "bold"), borderwidth=0)
        style.map("TButton", background=[("active", ACCENT2)])
        style.configure("TEntry", fieldbackground=PANEL, foreground=FG, insertcolor=ACCENT)
        style.configure("TScale", background=BG, troughcolor=PANEL)
        style.configure("Title.TLabel", foreground=ACCENT, font=("Segoe UI", 20, "bold italic"))
        style.configure("Sub.TLabel", foreground=ACCENT2, font=("Segoe UI", 10, "bold"))

        # ---- GTA VI style header + logo ----
        header = tk.Frame(self, bg=BG); header.pack(fill="x", padx=12, pady=(10, 4))
        # text logo (no image bundled): "GTA VI" + music note
        logo_area = tk.Frame(header, bg=BG); logo_area.pack(side="left")
        self.logo_img = None
        if os.path.exists(LOGO_PNG):
            try:
                self.logo_img = tk.PhotoImage(file=LOGO_PNG)
                tk.Label(logo_area, image=self.logo_img, bg=BG).pack(side="left", padx=(0, 10))
            except Exception: self.logo_img = None
        if not self.logo_img:
            tk.Label(logo_area, text="GTA VI", bg=BG, fg=ACCENT, font=("Segoe UI", 22, "bold italic")).pack(side="left")
            tk.Label(logo_area, text="♪", bg=BG, fg=ACCENT2, font=("Segoe UI", 22, "bold")).pack(side="left", padx=(6, 0))
        tk.Label(header, text="MUSIC PLAYER", bg=BG, fg=FG, font=("Segoe UI", 16, "bold italic")).pack(side="left", padx=(10, 0))
        tk.Label(header, text="CONFIGURE", bg=BG, fg=ACCENT2, font=("Segoe UI", 12, "bold")).pack(side="right")

        nb = ttk.Notebook(self); nb.pack(fill="both", expand=True, padx=10, pady=8)

        gen = tk.Frame(nb, bg=BG); nb.add(gen, text="FOLDERS & GENERAL")
        self.var_music = tk.StringVar(value=self.data.get("music_dir", ""))
        self.var_music2 = tk.StringVar(value=self.data.get("music_dir2", ""))
        self.var_special = tk.StringVar(value=self.data.get("special_file", ""))
        self.var_volume = tk.IntVar(value=int(self.data.get("volume", 350)))
        self.var_overlay = tk.BooleanVar(value=bool(self.data.get("overlay", True)))
        self.var_startup = tk.BooleanVar(value=bool(self.data.get("startup", False)))

        r = 0
        tk.Label(gen, text="LOCAL FOLDER 1", bg=BG, fg=ACCENT, font=("Segoe UI", 11, "bold")).grid(row=r, column=0, sticky="w", padx=6, pady=4)
        tk.Entry(gen, textvariable=self.var_music, width=55, bg=PANEL, fg=FG, insertbackground=ACCENT, relief="flat").grid(row=r, column=1, sticky="w", padx=6)
        ttk.Button(gen, text="BROWSE", command=lambda: self.pick_dir(self.var_music)).grid(row=r, column=2, padx=6); r += 1
        ttk.Button(gen, text="ADD MUSIC", command=lambda: self.add_music(self.var_music)).grid(row=r, column=1, sticky="w", padx=6, pady=(0, 8)); r += 1

        tk.Label(gen, text="LOCAL FOLDER 2", bg=BG, fg=ACCENT, font=("Segoe UI", 11, "bold")).grid(row=r, column=0, sticky="w", padx=6, pady=4)
        tk.Entry(gen, textvariable=self.var_music2, width=55, bg=PANEL, fg=FG, insertbackground=ACCENT, relief="flat").grid(row=r, column=1, sticky="w", padx=6)
        ttk.Button(gen, text="BROWSE", command=lambda: self.pick_dir(self.var_music2)).grid(row=r, column=2, padx=6); r += 1
        ttk.Button(gen, text="ADD MUSIC", command=lambda: self.add_music(self.var_music2)).grid(row=r, column=1, sticky="w", padx=6, pady=(0, 8)); r += 1

        tk.Label(gen, text="SPECIAL SONG", bg=BG, fg=ACCENT, font=("Segoe UI", 11, "bold")).grid(row=r, column=0, sticky="w", padx=6, pady=4)
        tk.Entry(gen, textvariable=self.var_special, width=55, bg=PANEL, fg=FG, insertbackground=ACCENT, relief="flat").grid(row=r, column=1, sticky="w", padx=6)
        ttk.Button(gen, text="BROWSE", command=lambda: self.pick_file(self.var_special)).grid(row=r, column=2, padx=6); r += 1

        tk.Label(gen, text="VOLUME 0-1000", bg=BG, fg=ACCENT, font=("Segoe UI", 11, "bold")).grid(row=r, column=0, sticky="w", padx=6, pady=4)
        ttk.Scale(gen, from_=0, to=1000, orient="horizontal", variable=self.var_volume, length=420).grid(row=r, column=1, sticky="w", padx=6); r += 1
        tk.Checkbutton(gen, text="On-screen overlay", variable=self.var_overlay, bg=BG, fg=FG, selectcolor=ACCENT, activebackground=BG, activeforeground=ACCENT).grid(row=r, column=1, sticky="w", padx=6); r += 1
        tk.Checkbutton(gen, text="Auto-start at Windows logon", variable=self.var_startup, bg=BG, fg=FG, selectcolor=ACCENT, activebackground=BG, activeforeground=ACCENT).grid(row=r, column=1, sticky="w", padx=6); r += 1

        kbtab = tk.Frame(nb, bg=BG); nb.add(kbtab, text="KEYBOARD")
        self.kb_vars = {}
        tk.Label(kbtab, text="Comma-separated keys per action. e.g. / , Ctrl+Shift+Space ; ] ; Ctrl+Alt+Up", bg=BG, fg=ACCENT2).pack(anchor="w", padx=8, pady=6)
        for k in ["play_pause","next","prev","stop","volume_up","volume_down","play_local1","play_local2","special"]:
            row = tk.Frame(kbtab, bg=BG); row.pack(fill="x", padx=8, pady=3)
            tk.Label(row, text=k.upper(), width=14, bg=BG, fg=ACCENT, anchor="w").pack(side="left")
            var = tk.StringVar(value=", ".join(self.data["keyboard"].get(k, [])))
            tk.Entry(row, textvariable=var, width=52, bg=PANEL, fg=FG, insertbackground=ACCENT, relief="flat").pack(side="left")
            self.kb_vars[k] = var

        xbtab = tk.Frame(nb, bg=BG); nb.add(xbtab, text="XBOX")
        self.xb_vars = {}
        self.var_require_lbrb = tk.BooleanVar(value=bool(self.data["xbox"].get("require_lb_rb", True)))
        tk.Checkbutton(xbtab, text="Require holding LB+RB + button", variable=self.var_require_lbrb, bg=BG, fg=FG, selectcolor=ACCENT, activebackground=BG, activeforeground=ACCENT).pack(anchor="w", padx=8, pady=6)
        tk.Label(xbtab, text="Buttons per action. e.g. BACK,A ; DPAD_RIGHT ; START ; Y ; B ; X", bg=BG, fg=ACCENT2).pack(anchor="w", padx=8, pady=2)
        for k in ["play_pause","next","prev","stop","play_local1","play_local2","special"]:
            row = tk.Frame(xbtab, bg=BG); row.pack(fill="x", padx=8, pady=3)
            tk.Label(row, text=k.upper(), width=14, bg=BG, fg=ACCENT, anchor="w").pack(side="left")
            var = tk.StringVar(value=", ".join(self.data["xbox"].get(k, [])))
            tk.Entry(row, textvariable=var, width=52, bg=PANEL, fg=FG, insertbackground=ACCENT, relief="flat").pack(side="left")
            self.xb_vars[k] = var

        bar = tk.Frame(self, bg=BG); bar.pack(fill="x", padx=10, pady=10)
        ttk.Button(bar, text="SAVE", command=self.on_save).pack(side="right", padx=4)
        ttk.Button(bar, text="SAVE + APPLY", command=self.on_save_apply).pack(side="right", padx=4)

    def pick_dir(self, var):
        d = filedialog.askdirectory()
        if d: var.set(d)
    def pick_file(self, var):
        f = filedialog.askopenfilename(filetypes=[("MP3", "*.mp3"), ("All", "*.*")])
        if f: var.set(f)
    def add_music(self, var):
        d = var.get() or os.path.join(HERE, "music"); os.makedirs(d, exist_ok=True)
        files = filedialog.askopenfilenames(filetypes=[("MP3", "*.mp3"), ("All", "*.*")])
        n = 0
        for f in files:
            if f.lower().endswith(".mp3"):
                shutil.copy(f, os.path.join(d, os.path.basename(f))); n += 1
        messagebox.showinfo("Add music", "Copied %d MP3(s) to %s" % (n, d))
    def parse_list(self, s): return [x.strip() for x in s.split(",") if x.strip()]

    def collect(self):
        return {
            "music_dir": self.var_music.get().strip(),
            "music_dir2": self.var_music2.get().strip(),
            "volume": int(self.var_volume.get()),
            "overlay": bool(self.var_overlay.get()),
            "special_file": self.var_special.get().strip(),
            "startup": bool(self.var_startup.get()),
            "keyboard": {k: self.parse_list(v.get()) for k, v in self.kb_vars.items()},
            "xbox": {"require_lb_rb": bool(self.var_require_lbrb.get()), **{k: self.parse_list(v.get()) for k, v in self.xb_vars.items()}},
        }

    def on_save(self):
        save(self.collect()); messagebox.showinfo("Saved", "settings.toml saved. Restart player.")

    def on_save_apply(self):
        data = self.collect(); save(data)
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
            player = os.path.join(HERE, "universal-music-player.py")
            if data["startup"]:
                winreg.SetValueEx(key, "UniversalMusicPlayer", 0, winreg.REG_SZ, '"%s" "%s"' % (sys.executable, player))
            else:
                try: winreg.DeleteValue(key, "UniversalMusicPlayer")
                except FileNotFoundError: pass
            winreg.CloseKey(key)
        except Exception as e:
            messagebox.showwarning("Startup", "Couldn't set startup: %s" % e)
        messagebox.showinfo("Saved", "settings.toml saved + startup applied. Restart player.")

if __name__ == "__main__":
    app = ConfigureApp(); app.mainloop()

