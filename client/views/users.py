"""
client/views/users.py – UI JC Portal para Usuarios ONLINE.
LÓGICA INTACTA: api.get_users(), api.add_user(), api.update_user(), api.delete_user()
"""
import tkinter as tk
from tkinter import ttk, messagebox
from config import C, F, ROLES
from views.widgets import JCTreeview, BtnPrimary, BtnDanger, BtnSecondary
import session


class UsersView(tk.Frame):
    def __init__(self, parent, api):
        super().__init__(parent, bg=C["bg"])
        self.api=api; self._sel_id=None; self._sel_user=None
        self._sort_by="name"; self._sort_order="asc"
        self._build(); self._load()

    def _build(self):
        hdr=tk.Frame(self,bg=C["card"],highlightbackground=C["border"],highlightthickness=1)
        hdr.pack(fill="x",padx=20,pady=(16,8))
        ih=tk.Frame(hdr,bg=C["card"]); ih.pack(fill="x",padx=16,pady=12)
        tk.Label(ih,text="Gestión de Usuarios",font=F["subtitle"],fg=C["txt_h"],bg=C["card"]).pack(side="left")
        if session.is_admin():
            bf=tk.Frame(ih,bg=C["card"]); bf.pack(side="right")
            BtnPrimary(bf,"Nuevo usuario",command=self._new).pack(side="left",padx=(0,8))
            self._btn_e=BtnSecondary(bf,"Editar",command=self._edit,state="disabled"); self._btn_e.pack(side="left",padx=(0,6))
            self._btn_d=BtnDanger(bf,"Eliminar",command=self._delete,state="disabled"); self._btn_d.pack(side="left")
        body=tk.Frame(self,bg=C["bg"]); body.pack(fill="both",expand=True,padx=20,pady=(0,16))
        body.columnconfigure(0,weight=3); body.columnconfigure(1,weight=2)
        tc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1)
        tc.grid(row=0,column=0,sticky="nsew",padx=(0,10))
        tk.Label(tc,text="Listado de usuarios",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",padx=14,pady=(14,8))
        self._tree=JCTreeview(tc,height=20,columns=[
            {"id":"id",      "label":"ID",      "width":40, "stretch":False,"anchor":"center"},
            {"id":"name",    "label":"NOMBRE",  "width":170},
            {"id":"username","label":"USUARIO", "width":110,"stretch":False},
            {"id":"role",    "label":"ROL",     "width":80, "stretch":False,"anchor":"center"},
            {"id":"active",  "label":"ESTADO",  "width":80, "stretch":False,"anchor":"center"},
            {"id":"created", "label":"CREADO",  "width":100,"stretch":False},
        ],bg=C["card"]); self._tree.pack(fill="both",expand=True,padx=12,pady=(0,12))
        self._tree.tag_configure("admin_tag",foreground=C["blue"])
        self._tree.tag_configure("inactive", foreground=C["txt_m"])
        self._tree.bind_select(self._on_sel); self._tree.bind_double(lambda e:self._edit())
        col_map={"id":"id","name":"name","username":"username","role":"role","active":"active","created":"created_at"}
        def sort_cb(col,order): self._sort_by=col_map.get(col,"name"); self._sort_order=order; self._load()
        self._tree.set_sort_callback(sort_cb)
        ic=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=20)
        ic.grid(row=0,column=1,sticky="nsew")
        tk.Label(ic,text="Detalle del usuario",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,16))
        av=tk.Frame(ic,bg=C["blue"],width=64,height=64); av.pack(); av.pack_propagate(False)
        self._lbl_av=tk.Label(av,text="?",font=("Segoe UI",24,"bold"),fg="#ffffff",bg=C["blue"])
        self._lbl_av.place(relx=.5,rely=.5,anchor="center")
        self._lbl_nm=tk.Label(ic,text="Selecciona un usuario",font=F["subtitle"],fg=C["txt_h"],bg=C["card"]); self._lbl_nm.pack(pady=(12,2))
        self._lbl_un=tk.Label(ic,text="",font=("Consolas",11),fg=C["blue"],bg=C["card"]); self._lbl_un.pack()
        self._lbl_rl=tk.Label(ic,text="",font=F["body_sm"],fg="#ffffff",bg=C["blue"],padx=14,pady=5); self._lbl_rl.pack(pady=10)
        self._lbl_cur=tk.Label(ic,text="",font=F["body_sm"],fg=C["green"],bg=C["card"]); self._lbl_cur.pack()

    def refresh(self): self._load()

    def _load(self):
        self._tree.clear()
        try: users=self.api.get_users(sort_by=self._sort_by,sort_order=self._sort_order)
        except Exception as e: print(e); return
        for u in users:
            tag="admin_tag" if u["role"]=="admin" else ("inactive" if not u["active"] else "")
            al="Activo" if u["active"] else "Inactivo"
            self._tree.insert((u["id"],u["name"],u["username"],u["role"],al,u["created_at"][:10]),tags=(tag,) if tag else ())
        self._sel_id=None; self._upd_btns()

    def _on_sel(self,_):
        v=self._tree.get_selected()
        if not v: return
        self._sel_id=int(v[0])
        try: u=self.api.get_user(self._sel_id)
        except: u=None
        if u:
            self._sel_user=u
            initials="".join(w[0].upper() for w in u["name"].split()[:2])
            self._lbl_av.configure(text=initials); self._lbl_nm.configure(text=u["name"])
            self._lbl_un.configure(text="@"+u["username"])
            rc=C["blue"] if u["role"]=="admin" else C["green"]
            self._lbl_rl.configure(text="  "+u["role"].upper()+"  ",bg=rc)
            self._lbl_cur.configure(text="Sesión activa actual" if u["id"]==session.get_user_id() else "")
        self._upd_btns()

    def _upd_btns(self):
        s="normal" if self._sel_id else "disabled"
        if session.is_admin():
            if hasattr(self,"_btn_e"): self._btn_e.configure(state=s)
            can_del=self._sel_id and self._sel_id!=session.get_user_id()
            if hasattr(self,"_btn_d"): self._btn_d.configure(state="normal" if can_del else "disabled")

    def _new(self): UserForm(self,self.api,None,self._load)
    def _edit(self):
        if self._sel_id and self._sel_user: UserForm(self,self.api,self._sel_user,self._load)
    def _delete(self):
        if not self._sel_id: return
        u=self._sel_user
        if u and messagebox.askyesno("Eliminar","Eliminar al usuario "+u["name"]+"?"):
            self.api.delete_user(self._sel_id); self._sel_id=None; self._load()


