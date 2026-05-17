"""
client/views/reports.py – UI JC Portal para Reportes ONLINE.
LÓGICA INTACTA: api.get_movements_filtered(), exportación CSV
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, timedelta
import matplotlib; matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from config import C, F, CHART_COLORS
from views.widgets import JCTreeview, BtnPrimary, BtnSecondary


class ReportsView(tk.Frame):
    def __init__(self,parent,api):
        super().__init__(parent,bg=C["bg"])
        self.api=api; self._figs=[]; self._data=[]
        self._sort_by="created_at"; self._sort_order="desc"
        self.bind("<Destroy>",self._on_destroy); self._build(); self._generate()

    def _build(self):
        fc=tk.Frame(self,bg=C["card"],highlightbackground=C["border"],highlightthickness=1)
        fc.pack(fill="x",padx=20,pady=(16,10))
        row=tk.Frame(fc,bg=C["card"]); row.pack(fill="x",padx=16,pady=12)
        def lbl(t): return tk.Label(row,text=t,font=F["body_sm"],fg=C["txt_s"],bg=C["card"])
        def ent(v,w=12):
            e=tk.Entry(row,textvariable=v,bg=C["bg"],fg=C["txt_b"],insertbackground=C["txt_b"],
                relief="flat",font=F["body"],width=w,highlightbackground=C["border"],highlightthickness=1); return e
        lbl("Desde:").pack(side="left")
        self._vf=tk.StringVar(value=(date.today()-timedelta(days=30)).strftime("%Y-%m-%d"))
        ent(self._vf,12).pack(side="left",ipady=6,padx=(4,14))
        lbl("Hasta:").pack(side="left")
        self._vt=tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        ent(self._vt,12).pack(side="left",ipady=6,padx=(4,14))
        lbl("Tipo:").pack(side="left")
        self._vtp=tk.StringVar(value="Todos")
        ttk.Combobox(row,textvariable=self._vtp,values=["Todos","Entradas","Salidas"],
            style="JC.TCombobox",state="readonly",width=10).pack(side="left",padx=(4,14))
        lbl("Código:").pack(side="left")
        self._vc2=tk.StringVar()
        ent(self._vc2,14).pack(side="left",ipady=6,padx=(4,14))
        BtnPrimary(row,"Generar reporte",command=self._generate).pack(side="left",padx=(0,8))
        BtnSecondary(row,"Exportar CSV",command=self._export_csv).pack(side="left")
        self._lbl_n=tk.Label(row,text="",font=F["body_sm"],fg=C["txt_s"],bg=C["card"]); self._lbl_n.pack(side="right")
        outer=tk.Frame(self,bg=C["bg"]); outer.pack(fill="both",expand=True,padx=20,pady=(0,16))
        cv=tk.Canvas(outer,bg=C["bg"],highlightthickness=0)
        vsb=ttk.Scrollbar(outer,orient="vertical",command=cv.yview,style="JC.Vertical.TScrollbar")
        cv.configure(yscrollcommand=vsb.set); vsb.pack(side="right",fill="y"); cv.pack(side="left",fill="both",expand=True)
        self._inner=tk.Frame(cv,bg=C["bg"])
        wid=cv.create_window((0,0),window=self._inner,anchor="nw")
        cv.bind("<Configure>",lambda e:cv.itemconfigure(wid,width=e.width))
        self._inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
        cv.bind_all("<MouseWheel>",lambda e:cv.yview_scroll(int(-1*(e.delta/120)),"units"))
        self._cf=tk.Frame(self._inner,bg=C["card"],highlightbackground=C["border"],highlightthickness=1)
        self._cf.pack(fill="x",pady=(0,10))
        tc=tk.Frame(self._inner,bg=C["card"],highlightbackground=C["border"],highlightthickness=1)
        tc.pack(fill="x")
        tk.Label(tc,text="Detalle de movimientos",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",padx=16,pady=(14,8))
        self._tree=JCTreeview(tc,height=14,columns=[
            {"id":"id",   "label":"ID",          "width":50, "stretch":False,"anchor":"center"},
            {"id":"fecha","label":"FECHA",       "width":130,"stretch":False},
            {"id":"tipo", "label":"TIPO",        "width":75, "stretch":False,"anchor":"center"},
            {"id":"code", "label":"CÓDIGO",      "width":90, "stretch":False},
            {"id":"desc", "label":"DESCRIPCIÓN", "width":170},
            {"id":"qty",  "label":"CANT.",       "width":60, "stretch":False,"anchor":"e"},
            {"id":"user", "label":"USUARIO",     "width":110,"stretch":False},
            {"id":"notes","label":"NOTAS",       "width":140},
        ],bg=C["card"]); self._tree.pack(fill="both",expand=True,padx=12,pady=(0,12))
        self._tree.tag_configure("entrada",foreground=C["green"])
        self._tree.tag_configure("salida", foreground=C["red"])
        def sort_cb(col,order): self._sort_by=col; self._sort_order=order; self._generate()
        self._tree.set_sort_callback(sort_cb)

    def refresh(self): self._generate()

    def _generate(self):
        tmap={"Todos":"","Entradas":"entrada","Salidas":"salida"}
        try:
            self._data=self.api.get_movements_filtered(
                date_from=self._vf.get(),date_to=self._vt.get(),
                mtype=tmap.get(self._vtp.get(),""),product_code=self._vc2.get().strip(),
                sort_by=self._sort_by,sort_order=self._sort_order)
        except Exception as e: self._data=[]; self._lbl_n.configure(text="Error: "+str(e)); return
        self._lbl_n.configure(text=str(len(self._data))+" registros")
        self._upd_chart(); self._upd_table()

    def _upd_chart(self):
        for w in self._cf.winfo_children(): w.destroy()
        for fg in self._figs:
            import matplotlib.pyplot as plt; plt.close(fg)
        self._figs.clear()
        if not self._data:
            tk.Label(self._cf,text="Sin datos con los filtros actuales.",font=F["body"],fg=C["txt_m"],bg=C["card"]).pack(pady=20); return
        tk.Label(self._cf,text="Resumen visual",font=F["heading"],fg=C["txt_h"],bg=C["card"]).pack(anchor="w",padx=14,pady=(12,8))
        cr=tk.Frame(self._cf,bg=C["card"]); cr.pack(fill="x",padx=12,pady=(0,12))
        cr.columnconfigure(0,weight=3); cr.columnconfigure(1,weight=2)
        from collections import defaultdict
        by_date=defaultdict(lambda:{"entrada":0,"salida":0})
        for r in self._data: by_date[r["created_at"][:10]][r["type"]]+=r["quantity"]
        dates=sorted(by_date.keys()); entries=[by_date[d]["entrada"] for d in dates]; exits=[by_date[d]["salida"] for d in dates]
        fig1=Figure(figsize=(6,2.8),dpi=90,facecolor="white"); self._figs.append(fig1)
        ax1=fig1.add_subplot(111); ax1.set_facecolor("white")
        x=range(len(dates)); bw=0.35
        ax1.bar([i-.18 for i in x],entries,bw,label="Entradas",color=C["chart_green"],alpha=.92,zorder=3)
        ax1.bar([i+.18 for i in x],exits,  bw,label="Salidas", color=C["chart_red"],  alpha=.92,zorder=3)
        ax1.set_xticks(list(x)); ax1.set_xticklabels([d[5:] for d in dates],fontsize=7,rotation=45)
        ax1.legend(fontsize=7); ax1.tick_params(colors=C["txt_s"],labelsize=8)
        ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)
        ax1.grid(axis="y",color=C["chart_grid"],linewidth=1,zorder=0)
        ax1.set_title("Movimientos por fecha",fontsize=9,fontweight="bold",color=C["txt_h"])
        fig1.tight_layout(pad=.8)
        cv1=FigureCanvasTkAgg(fig1,master=cr); cv1.draw(); cv1.get_tk_widget().grid(row=0,column=0,sticky="nsew",padx=(0,8))
        pt=defaultdict(int)
        for r in self._data: pt[r["description"][:20]]+=r["quantity"]
        top=sorted(pt.items(),key=lambda x:x[1],reverse=True)[:6]
        fig2=Figure(figsize=(4.2,2.8),dpi=90,facecolor="white"); self._figs.append(fig2)
        ax2=fig2.add_subplot(111); ax2.set_facecolor("white")
        if top:
            lbs,vs=zip(*top); bars=ax2.barh(list(lbs),list(vs),color=C["chart_blue"],alpha=.92,height=.55,zorder=3)
            ax2.bar_label(bars,fmt="%d",color=C["txt_s"],fontsize=8,padding=3); ax2.invert_yaxis()
        ax2.tick_params(colors=C["txt_s"],labelsize=8)
        ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)
        ax2.grid(axis="x",color=C["chart_grid"],linewidth=1,zorder=0)
        ax2.set_title("Top productos",fontsize=9,fontweight="bold",color=C["txt_h"])
        fig2.tight_layout(pad=.8); cv2=FigureCanvasTkAgg(fig2,master=cr); cv2.draw(); cv2.get_tk_widget().grid(row=0,column=1,sticky="nsew")

    def _upd_table(self):
        self._tree.clear()
        for r in self._data:
            tag=r["type"]; tipo="Entrada" if tag=="entrada" else "Salida"
            self._tree.insert((r["id"],r["created_at"][:16],tipo,r["code"],r["description"],
                r["quantity"],r["user_name"],r.get("notes","")),tags=(tag,))

    def _export_csv(self):
        if not self._data: messagebox.showwarning("Sin datos","No hay datos para exportar."); return
        path=filedialog.asksaveasfilename(defaultextension=".csv",
            filetypes=[("CSV","*.csv")],initialfile="reporte_"+date.today().strftime("%Y%m%d")+".csv")
        if not path: return
        import csv
        with open(path,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f); w.writerow(["ID","Fecha","Tipo","Código","Descripción","Cantidad","Usuario","Notas"])
            for r in self._data: w.writerow([r["id"],r["created_at"][:16],r["type"],r["code"],r["description"],r["quantity"],r["user_name"],r.get("notes","")])
        messagebox.showinfo("Exportado","CSV guardado en: "+path)

    def _on_destroy(self,event):
        if event.widget==self:
            import matplotlib.pyplot as plt
            for f in self._figs: plt.close(f)
