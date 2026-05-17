"""
client/views/app.py – UI JC Portal para la ventana principal ONLINE.
LÓGICA INTACTA: WebSocket, navegación, logout sin cambios.
Solo cambia la presentación visual (sidebar navy, topbar, footer).
"""
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
import os
import session
from config import C, F, APP_TITLE, APP_SUB, APP_VERSION, SERVER_URL, SIDEBAR_ITEMS
from views.widgets import apply_ttk_style


class MainApp(tk.Tk):
    def __init__(self, api):
        super().__init__()
        self.api = api
        self._active = None
        self._nav_btns: dict[str, tk.Button] = {}
        self._cur_widget = None
        self._ws = None

        self.title(f"{APP_TITLE} — {APP_SUB} · Online")
        self.configure(bg=C["sidebar"])
        self._setup_window()
        apply_ttk_style(self)
        self._build_layout()
        self._build_sidebar()
        self._build_topbar()
        self._build_content()
        self._build_footer()
        self._start_clock()
        self._connect_ws()          # ← LÓGICA INTACTA
        self.show_view("dashboard")

    # ── Ventana ───────────────────────────────────────────────────────────────
    def _setup_window(self):
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = int(sw*.92), int(sh*.90)
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//12}")
        self.minsize(1024, 640)
        try:    self.state("zoomed")
        except: self.attributes("-zoomed", True)

    def _build_layout(self):
        self.grid_rowconfigure(0, weight=1); self.grid_columnconfigure(1, weight=1)
        self._sidebar = tk.Frame(self, bg=C["sidebar"], width=220)
        self._sidebar.grid(row=0, column=0, sticky="nsew")
        self._sidebar.grid_propagate(False)
        self._right = tk.Frame(self, bg=C["bg"])
        self._right.grid(row=0, column=1, sticky="nsew")
        self._right.grid_rowconfigure(1, weight=1); self._right.grid_columnconfigure(0, weight=1)
        self._topbar = tk.Frame(self._right, bg="#ffffff", height=62)
        self._topbar.grid(row=0, column=0, sticky="ew"); self._topbar.grid_propagate(False)
        self._content = tk.Frame(self._right, bg=C["bg"])
        self._content.grid(row=1, column=0, sticky="nsew")
        self._footer = tk.Frame(self._right, bg="#ffffff", height=34)
        self._footer.grid(row=2, column=0, sticky="ew"); self._footer.grid_propagate(False)

    # ── Sidebar ───────────────────────────────────────────────────────────────
    def _build_sidebar(self):
        sb = self._sidebar; sb.grid_columnconfigure(0, weight=1)
        sb.grid_rowconfigure(3+len(SIDEBAR_ITEMS), weight=1)

        self._logo_frame = tk.Frame(sb, bg=C["sidebar"])
        self._logo_frame.grid(row=0, column=0, sticky="ew")
        self._render_logo()
        tk.Frame(sb, height=1, bg=C["sidebar_border"]).grid(row=1, column=0, sticky="ew")
        tk.Label(sb, text="  MENÚ PRINCIPAL", font=("Segoe UI",7,"bold"),
                 fg="#4a6a8a", bg=C["sidebar"], pady=10).grid(row=2, column=0, sticky="w")

        for idx, (label, icon, key) in enumerate(SIDEBAR_ITEMS):
            btn = self._mk_nav(sb, icon, label, key)
            btn.grid(row=3+idx, column=0, sticky="ew")
            self._nav_btns[key] = btn

        tk.Frame(sb, height=1, bg=C["sidebar_border"]).grid(
            row=3+len(SIDEBAR_ITEMS), column=0, sticky="sew")

        # Usuario activo
        uf = tk.Frame(sb, bg=C["sidebar"], pady=10)
        uf.grid(row=4+len(SIDEBAR_ITEMS), column=0, sticky="ew")
        uf.columnconfigure(1, weight=1)
        av = tk.Frame(uf, bg=C["blue"], width=38, height=38)
        av.grid(row=0, column=0, rowspan=2, padx=(14,10), pady=4)
        av.grid_propagate(False)
        initials = "".join(w[0].upper() for w in session.get_display_name().split()[:2])
        tk.Label(av, text=initials, font=("Segoe UI",12,"bold"),
                 fg="#ffffff", bg=C["blue"]).place(relx=.5,rely=.5,anchor="center")
        tk.Label(uf, text=session.get_display_name(),
                 font=("Segoe UI",9,"bold"), fg="#ffffff",
                 bg=C["sidebar"]).grid(row=0, column=1, sticky="w")
        tk.Label(uf, text=session.get_user()["role"].capitalize(),
                 font=F["sidebar_sm"], fg=C["sidebar_text"],
                 bg=C["sidebar"]).grid(row=1, column=1, sticky="w")

        # Indicador WS en tiempo real
        ws_f = tk.Frame(sb, bg=C["sidebar"], pady=4)
        ws_f.grid(row=5+len(SIDEBAR_ITEMS), column=0, sticky="ew")
        self._lbl_ws_dot = tk.Label(ws_f, text="●", font=("Segoe UI",10),
                                     fg=C["orange"], bg=C["sidebar"])
        self._lbl_ws_dot.pack(side="left", padx=(14,4))
        self._lbl_ws_txt = tk.Label(ws_f, text="Conectando…",
                                     font=F["caption"], fg=C["sidebar_text"],
                                     bg=C["sidebar"])
        self._lbl_ws_txt.pack(side="left")

        tk.Frame(sb, height=1, bg=C["sidebar_border"]).grid(
            row=6+len(SIDEBAR_ITEMS), column=0, sticky="ew")
        lb = tk.Button(sb, text="  ⏻   Cerrar sesión",
                       font=F["sidebar"], fg="#94a3b8",
                       bg=C["sidebar"], activebackground=C["sidebar_hover"],
                       activeforeground="#ffffff", relief="flat",
                       anchor="w", padx=14, pady=11, cursor="hand2",
                       borderwidth=0, command=self._do_logout)
        lb.grid(row=7+len(SIDEBAR_ITEMS), column=0, sticky="ew")
        lb.bind("<Enter>", lambda e: lb.configure(bg=C["sidebar_hover"]))
        lb.bind("<Leave>", lambda e: lb.configure(bg=C["sidebar"]))

    def _render_logo(self):
        for w in self._logo_frame.winfo_children(): w.destroy()
        try:
            # settings locales del api_client
            logo = self.api.get_setting("company_logo","")
            if logo and os.path.isfile(logo):
                from PIL import Image, ImageTk
                img = Image.open(logo); img.thumbnail((190,70), Image.LANCZOS)
                self._logo_ref = ImageTk.PhotoImage(img)
                tk.Label(self._logo_frame, image=self._logo_ref,
                         bg=C["sidebar"]).pack(pady=14, padx=12); return
        except Exception: pass
        lf = tk.Frame(self._logo_frame, bg=C["sidebar"]); lf.pack(padx=14, pady=14, anchor="w")
        cube = tk.Frame(lf, bg=C["blue"], width=40, height=40)
        cube.pack(side="left", padx=(0,10)); cube.pack_propagate(False)
        tk.Label(cube, text="▦", font=("Segoe UI",20,"bold"),
                 fg="#ffffff", bg=C["blue"]).pack(expand=True)
        tc = tk.Frame(lf, bg=C["sidebar"]); tc.pack(side="left")
        tk.Label(tc, text=APP_TITLE, font=F["logo"],
                 fg="#ffffff", bg=C["sidebar"]).pack(anchor="w")
        tk.Label(tc, text=APP_SUB, font=F["logo_sub"],
                 fg=C["sidebar_text"], bg=C["sidebar"]).pack(anchor="w")

    def reload_logo(self): self._render_logo()

    def _mk_nav(self, parent, icon, label, key):
        btn = tk.Button(parent, text=f"  {icon}   {label}",
                        font=F["sidebar"], fg=C["sidebar_text"], bg=C["sidebar"],
                        activebackground=C["sidebar_hover"], activeforeground="#ffffff",
                        relief="flat", anchor="w", padx=14, pady=11,
                        cursor="hand2", borderwidth=0,
                        command=lambda k=key: self.show_view(k))
        btn.bind("<Enter>", lambda e,b=btn,k=key: self._hover(b,k,True))
        btn.bind("<Leave>", lambda e,b=btn,k=key: self._hover(b,k,False))
        return btn

    def _hover(self, btn, key, entering):
        if key == self._active: return
        btn.configure(bg=C["sidebar_hover"] if entering else C["sidebar"],
                      fg="#ffffff" if entering else C["sidebar_text"])

    def _set_active(self, key):
        if self._active and self._active in self._nav_btns:
            self._nav_btns[self._active].configure(bg=C["sidebar"], fg=C["sidebar_text"])
        if key in self._nav_btns:
            self._nav_btns[key].configure(bg=C["sidebar_active"], fg="#ffffff")
        self._active = key

    # ── Topbar ────────────────────────────────────────────────────────────────
    def _build_topbar(self):
        tb = self._topbar
        tk.Frame(tb, bg=C["border"], height=1).place(relx=0,rely=1,relwidth=1,anchor="sw")
        tk.Button(tb, text="≡", font=("Segoe UI",18), fg=C["txt_s"], bg="#ffffff",
                  activebackground=C["bg"], relief="flat", cursor="hand2",
                  padx=16).pack(side="left")
        tk.Frame(tb, width=1, bg=C["border"], height=30).pack(side="left", pady=16, padx=4)
        self._mod_title = tk.Label(tb, text="Dashboard", font=F["topbar_t"],
                                    fg=C["txt_h"], bg="#ffffff")
        self._mod_title.pack(side="left", padx=(10,0))
        self._mod_sub = tk.Label(tb, text="Resumen general del sistema",
                                  font=F["topbar_s"], fg=C["txt_s"], bg="#ffffff")
        self._mod_sub.pack(side="left", padx=(8,0), pady=(6,0))

        # Derecha
        right = tk.Frame(tb, bg="#ffffff"); right.pack(side="right", padx=16)
        tk.Label(right, text="▾", font=("Segoe UI",12),
                 fg=C["txt_s"], bg="#ffffff").pack(side="right", padx=(4,0))
        user_col = tk.Frame(right, bg="#ffffff"); user_col.pack(side="right", padx=(0,12))
        tk.Label(user_col, text=session.get_display_name(),
                 font=("Segoe UI",10,"bold"), fg=C["txt_h"],
                 bg="#ffffff").pack(anchor="e")
        tk.Label(user_col, text=session.get_user()["role"].capitalize(),
                 font=F["body_sm"], fg=C["txt_s"],
                 bg="#ffffff").pack(anchor="e")
        av = tk.Frame(right, bg=C["blue"], width=36, height=36)
        av.pack(side="right", padx=(0,10)); av.pack_propagate(False)
        initials = "".join(w[0].upper() for w in session.get_display_name().split()[:2])
        tk.Label(av, text=initials, font=("Segoe UI",11,"bold"),
                 fg="#ffffff", bg=C["blue"]).place(relx=.5,rely=.5,anchor="center")
        tk.Frame(right, width=1, bg=C["border"],
                 height=30).pack(side="right", pady=16, padx=10)
        cal_f = tk.Frame(right, bg="#ffffff"); cal_f.pack(side="right")
        tk.Label(cal_f, text="📅", font=("Segoe UI",13),
                 fg=C["txt_s"], bg="#ffffff").pack(side="left", padx=(0,6))
        dt_col = tk.Frame(cal_f, bg="#ffffff"); dt_col.pack(side="left")
        self._lbl_date = tk.Label(dt_col, text="", font=("Segoe UI",10,"bold"),
                                   fg=C["txt_h"], bg="#ffffff"); self._lbl_date.pack(anchor="w")
        self._lbl_time = tk.Label(dt_col, text="", font=F["body_sm"],
                                   fg=C["txt_s"], bg="#ffffff"); self._lbl_time.pack(anchor="w")

    def _start_clock(self):
        now = datetime.now()
        self._lbl_date.configure(text=now.strftime("%d/%m/%Y"))
        self._lbl_time.configure(text=now.strftime("%I:%M %p"))
        self.after(1000, self._start_clock)

    # ── Footer ────────────────────────────────────────────────────────────────
    def _build_footer(self):
        ft = self._footer
        tk.Frame(ft, height=1, bg=C["border"]).pack(fill="x")
        tk.Label(ft, text="JC PORTAL DRILLING SUPPLIES — SISTEMA DE INVENTARIO ONLINE",
                 font=F["caption"], fg=C["txt_s"],
                 bg="#ffffff").pack(side="left", padx=20, pady=8)
        tk.Label(ft, text=f"Versión {APP_VERSION}",
                 font=F["caption"], fg=C["txt_m"],
                 bg="#ffffff").pack(side="right", padx=20)

    # ── Contenido ─────────────────────────────────────────────────────────────
    def _build_content(self):
        self._content.grid_rowconfigure(0, weight=1)
        self._content.grid_columnconfigure(0, weight=1)

    # ── Navegación ────────────────────────────────────────────────────────────
    def show_view(self, key: str):
        for w in self._content.winfo_children(): w.destroy()
        self._cur_widget = None
        self._set_active(key)
        subtitles = {
            "dashboard": "Resumen general del sistema",
            "inventory": "Gestión completa de productos",
            "entries":   "Registro de entradas al inventario",
            "exits":     "Registro de salidas del inventario",
            "scanner":   "Escaneo de códigos de barras",
            "reports":   "Análisis y reportes del sistema",
            "labels":    "Generación de etiquetas",
            "data":      "Importar y exportar información",
            "users":     "Gestión de usuarios y roles",
            "settings":  "Configuración del sistema",
        }
        names = {i[2]: i[0] for i in SIDEBAR_ITEMS}
        self._mod_title.configure(text=names.get(key, key.capitalize()))
        self._mod_sub.configure(text=subtitles.get(key,""))
        view = self._load_view(key)
        if view:
            view.pack(fill="both", expand=True)
            self._cur_widget = view

    def _load_view(self, key):
        try:
            if key=="dashboard":
                from views.dashboard import DashboardView; return DashboardView(self._content, self.api)
            elif key=="inventory":
                from views.inventory import InventoryView; return InventoryView(self._content, self.api)
            elif key=="entries":
                from views.entries import EntriesView; return EntriesView(self._content, self.api)
            elif key=="exits":
                from views.exits import ExitsView; return ExitsView(self._content, self.api)
            elif key=="scanner":
                from views.scanner import ScannerView; return ScannerView(self._content, self.api)
            elif key=="reports":
                from views.reports import ReportsView; return ReportsView(self._content, self.api)
            elif key=="labels":
                from views.labels import LabelsView; return LabelsView(self._content, self.api)
            elif key=="data":
                from views.data_view import DataView; return DataView(self._content, self.api)
            elif key=="users":
                from views.users import UsersView; return UsersView(self._content, self.api)
            elif key=="settings":
                from views.settings_view import SettingsView
                return SettingsView(self._content, self.api, main_app=self)
        except Exception as e:
            import traceback; traceback.print_exc()
            f = tk.Frame(self._content, bg=C["bg"])
            tk.Label(f, text=f"⚠ Error en módulo '{key}':\n{e}",
                     font=F["body"], fg=C["red"], bg=C["bg"],
                     wraplength=600).pack(expand=True)
            return f

    # ── WebSocket (LÓGICA 100% INTACTA) ──────────────────────────────────────
    def _connect_ws(self):
        from ws_client import WSClient
        self._ws = WSClient(
            base_url=self.api.base_url,
            on_event=self._on_ws_event_thread,
            on_connect=lambda: self.after(0, self._ws_online),
            on_disconnect=lambda: self.after(0, self._ws_offline),
        )
        self._ws.start(session.get_token())
        self._ws_ping()

    def _ws_ping(self):
        if self._ws: self._ws.ping()
        self.after(25000, self._ws_ping)

    def _ws_online(self):
        self._lbl_ws_dot.configure(fg="#22c55e")
        self._lbl_ws_txt.configure(text="En línea")

    def _ws_offline(self):
        self._lbl_ws_dot.configure(fg=C["orange"])
        self._lbl_ws_txt.configure(text="Reconectando…")

    def _on_ws_event_thread(self, event: dict):
        self.after(0, lambda: self._handle_ws_event(event))

    def _handle_ws_event(self, event: dict):
        etype = event.get("event","")
        data  = event.get("data",{})
        if etype == "movement_created":
            mtype = data.get("movement_type","")
            color = C["green"] if mtype=="entrada" else C["red"]
            msg   = f"{data.get('code','')} · {mtype} ×{data.get('quantity','')} ({data.get('user','')})"
            self._lbl_ws_txt.configure(text=msg, fg=color)
            self.after(4000, self._ws_online)
        if etype in ("movement_created","stock_updated","dashboard_refresh"):
            if self._cur_widget and hasattr(self._cur_widget, "refresh"):
                self._cur_widget.refresh()

    # ── Logout (LÓGICA INTACTA) ───────────────────────────────────────────────
    def _do_logout(self):
        if messagebox.askyesno("Cerrar sesión","¿Deseas cerrar la sesión actual?"):
            if self._ws: self._ws.stop()
            session.logout()
            self.destroy()
            from views.login import LoginWindow
            LoginWindow(self.api).mainloop()
