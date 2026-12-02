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

from tkinter import ttk, filedialog, messagebox



try:

    import tomllib

except ModuleNotFoundError:

    tomllib = None



HERE = os.path.dirname(os.path.abspath(__file__))

SETTINGS = os.path.join(HERE, "settings.toml")

APP_ICO = os.path.join(HERE, "app.ico")



# ---- NEXUS AUDIO palette ----

BG="#000000"; BG2="#1C1C1E"; CARD="#1C1C1E"; CARD2="#2C2C2E"

ACCENT="#0A84FF"; ACCENT2="#5E9EFF"; HILITE="#64D2FF"; OK="#32D74B"; WARN="#FFD60A"; BAD="#FF453A"

FG="#FFFFFF"; MUTED="#8E8E93"; DISABLED="#636366"; LINE="#38383A"



DEFAULTS = {

    "music_dir":"", "music_dir2":"", "volume":350, "overlay":True, "special_file":"", "startup":False,

    "keyboard":{"play_pause":["/","Ctrl+Shift+Space"],"next":["Ctrl+Shift+Right","]"],"prev":["Ctrl+Shift+Left","["],

        "stop":["Ctrl+Shift+Down"],"volume_up":["Ctrl+Alt+Up"],"volume_down":["Ctrl+Alt+Down"],"play_local1":[],"play_local2":[],"special":[]},

    "xbox":{"require_lb_rb":True,"play_pause":["BACK","A"],"next":["DPAD_RIGHT"],"prev":["DPAD_LEFT"],"stop":["START"],

        "play_local1":["Y"],"play_local2":["B"],"special":["X"]},

}

KB_KEYS=["play_pause","next","prev","stop","volume_up","volume_down","play_local1","play_local2","special"]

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

    L.append('special_file = "%s"'%esc(data.get("special_file",""))); L.append('startup = %s'%("true" if data.get("startup") else "false")); L.append("")

    kb=data["keyboard"]; L.append("[keyboard]")

    for k in KB_KEYS: L.append('%s = [%s]'%(k,", ".join('"%s"'%esc(x) for x in kb.get(k,[]))))

    L.append(""); xb=data["xbox"]; L.append("[xbox]"); L.append("require_lb_rb = %s"%("true" if xb.get("require_lb_rb",True) else "false"))

    for k in XB_KEYS: L.append('%s = [%s]'%(k,", ".join('"%s"'%esc(x) for x in xb.get(k,[]))))

    open(SETTINGS,"w",encoding="utf-8").write("\n".join(L)+"\n")







def send_cmd(cmd):

    try:

        with open(os.path.join(HERE, "cmd.txt"), "w", encoding="utf-8") as f: f.write(cmd)

    except Exception: pass



def read_state():

    try:

        import json

        return json.load(open(os.path.join(HERE, "state.json"), encoding="utf-8"))

    except Exception: return {}



def _fmt_ms(ms):

    s=max(0,int(ms))//1000; return "%d:%02d"%(s//60,s%60)

def mp3_count(d):

    try: return len([x for x in os.listdir(d) if x.lower().endswith(".mp3")])

    except Exception: return 0



