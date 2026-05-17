"""
client/views/labels.py – UI JC Portal para Etiquetas ONLINE.
LÓGICA INTACTA: api.get_products(), api.get_product_by_code()
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from config import C, F
from views.widgets import JCTreeview, BtnPrimary, BtnSecondary


class LabelsView(tk.Frame):
    def __init__(self, parent, api):
        super().__init__(parent, bg=C["bg"])
        self.api=api; self._queue=[]; self._sel=None
        self._build(); self._load()

    def _build(self):
        body=tk.Frame(self,bg=C["bg"]); body.pack(fill="both",expand=True,padx=20,pady=16)
        body.columnconfigure(0,weight=2); body.columnconfigure(1,weight=3)
        lc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=14,pady=14)
        lc.grid(row=0,column=0,sticky="nsew",padx=(0,10))
        tk.Label(lc,text="Selección de productos",font=F["subtitle"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,10))
        self._vs=tk.StringVar(); self._vs.trace_add("write",lambda *a:self._load())
        tk.Entry(lc,textvariable=self._vs,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
            relief="flat",font=F["body"],highlightbackground=C["border"],highlightthickness=1
            ).pack(fill="x",pady=(0,6),ipady=6)
        self._tp=JCTreeview(lc,height=14,columns=[
            {"id":"code","label":"CÓDIGO",  "width":95,"stretch":False},
            {"id":"desc","label":"PRODUCTO","width":150},
        ],bg=C["card"]); self._tp.pack(fill="both",expand=True,pady=(0,8))
        self._tp.enable_local_sort(); self._tp.bind_select(self._on_sel)
        br=tk.Frame(lc,bg=C["card"]); br.pack(fill="x")
        BtnPrimary(br,"Agregar",command=self._add).pack(side="left",padx=(0,6))
        BtnSecondary(br,"Quitar",command=self._remove).pack(side="left")
        rc=tk.Frame(body,bg=C["bg"]); rc.grid(row=0,column=1,sticky="nsew")
        oc=tk.Frame(rc,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=14,pady=10)
        oc.pack(fill="x",pady=(0,10))
        r2=tk.Frame(oc,bg=C["card"]); r2.pack(fill="x")
        tk.Label(r2,text="Tamaño:",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(side="left")
        self._vsz=tk.StringVar(value="60x40 mm")
        ttk.Combobox(r2,textvariable=self._vsz,values=["50x25 mm","60x40 mm","100x50 mm"],
            style="JC.TCombobox",state="readonly",width=12).pack(side="left",padx=(4,14))
        tk.Label(r2,text="Copias:",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]).pack(side="left")
        self._vcp=tk.StringVar(value="1")
        tk.Spinbox(r2,from_=1,to=50,textvariable=self._vcp,bg=C["bg"],fg=C["txt_b"],
            relief="flat",width=5,font=F["body"]).pack(side="left",padx=(4,14))
        BtnPrimary(r2,"Previsualizar",command=self._preview).pack(side="right",padx=(6,0))
        BtnSecondary(r2,"Exportar TXT",command=self._export).pack(side="right")
        qc=tk.Frame(rc,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=14,pady=12)
        qc.pack(fill="x",pady=(0,10))
        tk.Label(qc,text="Cola de impresión",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,6))
        self._tq=JCTreeview(qc,height=4,columns=[
            {"id":"code",  "label":"CÓDIGO",  "width":90, "stretch":False},
            {"id":"desc",  "label":"PRODUCTO","width":200},
            {"id":"copies","label":"COPIAS",  "width":55, "stretch":False,"anchor":"center"},
        ],bg=C["card"]); self._tq.pack(fill="both",expand=True)
        self._tq.enable_local_sort()
        pvc=tk.Frame(rc,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=14,pady=12)
        pvc.pack(fill="both",expand=True)
        tk.Label(pvc,text="Previsualización",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,6))
        self._prev=tk.Text(pvc,bg=C["bg"],fg=C["txt_b"],font=("Consolas",10),
            relief="flat",wrap="none",highlightbackground=C["border"],highlightthickness=1)
        self._prev.pack(fill="both",expand=True)
        self._prev.insert("1.0","Agrega productos y presiona Previsualizar")
        self._prev.configure(state="disabled")

    def _load(self,*a):
        self._tp.clear()
        try:
            for p in self.api.get_products(search=self._vs.get()):
                self._tp.insert((p["code"],p["description"]))
        except Exception: pass

    def _on_sel(self,_):
        v=self._tp.get_selected()
        if v:
            try: self._sel=self.api.get_product_by_code(v[0])
            except Exception: pass

    def _add(self):
        if not self._sel: messagebox.showwarning("Sin selección","Selecciona un producto."); return
        p=self._sel
        if any(q["code"]==p["code"] for q in self._queue):
            messagebox.showinfo("Ya está",p["description"]+" ya en cola."); return
        try: copies=int(self._vcp.get())
        except Exception: copies=1
        self._queue.append({"code":p["code"],"description":p["description"],
            "location":p.get("location",""),"copies":copies,"product":p})
        self._tq.clear()
        for q in self._queue: self._tq.insert((q["code"],q["description"],q["copies"]))

    def _remove(self):
        v=self._tq.get_selected()
        if not v: return
        self._queue=[q for q in self._queue if q["code"]!=v[0]]
        self._tq.clear()
        for q in self._queue: self._tq.insert((q["code"],q["description"],q["copies"]))

    def _make_label(self,p,size):
        w=44; bar=chr(9612)+chr(9617)
        return ["+"+"-"*w+"+","| "+(bar*11)[:w-1]+"|","| "+p["code"].center(w-2)+" |",
            "|"+"-"*w+"|","| "+p["description"][:w-2].ljust(w-2)+" |",
            "| "+("  "+p.get("location","")+" - "+size)[:w-2].ljust(w-2)+" |",
            "+"+"-"*w+"+",""]

    def _preview(self):
        if not self._queue: messagebox.showwarning("Vacía","Agrega productos primero."); return
        lines=[]
        for item in self._queue:
            for _ in range(item["copies"]): lines+=self._make_label(item["product"],self._vsz.get())
        self._prev.configure(state="normal"); self._prev.delete("1.0","end")
        self._prev.insert("1.0",chr(10).join(lines)); self._prev.configure(state="disabled")

    def _export(self):
        if not self._queue: messagebox.showwarning("Vacía","Agrega productos primero."); return
        path=filedialog.asksaveasfilename(defaultextension=".txt",filetypes=[("Texto","*.txt")],initialfile="etiquetas.txt")
        if not path: return
        lines=[]
        for item in self._queue:
            for _ in range(item["copies"]): lines+=self._make_label(item["product"],self._vsz.get())
        with open(path,"w",encoding="utf-8") as f: f.write(chr(10).join(lines))
        messagebox.showinfo("Exportado","Etiquetas guardadas en: "+path)
