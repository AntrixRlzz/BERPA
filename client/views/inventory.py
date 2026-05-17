"""
client/views/inventory.py – UI JC Portal para Inventario ONLINE.
LÓGICA INTACTA: api.get_products(), api.add_product(), api.update_product(), api.delete_product()
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
from config import C, F, DEFAULT_CATEGORIES, DEFAULT_LOCATIONS, DEFAULT_UNITS
from config import SHELF_LETTERS, SHELF_NUMBERS, SHELF_NONE, IMAGE_TYPES
from views.widgets import JCTreeview, BtnPrimary, BtnDanger, BtnSecondary, card_frame
import session


class InventoryView(tk.Frame):
    COLS = [
        {"id":"code",        "label":"CÓDIGO",      "width":100,"stretch":False},
        {"id":"description", "label":"DESCRIPCIÓN",  "width":200},
        {"id":"category",    "label":"CATEGORÍA",    "width":110,"stretch":False},
        {"id":"location",    "label":"UBICACIÓN",    "width":120,"stretch":False},
        {"id":"shelf",       "label":"ANAQUEL",      "width":70, "stretch":False,"anchor":"center"},
        {"id":"unit",        "label":"UNIDAD",       "width":65, "stretch":False,"anchor":"center"},
        {"id":"stock",       "label":"STOCK",        "width":60, "stretch":False,"anchor":"center"},
        {"id":"min_stock",   "label":"MÍNIMO",       "width":60, "stretch":False,"anchor":"center"},
        {"id":"status",      "label":"ESTADO",       "width":85, "stretch":False,"anchor":"center"},
    ]
    def __init__(self, parent, api):
        super().__init__(parent, bg=C["bg"])
        self.api = api; self._sel_id = None
        self._sort_by = "description"; self._sort_order = "asc"
        self._build(); self._load()

    def _build(self):
        hdr = tk.Frame(self, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        hdr.pack(fill="x", padx=20, pady=(16,8))
        ih = tk.Frame(hdr, bg=C["card"]); ih.pack(fill="x", padx=16, pady=12)
        tk.Label(ih, text="Inventario de Productos", font=F["subtitle"], fg=C["txt_h"], bg=C["card"]).pack(side="left")
        bf = tk.Frame(ih, bg=C["card"]); bf.pack(side="right")
        if session.is_admin():
            BtnPrimary(bf, "Nuevo producto", command=self._new).pack(side="left", padx=(0,8))
        self._btn_e = BtnSecondary(bf, "Editar", command=self._edit, state="disabled")
        self._btn_e.pack(side="left", padx=(0,6))
        if session.is_admin():
            self._btn_d = BtnDanger(bf, "Eliminar", command=self._delete, state="disabled")
            self._btn_d.pack(side="left")
        tb = tk.Frame(self, bg=C["bg"]); tb.pack(fill="x", padx=20, pady=(0,8))
        tk.Label(tb, text="🔍", font=("Segoe UI",12), fg=C["txt_s"], bg=C["bg"]).pack(side="left")
        self._vs = tk.StringVar(); self._vs.trace_add("write", lambda *_: self._load())
        tk.Entry(tb, textvariable=self._vs, bg=C["card"], fg=C["txt_b"],
            insertbackground=C["txt_b"], relief="flat", font=F["body"], width=32,
            highlightbackground=C["border"], highlightthickness=1
            ).pack(side="left", ipady=6, padx=(4,14))
        tk.Label(tb, text="Categoría:", font=F["body_sm"], fg=C["txt_s"], bg=C["bg"]).pack(side="left")
        self._vc = tk.StringVar(value="Todas")
        cb = ttk.Combobox(tb, textvariable=self._vc, values=["Todas"]+DEFAULT_CATEGORIES,
            style="JC.TCombobox", state="readonly", width=14)
        cb.pack(side="left", padx=(4,0)); cb.bind("<<ComboboxSelected>>", lambda e: self._load())
        self._lbl_n = tk.Label(tb, text="", font=F["body_sm"], fg=C["txt_s"], bg=C["bg"])
        self._lbl_n.pack(side="right")
        tc = tk.Frame(self, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
        tc.pack(fill="both", expand=True, padx=20, pady=(0,16))
        self._tree = JCTreeview(tc, columns=self.COLS, height=22, bg=C["card"])
        self._tree.pack(fill="both", expand=True, padx=12, pady=12)
        self._tree.tag_configure("ok",       foreground=C["green"])
        self._tree.tag_configure("warning",  foreground=C["orange"])
        self._tree.tag_configure("critical", foreground=C["red"])
        self._tree.bind_select(self._on_sel)
        self._tree.bind_double(lambda e: self._edit())
        sort_map = {"code":"code","description":"description","category":"category",
                    "location":"location","unit":"unit","stock":"stock","min_stock":"min_stock"}
        def sort_cb(col, order):
            self._sort_by=sort_map.get(col,"description"); self._sort_order=order; self._load()
        self._tree.set_sort_callback(sort_cb)

    def refresh(self): self._load()

    def _load(self, *_):
        self._tree.clear()
        try:
            cat = self._vc.get() if hasattr(self,"_vc") else "Todas"
            prods = self.api.get_products(search=self._vs.get().strip(),
                sort_by=self._sort_by, sort_order=self._sort_order,
                category="" if cat=="Todas" else cat)
        except Exception as e: self._lbl_n.configure(text=f"Error: {e}"); return
        for p in prods:
            shelf = f"{p['shelf_letter']}-{p['shelf_number']}" if p.get("shelf_letter") and p.get("shelf_number") else SHELF_NONE
            if p["stock"]==0:             status,tag="● Agotado","critical"
            elif p["stock"]<=p["min_stock"]: status,tag="● Bajo","warning"
            else:                         status,tag="● OK","ok"
            self._tree.insert((p["code"],p["description"],p["category"],p["location"],
                shelf,p["unit"],p["stock"],p["min_stock"],status), tags=(tag,))
        self._lbl_n.configure(text=f"{len(prods)} productos")
        self._sel_id = None; self._upd_btns()

    def _on_sel(self, _):
        v = self._tree.get_selected()
        if v:
            p = self.api.get_product_by_code(v[0])
            self._sel_id = p["id"] if p else None
        self._upd_btns()

    def _upd_btns(self):
        s = "normal" if self._sel_id else "disabled"
        self._btn_e.configure(state=s)
        if session.is_admin() and hasattr(self,"_btn_d"): self._btn_d.configure(state=s)

    def _new(self): ProductForm(self, self.api, None, self._load)
    def _edit(self):
        if self._sel_id: ProductForm(self, self.api, self._sel_id, self._load)
    def _delete(self):
        if not self._sel_id: return
        p = self.api.get_product(self._sel_id)
        if p and messagebox.askyesno("Eliminar", f'¿Eliminar "{p["description"]}"?'):
            self.api.delete_product(self._sel_id); self._sel_id = None; self._load()


class ProductForm(tk.Toplevel):
    def __init__(self, parent, api, pid, on_save):
        super().__init__(parent); self.api=api; self.pid=pid; self.on_save=on_save
        self.prod=api.get_product(pid) if pid else None; self._img_ref=None
        self.title("Editar producto" if pid else "Nuevo producto")
        self.configure(bg=C["bg"]); self.resizable(False,False); self.grab_set()
        w,h=560,600; sw,sh=self.winfo_screenwidth(),self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}"); self._build()
        if self.prod: self._pop()

    def _ent(self, par, label, row):
        tk.Label(par, text=label, font=F["body_sm"], fg=C["txt_s"], bg=C["card"]).grid(row=row, column=0, sticky="w", pady=(10,0))
        v=tk.StringVar()
        tk.Entry(par, textvariable=v, bg=C["bg"], fg=C["txt_b"], insertbackground=C["txt_b"],
            relief="flat", font=F["body"], width=32, highlightbackground=C["border"], highlightthickness=1
            ).grid(row=row, column=1, sticky="ew", padx=(10,0), pady=(10,0), ipady=6)
        return v

    def _cmb(self, par, label, values, row):
        tk.Label(par, text=label, font=F["body_sm"], fg=C["txt_s"], bg=C["card"]).grid(row=row, column=0, sticky="w", pady=(10,0))
        v=tk.StringVar()
        ttk.Combobox(par, textvariable=v, values=values, style="JC.TCombobox", state="readonly", width=30
            ).grid(row=row, column=1, sticky="ew", padx=(10,0), pady=(10,0), ipady=4)
        return v

    def _build(self):
        main=tk.Frame(self,bg=C["card"],padx=24,pady=20,highlightbackground=C["border"],highlightthickness=1)
        main.pack(fill="both",expand=True,padx=16,pady=16); main.columnconfigure(1,weight=1)
        tk.Label(main,text="Editar producto" if self.pid else "Nuevo producto",
            font=F["subtitle"],fg=C["txt_h"],bg=C["card"]).grid(row=0,column=0,columnspan=2,sticky="w",pady=(0,12))
        self._vc=self._ent(main,"Código *",1); self._vd=self._ent(main,"Descripción *",2)
        self._vcat=self._cmb(main,"Categoría *",DEFAULT_CATEGORIES,3)
        self._vloc=self._cmb(main,"Ubicación *",DEFAULT_LOCATIONS,4)
        self._vunt=self._cmb(main,"Unidad *",DEFAULT_UNITS,5)
        self._vst=self._ent(main,"Stock inicial",6); self._vmn=self._ent(main,"Stock mínimo",7)
        tk.Label(main,text="Anaquel",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).grid(row=8,column=0,sticky="w",pady=(10,0))
        sf=tk.Frame(main,bg=C["card"]); sf.grid(row=8,column=1,sticky="ew",padx=(10,0),pady=(10,0))
        self._vsl=tk.StringVar(); self._vsn=tk.StringVar()
        tk.Label(sf,text="Letra:",font=F["body_sm"],fg=C["txt_m"],bg=C["card"]).pack(side="left")
        ttk.Combobox(sf,textvariable=self._vsl,values=[SHELF_NONE]+SHELF_LETTERS,style="JC.TCombobox",state="readonly",width=5).pack(side="left",padx=(4,12))
        tk.Label(sf,text="Pos.:",font=F["body_sm"],fg=C["txt_m"],bg=C["card"]).pack(side="left")
        ttk.Combobox(sf,textvariable=self._vsn,values=[SHELF_NONE]+SHELF_NUMBERS,style="JC.TCombobox",state="readonly",width=5).pack(side="left",padx=(4,0))
        tk.Label(main,text="Imagen",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).grid(row=9,column=0,sticky="nw",pady=(12,0))
        ir=tk.Frame(main,bg=C["card"]); ir.grid(row=9,column=1,sticky="ew",padx=(10,0),pady=(12,0))
        self._vi=tk.StringVar()
        tk.Entry(ir,textvariable=self._vi,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
            relief="flat",font=F["body_sm"],width=26,highlightbackground=C["border"],highlightthickness=1
            ).pack(side="left",ipady=5,padx=(0,6))
        BtnSecondary(ir,"📷 Elegir",command=self._pick_img).pack(side="left")
        self._lbl_err=tk.Label(main,text="",font=F["body_sm"],fg=C["red"],bg=C["card"])
        self._lbl_err.grid(row=10,column=0,columnspan=2,pady=(10,0))
        br=tk.Frame(main,bg=C["card"]); br.grid(row=11,column=0,columnspan=2,pady=(16,4),sticky="e")
        BtnSecondary(br,"Cancelar",command=self.destroy).pack(side="left",padx=(0,8))
        BtnPrimary(br,"Guardar",command=self._save).pack(side="left")

    def _pop(self):
        p=self.prod
        self._vc.set(p["code"]); self._vd.set(p["description"])
        self._vcat.set(p["category"]); self._vloc.set(p["location"]); self._vunt.set(p["unit"])
        self._vst.set(str(p["stock"])); self._vmn.set(str(p["min_stock"]))
        self._vsl.set(p.get("shelf_letter") or SHELF_NONE); self._vsn.set(p.get("shelf_number") or SHELF_NONE)
        self._vi.set(p.get("image_path") or "")

    def _pick_img(self):
        path=filedialog.askopenfilename(filetypes=IMAGE_TYPES)
        if path: self._vi.set(path)

    def _save(self):
        code=self._vc.get().strip().upper(); desc=self._vd.get().strip()
        cat=self._vcat.get(); loc=self._vloc.get(); unit=self._vunt.get()
        if not all([code,desc,cat,loc,unit]):
            self._lbl_err.configure(text="Completa todos los campos obligatorios."); return
        try: stock=int(self._vst.get() or 0); minst=int(self._vmn.get() or 0)
        except: self._lbl_err.configure(text="Stock y mínimo deben ser números enteros."); return
        ip=self._vi.get().strip() or None
        sl=self._vsl.get(); sl=sl if sl!=SHELF_NONE else None
        sn=self._vsn.get(); sn=sn if sn!=SHELF_NONE else None
        if self.pid: ok=self.api.update_product(self.pid,code,desc,cat,loc,unit,stock,minst,ip,sl,sn)
        else:        ok=self.api.add_product(code,desc,cat,loc,unit,stock,minst,ip,sl,sn)
        if ok: self.on_save(); self.destroy()
        else:  self._lbl_err.configure(text=f'El código "{code}" ya existe o error de servidor.')
