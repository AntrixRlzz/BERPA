"""
client/views/login.py – UI JC Portal para login ONLINE.
LÓGICA INTACTA: api.authenticate() sin cambios.
Solo cambia la presentación visual.
"""
import tkinter as tk
from tkinter import messagebox
import session
from config import C, F, APP_TITLE, APP_SUB, APP_VERSION, SERVER_URL


class LoginWindow(tk.Tk):
    def __init__(self, api):
        super().__init__()
        self.api = api
        self.title(f"{APP_TITLE} — Iniciar Sesión")
        self.configure(bg=C["sidebar"])
        self.resizable(False, False)
        w, h = 460, 580
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self._build()

    def _build(self):
        outer = tk.Frame(self, bg=C["sidebar"]); outer.pack(expand=True)
        card = tk.Frame(outer, bg="#ffffff",
                        highlightbackground=C["sidebar_border"],
                        highlightthickness=2)
        card.pack(padx=40, pady=40, ipadx=36, ipady=36)

        # Logo
        lf = tk.Frame(card, bg="#ffffff"); lf.pack(pady=(0, 8))
        cube = tk.Frame(lf, bg=C["blue"], width=60, height=60)
        cube.pack(side="left", padx=(0, 12)); cube.pack_propagate(False)
        tk.Label(cube, text="▦", font=("Segoe UI", 28, "bold"),
                 fg="#ffffff", bg=C["blue"]).pack(expand=True)
        tc = tk.Frame(lf, bg="#ffffff"); tc.pack(side="left")
        tk.Label(tc, text=APP_TITLE, font=F["logo"],
                 fg=C["txt_h"], bg="#ffffff").pack(anchor="w")
        tk.Label(tc, text=APP_SUB, font=F["logo_sub"],
                 fg=C["txt_s"], bg="#ffffff").pack(anchor="w")

        tk.Frame(card, height=1, bg=C["border"]).pack(fill="x", pady=(12, 18))
        tk.Label(card, text="Iniciar Sesión", font=F["subtitle"],
                 fg=C["txt_h"], bg="#ffffff").pack()
        # Indicador de servidor
        tk.Label(card, text=f"🌐  {SERVER_URL}", font=F["caption"],
                 fg=C["teal"], bg="#ffffff").pack(pady=(4, 16))

        for label, attr, show in [("Usuario","_vu",""),("Contraseña","_vp","●")]:
            tk.Label(card, text=label, font=F["body_sm"],
                     fg=C["txt_s"], bg="#ffffff").pack(anchor="w")
            var = tk.StringVar(); setattr(self, attr, var)
            e = tk.Entry(card, textvariable=var, show=show,
                         bg=C["bg"], fg=C["txt_b"],
                         insertbackground=C["txt_b"],
                         relief="flat", font=F["body"], width=30,
                         highlightbackground=C["border"], highlightthickness=1)
            e.pack(pady=(3, 12), ipady=8, fill="x")
            if show: self._ep = e; e.bind("<Return>", lambda ev: self._do_login())

        self._show = tk.BooleanVar()
        tk.Checkbutton(card, text="Mostrar contraseña",
                       variable=self._show, command=self._toggle,
                       bg="#ffffff", fg=C["txt_s"], selectcolor=C["bg"],
                       activebackground="#ffffff", font=F["caption"],
                       cursor="hand2").pack(anchor="w")

        tk.Frame(card, height=10, bg="#ffffff").pack()
        btn = tk.Button(card, text="INGRESAR AL SISTEMA",
                        command=self._do_login,
                        bg=C["blue"], fg="#ffffff",
                        activebackground="#1d4ed8",
                        font=F["btn"], relief="flat",
                        cursor="hand2", pady=10)
        btn.pack(fill="x")
        btn.bind("<Enter>", lambda e: btn.configure(bg="#1d4ed8"))
        btn.bind("<Leave>", lambda e: btn.configure(bg=C["blue"]))

        self._lbl_err = tk.Label(card, text="", font=F["body_sm"],
                                  fg=C["red"], bg="#ffffff")
        self._lbl_err.pack(pady=(10, 0))

        tk.Frame(card, height=1, bg=C["border"]).pack(fill="x", pady=12)
        tk.Label(card, text=f"Demo: admin / admin123  ·  v{APP_VERSION}",
                 font=F["caption"], fg=C["txt_m"], bg="#ffffff").pack()

        self.after(100, lambda: (self._vu.set("admin"), self._vp.set("admin123")))

    def _toggle(self):
        self._ep.configure(show="" if self._show.get() else "●")

    # ── LÓGICA INTACTA ────────────────────────────────────────────────────────
    def _do_login(self):
        u = self._vu.get().strip(); p = self._vp.get().strip()
        if not u or not p:
            self._lbl_err.configure(text="Completa todos los campos."); return
        self._lbl_err.configure(text="Conectando…")
        self.update_idletasks()
        try:
            user = self.api.authenticate(u, p)
        except Exception as e:
            self._lbl_err.configure(text=f"Error de conexión:\n{e}"); return
        if user:
            session.login(user)
            self.destroy()
            from views.app import MainApp
            MainApp(self.api).mainloop()
        else:
            self._lbl_err.configure(text="Usuario o contraseña incorrectos.")
            self._vp.set("")
