"""
client/views/settings_view.py – UI JC Portal para Configuración ONLINE.
LÓGICA INTACTA: api.get_setting(), api.set_setting(), api.authenticate(), api.update_user()
"""
import tkinter as tk
from tkinter import messagebox, filedialog
import os
from config import C, F, APP_TITLE, APP_SUB, APP_VERSION, SERVER_URL
from views.widgets import BtnPrimary, BtnSecondary
import session


class SettingsView(tk.Frame):
    def __init__(self, parent, api, main_app=None):
        super().__init__(parent, bg=C["bg"])
        self.api=api; self.main_app=main_app; self._build(); self._load()

    def _build(self):
        body=tk.Frame(self,bg=C["bg"]); body.pack(fill="both",expand=True,padx=20,pady=16)
        body.columnconfigure(0,weight=1); body.columnconfigure(1,weight=1)
        ec=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=18)
        ec.grid(row=0,column=0,sticky="nsew",padx=(0,10),pady=(0,10))
        tk.Label(ec,text="Datos de la Empresa",font=F["subtitle"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,12))
        self._sv={}
        for key,label in [("company_name","Nombre de la empresa"),("currency","Moneda")]:
            tk.Label(ec,text=label,font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(anchor="w",pady=(6,0))
            var=tk.StringVar(); self._sv[key]=var
            tk.Entry(ec,textvariable=var,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
                relief="flat",font=F["body"],highlightbackground=C["border"],highlightthickness=1
                ).pack(fill="x",ipady=7,pady=(2,0))
        tk.Frame(ec,height=1,bg=C["border"]).pack(fill="x",pady=10)
        BtnPrimary(ec,"Guardar datos",command=self._save_general).pack(fill="x")
        lc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=18)
        lc.grid(row=0,column=1,sticky="nsew",padx=(10,0),pady=(0,10))
        tk.Label(lc,text="Logo de la Empresa",font=F["subtitle"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,8))
        tk.Label(lc,text="El logo reemplaza el texto en el menú lateral.",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(anchor="w",pady=(0,10))
        self._lbl_prev=tk.Label(lc,bg=C["bg"],text="Sin logo",font=F["body_sm"],fg=C["txt_m"],width=24,height=5)
        self._lbl_prev.pack(pady=(0,10)); self._logo_ref=None; self._render_logo_prev()
        self._vl=tk.StringVar(value=self.api.get_setting("company_logo",""))
        pr=tk.Frame(lc,bg=C["card"]); pr.pack(fill="x",pady=(0,8))
        tk.Entry(pr,textvariable=self._vl,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
            relief="flat",font=F["body_sm"],width=24,highlightbackground=C["border"],highlightthickness=1
            ).pack(side="left",ipady=5,padx=(0,6))
        BtnSecondary(pr,"Elegir",command=self._pick_logo).pack(side="left")
        br2=tk.Frame(lc,bg=C["card"]); br2.pack(fill="x")
        BtnPrimary(br2,"Guardar logo",command=self._save_logo).pack(side="left",padx=(0,8))
        BtnSecondary(br2,"Quitar",command=self._clear_logo).pack(side="left")
        pc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=18)
        pc.grid(row=1,column=0,sticky="nsew",padx=(0,10),pady=(0,10))
        tk.Label(pc,text="Cambiar Contraseña",font=F["subtitle"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,10))
        for label,attr,show in [("Contraseña actual","_vold","*"),("Nueva contraseña","_vnew","*"),("Confirmar nueva","_vconf","*")]:
            tk.Label(pc,text=label,font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(anchor="w",pady=(6,0))
            var=tk.StringVar(); setattr(self,attr,var)
            tk.Entry(pc,textvariable=var,show=show,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
                relief="flat",font=F["body"],highlightbackground=C["border"],highlightthickness=1
                ).pack(fill="x",ipady=7,pady=(2,0))
        self._lbl_pe=tk.Label(pc,text="",font=F["body_sm"],fg=C["red"],bg=C["card"]); self._lbl_pe.pack(pady=(6,0))
        tk.Frame(pc,height=1,bg=C["border"]).pack(fill="x",pady=10)
        BtnPrimary(pc,"Actualizar contraseña",command=self._change_pass).pack(fill="x")
        ac=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=18)
        ac.grid(row=1,column=1,sticky="nsew",padx=(10,0),pady=(0,10))
        tk.Label(ac,text="Acerca del Sistema",font=F["subtitle"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,14))
        g=tk.Frame(ac,bg=C["card"]); g.pack(fill="x"); g.columnconfigure(1,weight=1)
        for i,(lbl,val) in enumerate([
            ("Aplicación", APP_TITLE+" "+APP_SUB),("Versión",APP_VERSION),
            ("Servidor", SERVER_URL),("Modo","Online · FastAPI + MySQL"),
            ("Tiempo real","WebSocket activo"),
            ("Sesión",session.get_display_name()+" ("+session.get_user()["role"]+")"),
        ]):
            tk.Label(g,text=lbl+":",font=F["body_sm"],fg=C["txt_m"],bg=C["card"]).grid(row=i,column=0,sticky="w",pady=4)
            tk.Label(g,text=val,font=F["body_sm"],fg=C["txt_b"],bg=C["card"]).grid(row=i,column=1,sticky="w",padx=(10,0),pady=4)

    def _load(self):
        s=self.api.get_all_settings()
        for k,v in self._sv.items(): v.set(s.get(k,""))

    def _save_general(self):
        for k,v in self._sv.items(): self.api.set_setting(k,v.get().strip())
        messagebox.showinfo("Guardado","Datos guardados localmente.")

    def _render_logo_prev(self):
        path=self.api.get_setting("company_logo","")
        if path and os.path.isfile(path):
            try:
                from PIL import Image,ImageTk; img=Image.open(path); img.thumbnail((170,65),Image.LANCZOS)
                self._logo_ref=ImageTk.PhotoImage(img); self._lbl_prev.configure(image=self._logo_ref,text=""); return
            except: pass
        self._lbl_prev.configure(image="",text="Sin logo")

    def _pick_logo(self):
        from config import IMAGE_TYPES
        path=filedialog.askopenfilename(filetypes=IMAGE_TYPES)
        if path: self._vl.set(path); self._render_logo_prev()

    def _save_logo(self):
        path=self._vl.get().strip()
        if path and not os.path.isfile(path): messagebox.showerror("Error","El archivo no existe."); return
        self.api.set_setting("company_logo",path); self._render_logo_prev()
        if self.main_app: self.main_app.reload_logo()
        messagebox.showinfo("Logo guardado","Logo actualizado en el menú lateral.")

    def _clear_logo(self):
        self._vl.set(""); self.api.set_setting("company_logo",""); self._render_logo_prev()
        if self.main_app: self.main_app.reload_logo()

    def _change_pass(self):
        self._lbl_pe.configure(text="")
        old=self._vold.get(); new=self._vnew.get(); conf=self._vconf.get()
        if not all([old,new,conf]): self._lbl_pe.configure(text="Completa todos los campos."); return
        if new!=conf: self._lbl_pe.configure(text="Las contraseñas nuevas no coinciden."); return
        if len(new)<6: self._lbl_pe.configure(text="Mínimo 6 caracteres."); return
        user=self.api.authenticate(session.get_username(),old)
        if not user: self._lbl_pe.configure(text="La contraseña actual es incorrecta."); return
        uid=session.get_user_id(); u=self.api.get_user(uid)
        self.api.update_user(uid,u["name"],u["username"],u["role"],u["active"],new)
        self._vold.set(""); self._vnew.set(""); self._vconf.set("")
        messagebox.showinfo("Actualizada","Contraseña actualizada correctamente.")
