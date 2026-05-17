"""
client/views/exits.py – UI JC Portal para Salidas ONLINE.
LÓGICA INTACTA: api.add_movement(), api.get_movements(), api.get_products()
"""
import tkinter as tk
from tkinter import ttk, messagebox
from config import C, F
from views.widgets import JCTreeview, BtnSecondary
import session


class ExitsView(tk.Frame):
    def __init__(self, parent, api):
        super().__init__(parent, bg=C["bg"])
        self.api=api; self._sel_prod=None; self._cache=[]
        self._sort_by="created_at"; self._sort_order="desc"
        self._build(); self._load_recent()

    def _build(self):
        body=tk.Frame(self,bg=C["bg"]); body.pack(fill="both",expand=True,padx=20,pady=16)
        body.columnconfigure(0,weight=1); body.columnconfigure(1,weight=2)
        fc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=20)
        fc.grid(row=0,column=0,sticky="nsew",padx=(0,10))
        tk.Label(fc,text="Nueva Salida",font=F["subtitle"],fg=C["red"],bg=C["card"]).pack(anchor="w",pady=(0,14))
        tk.Label(fc,text="Buscar producto",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(anchor="w")
        sr=tk.Frame(fc,bg=C["card"]); sr.pack(fill="x",pady=(4,8))
        self._vs=tk.StringVar()
        tk.Entry(sr,textvariable=self._vs,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
            relief="flat",font=F["body"],highlightbackground=C["border"],highlightthickness=1
            ).pack(side="left",fill="x",expand=True,ipady=7)
        BtnSecondary(sr,"Buscar",command=self._search).pack(side="left",padx=(8,0))
        self._vp=tk.StringVar()
        self._cb=ttk.Combobox(fc,textvariable=self._vp,style="JC.TCombobox",state="readonly")
        self._cb.pack(fill="x",pady=(0,10)); self._cb.bind("<<ComboboxSelected>>",self._on_sel)
        self._lbl_info=tk.Label(fc,text="Selecciona un producto",font=F["body_sm"],
            fg=C["txt_m"],bg=C["bg"],wraplength=260,justify="left",padx=14,pady=12)
        self._lbl_info.pack(fill="x",pady=(0,12))
        tk.Label(fc,text="Cantidad a despachar *",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(anchor="w")
        self._vq=tk.StringVar(value="1")
        tk.Entry(fc,textvariable=self._vq,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
            relief="flat",font=("Segoe UI",18,"bold"),justify="center",
            highlightbackground=C["border"],highlightthickness=1).pack(fill="x",pady=(4,10),ipady=10)
        tk.Label(fc,text="Notas / Destino",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(anchor="w")
        self._vn=tk.StringVar()
        tk.Entry(fc,textvariable=self._vn,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
            relief="flat",font=F["body"],highlightbackground=C["border"],highlightthickness=1
            ).pack(fill="x",pady=(4,16),ipady=7)
        self._lbl_err=tk.Label(fc,text="",font=F["body_sm"],fg=C["red"],bg=C["card"]); self._lbl_err.pack()
        btn=tk.Button(fc,text="REGISTRAR SALIDA",command=self._register,
            bg=C["red"],fg="#ffffff",activebackground="#dc2626",
            font=F["btn"],relief="flat",cursor="hand2",pady=10)
        btn.pack(fill="x",pady=(6,0))
        rc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1)
        rc.grid(row=0,column=1,sticky="nsew")
        tk.Label(rc,text="Salidas Recientes",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",padx=16,pady=(14,8))
        self._tree=JCTreeview(rc,height=22,columns=[
            {"id":"fecha","label":"FECHA/HORA","width":140,"stretch":False},
            {"id":"code", "label":"CÓDIGO",    "width":90, "stretch":False},
            {"id":"desc", "label":"PRODUCTO",  "width":170},
            {"id":"qty",  "label":"CANT.",     "width":55, "stretch":False,"anchor":"center"},
            {"id":"user", "label":"USUARIO",   "width":110,"stretch":False},
            {"id":"notes","label":"NOTAS",     "width":120},
        ],bg=C["card"]); self._tree.pack(fill="both",expand=True,padx=12,pady=(0,12))
        def sort_cb(col,order): self._sort_by=col; self._sort_order=order; self._load_recent()
        self._tree.set_sort_callback(sort_cb)

    def refresh(self): self._load_recent()

    def _search(self):
        try: results=self.api.get_products(search=self._vs.get().strip())
        except Exception as e: self._lbl_err.configure(text=str(e)); return
        self._cache=results
        if results:
            self._cb["values"]=[r["code"]+" — "+r["description"] for r in results]
            self._cb.current(0); self._on_sel(None)
        else: self._cb["values"]=["Sin resultados"]

    def _on_sel(self,_):
        idx=self._cb.current()
        if idx<0 or not self._cache: return
        p=self._cache[idx]; self._sel_prod=p
        color=C["red"] if p["stock"]==0 else C["orange"] if p["stock"]<=p["min_stock"] else C["txt_b"]
        self._lbl_info.configure(fg=color,
            text="Código: "+p["code"]+"\nStock disponible: "+str(p["stock"])+" "+p["unit"])

    def _register(self):
        self._lbl_err.configure(text="")
        if not self._sel_prod: self._lbl_err.configure(text="Selecciona un producto primero."); return
        try: qty=int(self._vq.get()); assert qty>0
        except: self._lbl_err.configure(text="Cantidad debe ser entero positivo."); return
        if self._sel_prod["stock"]<qty:
            self._lbl_err.configure(text="Stock insuficiente. Disponible: "+str(self._sel_prod["stock"])); return
        ok=self.api.add_movement(self._sel_prod["id"],"salida",qty,
            self._vn.get().strip() or "Salida",session.get_user_id())
        if ok:
            messagebox.showinfo("Salida registrada",
                "Se despacharon "+str(qty)+" "+self._sel_prod["unit"]+" de "+self._sel_prod["description"])
            self._vs.set(""); self._vq.set("1"); self._vn.set("")
            self._cb["values"]=[]; self._cb.set(""); self._sel_prod=None
            self._lbl_info.configure(text="Selecciona un producto",fg=C["txt_m"]); self._load_recent()
        else: self._lbl_err.configure(text="Stock insuficiente o error de servidor.")

    def _load_recent(self):
        self._tree.clear()
        try:
            for r in self.api.get_movements(limit=60,mtype="salida",
                    sort_by=self._sort_by,sort_order=self._sort_order):
                self._tree.insert((r["created_at"][:16],r["code"],r["description"],
                    r["quantity"],r["user_name"],r.get("notes","")))
        except Exception as e: self._lbl_err.configure(text=str(e))