class App(tk.Tk):

    def __init__(self):

        super().__init__()

        self.title("NEXUS AUDIO — Universal Game Music Player"); self.geometry("1180x760"); self.configure(bg=BG); self.minsize(980,640); self.overrideredirect(False)  # keep native title bar + taskbar icon
        # custom close since no title bar
        

        try:

            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NEXUSAUDIO.UniversalMusicPlayer")

        except Exception: pass

        if os.path.exists(APP_ICO):

            try: self.iconbitmap(APP_ICO)

            except Exception: pass

        try:

            _ico=tk.PhotoImage(file=os.path.join(HERE,"app-icon.png"))

            self.iconphoto(True,_ico); self._icon_img=_ico

        except Exception: pass

        self.data=load(); self.page="dashboard"

        self.font=("Segoe UI",11)

        self._style()

        self._build()

        self.show("dashboard"); self._custom_titlebar()



    def _style(self):

        s=ttk.Style(self)

        try: s.theme_use("clam")

        except Exception: pass

        s.configure(".",background=BG,foreground=FG,fieldbackground=CARD)

        s.configure("TCombobox",fieldbackground=CARD,background=CARD,foreground=FG)

        s.configure("TScale",background=BG,troughcolor=CARD2)
        s.configure("Treeview",background=CARD,foreground=FG,fieldbackground=CARD,rowheight=26,borderwidth=0,font=("Segoe UI",10))
        s.configure("Treeview.Heading",background=CARD2,foreground=ACCENT,relief="flat",font=("Segoe UI",10,"bold"),borderwidth=0)
        s.map("Treeview",background=[("selected",ACCENT)],foreground=[("selected",FG)])
        s.configure("Treeview",bordercolor=LINE)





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
    def _build(self):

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

        tk.Label(bot,text="NEXUS AUDIO  v1.2.0",bg=BG2,fg=DISABLED,font=("Segoe UI",8)).pack(anchor="w")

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



    def show(self,page):

        self.page=page

        for k,b in self.nav_btns.items():

            b.config(bg=CARD if k==page else BG2, fg=FG if k==page else MUTED)

        titles={"dashboard":"Dashboard","library":"Music Library","local1":"Local Music 01","local2":"Local Music 02","special":"Special Track","spotify":"Spotify",

                "game":"Game Controls","keys":"Keyboard Shortcuts","settings":"Settings","about":"About"}

        self.title_lbl.config(text=titles.get(page,page))

        for w in self.content.winfo_children(): w.destroy()

        {"dashboard":self.p_dashboard,"library":self.p_library,"local1":lambda:self.p_folder(1),"local2":lambda:self.p_folder(2),

         "special":self.p_special,"spotify":self.p_spotify,"game":self.p_game,"keys":self.p_keys,"settings":self.p_settings,"about":self.p_about}.get(page,self.p_dashboard)()



    def card(self,parent,title=None):

        c=tk.Frame(parent,bg=CARD,highlightbackground=LINE,highlightthickness=1); c.pack(fill="x",pady=6)

        if title: tk.Label(c,text=title.upper(),bg=CARD,fg=ACCENT2,font=("Segoe UI",9,"bold")).pack(anchor="w",padx=14,pady=(12,4))

        inner=tk.Frame(c,bg=CARD); inner.pack(fill="both",expand=True,padx=14,pady=(0,12)); return inner



    # ---- pages ----

    def p_dashboard(self):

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

        self.play_btn=b("⏯",lambda:send_cmd("toggle"),big=True); self.play_btn.pack(side="left",padx=4)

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




    def _set_track_text(self, text):
        self._track_text = text or ""
        try:
            self.live_track.delete("all"); self.live_track.create_text(0,17,text=self._track_text,anchor="w",fill=FG,font=("Segoe UI",22,"bold"),tag="txt")
            self._track_off=0
        except Exception: pass

    def _marquee_step(self):
        # scroll long track names left<->right
        try:
            w=self.live_track.winfo_width(); bbox=self.live_track.bbox("txt")
            if bbox and (bbox[2]-bbox[0]) > w:
                span=(bbox[2]-bbox[0])+60; self._track_off+=3
                if self._track_off>span: self._track_off=0
                # simple left-to-right ping
                pos=(self._track_off % (2*span))
                pos = pos if pos <= span else (2*span - pos)
                self.live_track.coords("txt", - (pos), 17)
        except Exception: pass
        try: self.after(80, self._marquee_step)
        except Exception: pass
    def _dash_refresh(self):

        try:

            st=read_state()

            track=st.get("track","") or "No track"

            status=st.get("status","Ready") or ("Playing" if st.get("playing") else "Ready")

            self._set_track_text(track)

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



    def p_library(self):

        self.p_folder(1); self.p_folder(2); self.p_special()



    def p_folder(self,n):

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

        tk.Button(bar,text="Play All",bg=ACCENT,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),command=lambda:None,cursor="hand2",padx=10,pady=5).pack(side="left",padx=(0,6))

        tk.Label(c,text="● Connected · %d MP3 tracks"%mp3_count(d),bg=CARD,fg=OK,font=("Segoe UI",10)).pack(anchor="w",pady=(8,0))



    def p_special(self):

        c=self.card(self.content,"SPECIAL TRACK")

        sp=self.data.get("special_file") or os.path.join(HERE,"music","SPECIAL.mp3")

        c.config(highlightbackground=ACCENT,highlightthickness=1)

        tk.Label(c,text=sp,bg=CARD,fg=HILITE,font=("Segoe UI",11)).pack(anchor="w",pady=4)

        tk.Label(c,text="Status: %s"%("ready" if os.path.exists(sp) else "add a SPECIAL.mp3 or set a file"),bg=CARD,fg=OK if os.path.exists(sp) else MUTED,font=("Segoe UI",10)).pack(anchor="w")

        tk.Button(c,text="Browse",bg=CARD2,fg=FG,relief="flat",bd=0,command=lambda:self._pick_special(),cursor="hand2",padx=10,pady=5).pack(anchor="w",pady=8)

    def _pick_special(self):

        f=filedialog.askopenfilename(filetypes=[("MP3","*.mp3")])

        if f: self.data["special_file"]=f; save(self.data); self.show("special")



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



    def _spotify_client(self):

        try:

            import json

            return json.load(open(os.path.join(HERE,"spotify-tokens.toml"))).get("client_id","")

        except Exception:

            return ""



    def _spotify_connect(self):

        cid=self.v_spotify_client.get().strip()

        if not cid: messagebox.showwarning("Spotify","Enter your Spotify Client ID."); return

        try:

            import spotify_bridge

            spotify_bridge.oauth(cid)

            messagebox.showinfo("Spotify","Authorized! Check redirect. Refresh playlists.")

        except Exception as e:

            messagebox.showwarning("Spotify","Connect failed (need OAuth + app + network): %s"%e)

        self._spotify_playlists()



    def _spotify_playlists(self):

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

    def p_about(self):
        # clean neat About page
        c=self.card(self.content,"ABOUT NEXUS AUDIO")
        DISCORD="https://discord.gg/ZhF4tGt67x"
        REPO="https://github.com/whovswho802-lang/universal-game-music-player"
        BMC="https://buymeacoffee.com/whovswho80g"

        hdr=tk.Frame(c,bg=CARD); hdr.pack(fill="x",pady=(4,10))
        tk.Label(hdr,text="NEXUS AUDIO",bg=CARD,fg=ACCENT,font=("Segoe UI",18,"bold italic")).pack(side="left")
        tk.Label(hdr,text="Universal Game Music Player",bg=CARD,fg=MUTED,font=("Segoe UI",11)).pack(side="left",padx=10)
        tk.Label(hdr,text="v1.2.0",bg=CARD2,fg=HILITE,font=("Segoe UI",10,"bold"),padx=8,pady=3).pack(side="right")

        rows=[("Application","Universal Game Music Player"),
              ("Design identity","NEXUS AUDIO"),
              ("Version","1.2.0"),
              ("Platform","Windows 10/11 - Python 3 - no extra pip deps"),
              ("Engine","winmm MCI - XInput - GetAsyncKeyState"),
              ("Sources","Local folder 1 + local folder 2 - MP3 - optional Special track"),
              ("Playback","Standalone - no game mod - global keyboard + Xbox - always-on-top overlay - live dashboard"),
              ("Spotify","Separate page + spotify_bridge.py (needs Client ID + Premium to play)"),
              ("Settings","settings.toml - state.json + cmd.txt"),
              ("Update","In-app git pull - shown only if update available"),
              ("License","MIT")]

        tree=ttk.Treeview(c,columns=("value",),show="tree headings",height=len(rows))
        tree.heading("#0",text="Property",anchor="w"); tree.heading("value",text="Details",anchor="w")
        tree.column("#0",width=200,anchor="w",stretch=False); tree.column("value",anchor="w",stretch=True)
        for k,v in rows: tree.insert("","end",text=k,values=(v,))
        tree.pack(fill="x",pady=6)

        links=tk.Frame(c,bg=CARD); links.pack(fill="x",pady=8)
        def ext(url): __import__("webbrowser").open(url)
        def linkbtn(text,url):
            tk.Button(links,text=text,bg=CARD2,fg=FG,relief="flat",bd=0,font=("Segoe UI",10,"bold"),
                      activebackground=ACCENT,cursor="hand2",command=lambda u=url:ext(u),padx=10,pady=6).pack(side="left",padx=(0,6))
        linkbtn("Buy Me a Coffee",BMC); linkbtn("Discord",DISCORD); linkbtn("Repository",REPO)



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

                  "volume_up":["Ctrl+Alt+Up"],"volume_down":["Ctrl+Alt+Down"],"play_local1":[],"play_local2":[],"special":[]}

        kb=self.data["keyboard"]

        self.kb_vars={}

        labels={"play_pause":"Play / Pause","next":"Next Track","prev":"Previous Track","stop":"Stop","volume_up":"Volume Up","volume_down":"Volume Down",

                "play_local1":"Play Local 01","play_local2":"Play Local 02","special":"Special Track"}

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

        if conflicts: messagebox.showwarning("Conflict","Duplicate binding(s): %s"%", ".join(set(conflicts)))

        else: messagebox.showinfo("Saved","Keyboard saved + conflicts checked.")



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

        tk.Scale(r,from_=0,to=1000,orient="horizontal",variable=self.v_volume,bg=CARD,fg=FG,troughcolor=CARD2,highlightthickness=0,bd=0,length=300,showvalue=True,sliderrelief="flat").pack(side="left",padx=8)

        self._check(g,"On-screen overlay",self.v_overlay); self._check(g,"Auto-start at Windows logon",self.v_startup)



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

        messagebox.showinfo("Saved","settings.toml saved. Restart player.")



if __name__=="__main__":

    App().mainloop()

























