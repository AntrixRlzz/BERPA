"""
client/views/scanner.py – UI JC Portal para Scanner ONLINE.
LÓGICA INTACTA: api.get_product_by_code(), api.add_movement()
"""
import tkinter as tk
from datetime import datetime
from config import C, F
from views.widgets import JCTreeview, BtnPrimary, BtnSecondary
import session


class ScannerView(tk.Frame):
    def __init__(self, parent, api):
        super().__init__(parent, bg=C["bg"])
        self.api=api; self._found=None; self._build()
        self.after(200, lambda: self._entry_scan.focus_set())

    def _build(self):
        body=tk.Frame(self,bg=C["bg"]); body.pack(fill="both",expand=True,padx=20,pady=16)
        body.columnconfigure(0,weight=1); body.columnconfigure(1,weight=2)
        lc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=20)
        lc.grid(row=0,column=0,sticky="nsew",padx=(0,10))
        tk.Label(lc,text="Scanner de Códigos",font=F["subtitle"],fg=C["blue"],bg=C["card"]).pack(anchor="w",pady=(0,14))
        tk.Label(lc,text="SCAN",font=("Consolas",32,"bold"),fg=C["border"],bg=C["card"]).pack()
        tk.Label(lc,text="Apunta el scanner o escribe el código:",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(pady=(8,4))
        self._vc=tk.StringVar()
        self._entry_scan=tk.Entry(lc,textvariable=self._vc,bg=C["bg"],fg=C["blue"],
            insertbackground=C["blue"],relief="flat",font=("Consolas",20,"bold"),width=18,
            justify="center",highlightbackground=C["blue"],highlightthickness=2)
        self._entry_scan.pack(pady=(4,8),ipady=10)
        self._entry_scan.bind("<Return>",lambda e:self._scan())
        BtnPrimary(lc,"BUSCAR / ESCANEAR",command=self._scan).pack(fill="x",pady=(4,12))
        self._lbl_st=tk.Label(lc,text="",font=F["body_sm"],fg=C["txt_m"],bg=C["card"],wraplength=240); self._lbl_st.pack()
        tk.Frame(lc,height=1,bg=C["border"]).pack(fill="x",pady=12)
        tk.Label(lc,text="Acción rápida:",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(anchor="w")
        self._vact=tk.StringVar(value="ver")
        for txt,val in [("Solo consultar","ver"),("Registrar entrada","entrada"),("Registrar salida","salida")]:
            tk.Radiobutton(lc,text=txt,variable=self._vact,value=val,
                bg=C["card"],fg=C["txt_b"],selectcolor=C["bg"],
                activebackground=C["card"],font=F["body_sm"]).pack(anchor="w")
        qr=tk.Frame(lc,bg=C["card"]); qr.pack(fill="x",pady=(8,0))
        tk.Label(qr,text="Cantidad:",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(side="left")
        self._vq=tk.StringVar(value="1")
        tk.Entry(qr,textvariable=self._vq,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
            relief="flat",font=F["body"],width=6,highlightbackground=C["border"],
            highlightthickness=1,justify="center").pack(side="left",padx=(6,0),ipady=5)
        rc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=20)
        rc.grid(row=0,column=1,sticky="nsew")
        tk.Label(rc,text="Información del Producto",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,12))
        self._pc=tk.Frame(rc,bg=C["bg"],highlightbackground=C["border"],highlightthickness=1,padx=14,pady=14)
        self._pc.pack(fill="x",pady=(0,12))
        self._lbl_code=tk.Label(self._pc,text="—",font=("Consolas",14,"bold"),fg=C["blue"],bg=C["bg"]); self._lbl_code.pack(anchor="w")
        self._lbl_name=tk.Label(self._pc,text="Escanea un producto",font=F["subtitle"],fg=C["txt_h"],bg=C["bg"],wraplength=380,justify="left"); self._lbl_name.pack(anchor="w",pady=(4,0))
        g=tk.Frame(self._pc,bg=C["bg"]); g.pack(fill="x",pady=(12,0))
        self._info_v={}
        for i,(lbl,key) in enumerate([("Categoría","category"),("Ubicación","location"),("Unidad","unit"),("Mínimo","min_stock")]):
            tk.Label(g,text=lbl+":",font=F["caption"],fg=C["txt_m"],bg=C["bg"]).grid(row=i//2,column=(i%2)*2,sticky="w",pady=3)
            v=tk.StringVar(value="—"); self._info_v[key]=v
            tk.Label(g,textvariable=v,font=F["body_sm"],fg=C["txt_b"],bg=C["bg"]).grid(row=i//2,column=(i%2)*2+1,sticky="w",padx=(4,20),pady=3)
        sf=tk.Frame(self._pc,bg=C["bg"]); sf.pack(fill="x",pady=(12,0))
        tk.Label(sf,text="Stock actual:",font=F["body_sm"],fg=C["txt_s"],bg=C["bg"]).pack(side="left")
        self._lbl_stk=tk.Label(sf,text="—",font=("Segoe UI",28,"bold"),fg=C["green"],bg=C["bg"]); self._lbl_stk.pack(side="left",padx=10)
        self._lbl_unit=tk.Label(sf,text="",font=F["body_sm"],fg=C["txt_s"],bg=C["bg"]); self._lbl_unit.pack(side="left")
        tk.Frame(rc,height=1,bg=C["border"]).pack(fill="x",pady=10)
        tk.Label(rc,text="Historial de sesión",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,6))
        self._tree=JCTreeview(rc,height=9,columns=[
            {"id":"hora",  "label":"HORA",      "width":70, "stretch":False},
            {"id":"code",  "label":"CÓDIGO",    "width":90, "stretch":False},
            {"id":"desc",  "label":"PRODUCTO",  "width":170},
            {"id":"accion","label":"ACCIÓN",    "width":80, "stretch":False},
            {"id":"qty",   "label":"CANT.",     "width":55, "stretch":False,"anchor":"center"},
            {"id":"result","label":"RESULTADO", "width":110,"stretch":False},
        ],bg=C["card"]); self._tree.pack(fill="both",expand=True)
        self._tree.enable_local_sort()
        self._tree.tag_configure("ok",    foreground=C["green"])
        self._tree.tag_configure("error", foreground=C["red"])

    def _scan(self):
        code=self._vc.get().strip().upper()
        if not code: return
        hora=datetime.now().strftime("%H:%M:%S")
        try: product=self.api.get_product_by_code(code)
        except Exception as e:
            self._lbl_st.configure(text="Error: "+str(e),fg=C["red"]); return
        if not product:
            self._lbl_st.configure(text="Código "+code+" no encontrado.",fg=C["red"])
            self._lbl_code.configure(text=code); self._lbl_name.configure(text="No encontrado",fg=C["red"])
            self._lbl_stk.configure(text="—",fg=C["txt_m"])
            self._tree.insert((hora,code,"No encontrado","—","—","Error"),tags=("error",))
            self._vc.set(""); return
        self._found=product; self._disp(product)
        action=self._vact.get(); result="Consultado"
        if action in ("entrada","salida"):
            try: qty=int(self._vq.get()); assert qty>0
            except: qty=1
            ok=self.api.add_movement(product["id"],action,qty,"Scanner: "+action,session.get_user_id())
            if ok:
                result=action.capitalize()+" x"+str(qty)
                try: upd=self.api.get_product_by_code(code)
                except: upd=None
                if upd: self._disp(upd); self._found=upd
            else: result="Sin stock"
        tag="ok" if result!="Sin stock" else "error"
        self._tree.insert((hora,product["code"],product["description"][:22],action,self._vq.get(),result),tags=(tag,))
        self._lbl_st.configure(text="Encontrado: "+product["description"],fg=C["green"])
        self._vc.set(""); self._entry_scan.focus_set()

    def _disp(self,p):
        self._lbl_code.configure(text=p["code"])
        self._lbl_name.configure(text=p["description"],fg=C["txt_h"])
        for k,v in self._info_v.items(): v.set(str(p.get(k,"—")))
        color=C["red"] if p["stock"]==0 else C["orange"] if p["stock"]<=p["min_stock"] else C["green"]
        self._lbl_stk.configure(text=str(p["stock"]),fg=color)
        self._lbl_unit.configure(text=p["unit"])
