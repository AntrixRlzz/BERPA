"""
client/views/data_view.py – UI JC Portal para Datos ONLINE.
LÓGICA INTACTA: api.get_products(), api.get_movements(), api.add_product()
"""
import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime
from config import C, F
from views.widgets import BtnPrimary, BtnSecondary
import session


class DataView(tk.Frame):
    def __init__(self, parent, api):
        super().__init__(parent, bg=C["bg"])
        self.api=api; self._build()

    def _build(self):
        body=tk.Frame(self,bg=C["bg"]); body.pack(fill="both",expand=True,padx=20,pady=16)
        body.columnconfigure(0,weight=1); body.columnconfigure(1,weight=1)
        ec=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=20)
        ec.grid(row=0,column=0,sticky="nsew",padx=(0,10))
        tk.Label(ec,text="Exportar Datos",font=F["subtitle"],fg=C["green"],bg=C["card"]).pack(anchor="w",pady=(0,16))
        for txt,cmd in [("Inventario completo (CSV)",self._exp_inv),("Movimientos históricos (CSV)",self._exp_mov)]:
            fr=tk.Frame(ec,bg=C["card"],highlightbackground=C["border"],highlightthickness=1); fr.pack(fill="x",pady=5)
            tk.Label(fr,text="  "+txt,font=F["body"],fg=C["txt_b"],bg=C["card"]).pack(side="left",pady=10)
            BtnSecondary(fr,"Exportar",command=cmd).pack(side="right",padx=10,pady=8)
        ic=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=20,pady=20)
        ic.grid(row=0,column=1,sticky="nsew",padx=(10,0))
        tk.Label(ic,text="Importar Datos",font=F["subtitle"],fg=C["blue"],bg=C["card"]).pack(anchor="w",pady=(0,10))
        tk.Label(ic,text="Formato CSV: code, description, category, location, unit, stock, min_stock",
            font=F["body_sm"],fg=C["txt_s"],bg=C["card"],wraplength=280,justify="left").pack(anchor="w",pady=(0,14))
        fmt=tk.Frame(ic,bg=C["bg"],highlightbackground=C["border"],highlightthickness=1,padx=12,pady=10); fmt.pack(fill="x",pady=(0,14))
        tk.Label(fmt,text="Ejemplo:",font=F["body_sm"],fg=C["txt_h"],bg=C["bg"]).pack(anchor="w")
        tk.Label(fmt,text="SM-0001,BROCA PDC,Brocas,Piso,piezas,10,3",
            font=("Consolas",9),fg=C["green"],bg=C["bg"]).pack(anchor="w",pady=(4,0))
        BtnPrimary(ic,"Importar productos desde CSV",command=self._imp_csv).pack(fill="x",pady=(0,8))
        lc=tk.Frame(body,bg=C["card"],highlightbackground=C["border"],highlightthickness=1,padx=14,pady=14)
        lc.grid(row=1,column=0,columnspan=2,sticky="ew",pady=(12,0))
        tk.Label(lc,text="Log de operaciones",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",pady=(0,6))
        self._log=tk.Text(lc,bg=C["bg"],fg=C["txt_b"],font=("Consolas",9),relief="flat",height=8,
            highlightbackground=C["border"],highlightthickness=1)
        self._log.pack(fill="x"); self._log.configure(state="disabled")
        self._write_log("Sistema listo para importar/exportar via API.")

    def _write_log(self,msg):
        ts=datetime.now().strftime("%H:%M:%S")
        self._log.configure(state="normal"); self._log.insert("end","["+ts+"] "+msg+chr(10))
        self._log.see("end"); self._log.configure(state="disabled")

    def _exp_inv(self):
        path=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")],initialfile="inventario.csv")
        if not path: return
        import csv
        try:
            prods=self.api.get_products(); skip={"image_path"}
            with open(path,"w",newline="",encoding="utf-8-sig") as f:
                if prods:
                    keys=[k for k in prods[0].keys() if k not in skip]
                    w=csv.DictWriter(f,fieldnames=keys,extrasaction="ignore"); w.writeheader(); w.writerows(prods)
            self._write_log("Inventario exportado: "+str(len(prods))+" productos -> "+path)
            messagebox.showinfo("Exportado",str(len(prods))+" productos exportados.")
        except Exception as e: self._write_log("Error: "+str(e))

    def _exp_mov(self):
        path=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")],initialfile="movimientos.csv")
        if not path: return
        import csv
        try:
            rows=self.api.get_movements(limit=100000)
            with open(path,"w",newline="",encoding="utf-8-sig") as f:
                if rows: w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
            self._write_log("Movimientos exportados: "+str(len(rows))+" registros -> "+path)
            messagebox.showinfo("Exportado",str(len(rows))+" movimientos exportados.")
        except Exception as e: self._write_log("Error: "+str(e))

    def _imp_csv(self):
        if not session.is_admin(): messagebox.showerror("Sin permiso","Solo administradores."); return
        path=filedialog.askopenfilename(filetypes=[("CSV","*.csv")])
        if not path: return
        import csv; ok=err=0
        with open(path,newline="",encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                try:
                    success=self.api.add_product(
                        code=row["code"].strip().upper(),description=row["description"].strip(),
                        category=row.get("category","Otros").strip(),location=row.get("location","Bodega 1").strip(),
                        unit=row.get("unit","piezas").strip(),stock=int(row.get("stock",0) or 0),
                        min_stock=int(row.get("min_stock",5) or 5))
                    if success: ok+=1
                    else: err+=1
                except: err+=1
        self._write_log("CSV importado: "+str(ok)+" OK, "+str(err)+" errores -> "+path)
        messagebox.showinfo("Importación completada","Importados: "+str(ok)+chr(10)+"Errores/duplicados: "+str(err))