class UserForm(tk.Toplevel):
    def __init__(self,parent,api,user,on_save):
        super().__init__(parent); self.api=api; self.user=user; self.on_save=on_save
        self.title("Editar usuario" if user else "Nuevo usuario")
        self.configure(bg=C["bg"]); self.resizable(False,False); self.grab_set()
        w,h=420,410; sw,sh=self.winfo_screenwidth(),self.winfo_screenheight()
        self.geometry(str(w)+"x"+str(h)+"+"+str((sw-w)//2)+"+"+str((sh-h)//2))
        self._build()
        if user: self._pop()

    def _ent(self,par,label,row,show=""):
        tk.Label(par,text=label,font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).grid(row=row,column=0,sticky="w",pady=(10,0))
        v=tk.StringVar()
        tk.Entry(par,textvariable=v,show=show,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
            relief="flat",font=F["body"],width=30,highlightbackground=C["border"],highlightthickness=1
            ).grid(row=row,column=1,sticky="ew",padx=(10,0),pady=(10,0),ipady=6)
        return v

    def _build(self):
        f=tk.Frame(self,bg=C["card"],padx=24,pady=20,highlightbackground=C["border"],highlightthickness=1)
        f.pack(fill="both",expand=True,padx=12,pady=12); f.columnconfigure(1,weight=1)
        tk.Label(f,text="Nuevo usuario" if not self.user else "Editar usuario",
            font=F["subtitle"],fg=C["txt_h"],bg=C["card"]).grid(row=0,column=0,columnspan=2,sticky="w",pady=(0,10))
        self._vname=self._ent(f,"Nombre completo *",1); self._vuname=self._ent(f,"Usuario *",2)
        tk.Label(f,text="Rol *",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).grid(row=3,column=0,sticky="w",pady=(10,0))
        self._vrole=tk.StringVar()
        ttk.Combobox(f,textvariable=self._vrole,values=ROLES,style="JC.TCombobox",state="readonly",width=28
            ).grid(row=3,column=1,sticky="ew",padx=(10,0),pady=(10,0),ipady=4)
        self._vpass=self._ent(f,"Contraseña"+" *" if not self.user else "",4,show="*")
        if self.user:
            tk.Label(f,text="(vacío = sin cambio)",font=F["caption"],fg=C["txt_m"],bg=C["card"]).grid(row=5,column=1,sticky="w",padx=10)
            self._vact=tk.BooleanVar(value=bool(self.user.get("active",1)))
            tk.Checkbutton(f,text="Usuario activo",variable=self._vact,bg=C["card"],fg=C["txt_b"],
                selectcolor=C["bg"],activebackground=C["card"],font=F["body_sm"]
                ).grid(row=6,column=1,sticky="w",padx=10,pady=8)
        else: self._vact=tk.BooleanVar(value=True)
        self._lbl_err=tk.Label(f,text="",font=F["body_sm"],fg=C["red"],bg=C["card"]); self._lbl_err.grid(row=7,column=0,columnspan=2,pady=(8,0))
        br=tk.Frame(f,bg=C["card"]); br.grid(row=8,column=0,columnspan=2,pady=(14,0),sticky="e")
        BtnSecondary(br,"Cancelar",command=self.destroy).pack(side="left",padx=(0,8))
        BtnPrimary(br,"Guardar",command=self._save).pack(side="left")

    def _pop(self):
        u=self.user; self._vname.set(u["name"]); self._vuname.set(u["username"]); self._vrole.set(u["role"])

    def _save(self):
        name=self._vname.get().strip(); uname=self._vuname.get().strip()
        role=self._vrole.get(); pwd=self._vpass.get()
        if not all([name,uname,role]): self._lbl_err.configure(text="Completa todos los campos."); return
        if not self.user and not pwd: self._lbl_err.configure(text="La contraseña es obligatoria."); return
        if self.user: ok=self.api.update_user(self.user["id"],name,uname,role,int(self._vact.get()),pwd)
        else:         ok=self.api.add_user(name,uname,pwd,role)
        if ok: self.on_save(); self.destroy()
        else:  self._lbl_err.configure(text="El usuario @"+uname+" ya existe.")
