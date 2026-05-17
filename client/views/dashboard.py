"""
client/views/dashboard.py – UI JC Portal para Dashboard ONLINE.
LÓGICA INTACTA: api.get_dashboard_stats(), api.get_monthly_movements(), etc.
refresh() llamado por WS cuando cambia el inventario en tiempo real.
"""
import tkinter as tk
from tkinter import ttk
from datetime import datetime, date, timedelta
import calendar
import matplotlib; matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib import ticker
import matplotlib.patches
from config import C, F, CHART_COLORS


class DashboardView(tk.Frame):

    KPI_DEF = [
        ("total_products",  "Total Productos",  "Activos en inventario", "▣", C["kpi_blue"]),
        ("total_entries",   "Entradas",         "Este mes",              "⬇", C["kpi_green"]),
        ("total_exits",     "Salidas",          "Este mes",              "⬆", C["kpi_red"]),
        ("low_stock",       "Bajo Stock",       "Productos",             "⚠", C["kpi_orange"]),
        ("movements_today", "Movimientos",      "Hoy",                   "▤", C["kpi_purple"]),
    ]

    def __init__(self, parent, api):
        super().__init__(parent, bg=C["bg"])
        self.api    = api
        self._figs  = []
        self._kpi_cards = []
        self.bind("<Destroy>", self._on_destroy)
        self._build()
        self.refresh()

    def _build(self):
        outer = tk.Frame(self, bg=C["bg"]); outer.pack(fill="both", expand=True)
        canvas = tk.Canvas(outer, bg=C["bg"], highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview,
                            style="JC.Vertical.TScrollbar")
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y"); canvas.pack(side="left", fill="both", expand=True)
        self._sf = tk.Frame(canvas, bg=C["bg"])
        wid = canvas.create_window((0,0), window=self._sf, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(wid, width=e.width))
        self._sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)),"units"))

        f = self._sf
        # KPI row
        kr = tk.Frame(f, bg=C["bg"]); kr.pack(fill="x", padx=20, pady=(20,14))
        kr.columnconfigure(list(range(5)), weight=1)
        from views.widgets import KPICard
        for col,(key,title,sub,icon,color) in enumerate(self.KPI_DEF):
            c = KPICard(kr, "–", title, sub, icon, color, bg=C["card"])
            c.grid(row=0, column=col, padx=(0,12) if col<4 else 0, sticky="ew")
            self._kpi_cards.append((key, c))

        # Charts row
        cr = tk.Frame(f, bg=C["bg"]); cr.pack(fill="x", padx=20, pady=(0,14))
        cr.columnconfigure(0, weight=42); cr.columnconfigure(1, weight=33); cr.columnconfigure(2, weight=25)
        self._cbar   = self._chart_card(cr, "Entradas vs Salidas", "(Este mes)", 0)
        self._chbar  = self._chart_card(cr, "Top 5 Productos más movidos", "", 1, (10,10))
        self._cdonut = self._chart_card(cr, "Stock por Ubicación", "", 2)

        # Tables row
        tr = tk.Frame(f, bg=C["bg"]); tr.pack(fill="x", padx=20, pady=(0,20))
        tr.columnconfigure(0, weight=60); tr.columnconfigure(1, weight=40)
        self._mov_card   = self._tbl_card(tr, "Movimientos Recientes", 0, (0,10))
        self._alert_card = self._tbl_card(tr, "Alertas de Bajo Stock",  1)
        self._build_mov_table()
        self._build_alert_table()

    def _chart_card(self, parent, title, subtitle, col, padx=(0,0)):
        card = tk.Frame(parent, bg=C["card"],
                        highlightbackground=C["border"], highlightthickness=1)
        card.grid(row=0, column=col, sticky="nsew", padx=padx)
        hdr = tk.Frame(card, bg=C["card"]); hdr.pack(fill="x", padx=14, pady=(12,6))
        tk.Label(hdr, text=title, font=F["heading"], fg=C["txt_h"], bg=C["card"]).pack(side="left")
        if subtitle:
            tk.Label(hdr, text="  "+subtitle, font=F["body_sm"],
                     fg=C["blue"], bg=C["card"]).pack(side="left")
        return card

    def _tbl_card(self, parent, title, col, padx=(0,0)):
        card = tk.Frame(parent, bg=C["card"],
                        highlightbackground=C["border"], highlightthickness=1)
        card.grid(row=0, column=col, sticky="nsew", padx=padx)
        tk.Label(card, text=title, font=F["heading"],
                 fg=C["txt_h"], bg=C["card"]).pack(anchor="w", padx=16, pady=(14,8))
        return card

    def _build_mov_table(self):
        from views.widgets import JCTreeview, BtnViewAll
        self._tree_mov = JCTreeview(self._mov_card, height=6, columns=[
            {"id":"fecha", "label":"FECHA",       "width":140,"stretch":False},
            {"id":"tipo",  "label":"TIPO",        "width":70, "stretch":False,"anchor":"center"},
            {"id":"codigo","label":"CÓDIGO",      "width":90, "stretch":False},
            {"id":"desc",  "label":"DESCRIPCIÓN", "width":160},
            {"id":"qty",   "label":"CANTIDAD",    "width":65, "stretch":False,"anchor":"center"},
            {"id":"user",  "label":"USUARIO",     "width":110,"stretch":False},
        ], bg=C["card"])
        self._tree_mov.pack(fill="both", expand=True, padx=12, pady=(0,8))
        self._tree_mov.tag_configure("entrada", foreground=C["green"])
        self._tree_mov.tag_configure("salida",  foreground=C["red"])
        self._tree_mov.enable_local_sort()
        BtnViewAll(self._mov_card, "Ver todos los movimientos").pack(pady=(4,14))

    def _build_alert_table(self):
        from views.widgets import JCTreeview, BtnViewAll
        self._tree_alert = JCTreeview(self._alert_card, height=6, columns=[
            {"id":"code", "label":"CÓDIGO",      "width":80, "stretch":False},
            {"id":"desc", "label":"DESCRIPCIÓN", "width":160},
            {"id":"ubic", "label":"UBICACIÓN",   "width":90, "stretch":False},
            {"id":"stock","label":"STOCK",       "width":55, "stretch":False,"anchor":"center"},
            {"id":"min",  "label":"MÍNIMO",      "width":55, "stretch":False,"anchor":"center"},
        ], bg=C["card"])
        self._tree_alert.pack(fill="both", expand=True, padx=12, pady=(0,8))
        self._tree_alert.tag_configure("critical", foreground=C["red"])
        self._tree_alert.tag_configure("low",      foreground=C["orange"])
        self._tree_alert.enable_local_sort()
        BtnViewAll(self._alert_card, "Ver todos los productos").pack(pady=(4,14))

    # ── refresh() llamado por WS en tiempo real ───────────────────────────────
    def refresh(self):
        try:
            self._update_kpis()
            self._update_charts()
            self._update_tables()
        except Exception as e:
            print(f"Dashboard refresh: {e}")

    # ── KPIs (LÓGICA INTACTA: api.get_dashboard_stats()) ─────────────────────
    def _update_kpis(self):
        stats = self.api.get_dashboard_stats()
        for key, card in self._kpi_cards:
            card.update_value(f"{stats.get(key,0):,}")

    # ── Gráficas ──────────────────────────────────────────────────────────────
    def _update_charts(self):
        import matplotlib.pyplot as plt
        for fg in self._figs: plt.close(fg)
        self._figs.clear()
        self._draw_bar()
        self._draw_hbar()
        self._draw_donut()

    def _mk_fig(self, card, figsize=(5,3)):
        fig = Figure(figsize=figsize, dpi=90, facecolor="white"); self._figs.append(fig)
        ax  = fig.add_subplot(111); ax.set_facecolor("white")
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(C["border"]); ax.spines["bottom"].set_color(C["border"])
        ax.tick_params(colors=C["txt_s"], labelsize=8)
        cv = FigureCanvasTkAgg(fig, master=card)
        cv.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=(0,12))
        return fig, ax, cv

    def _clear_after_header(self, card):
        children = card.winfo_children()
        for w in children[1:]: w.destroy()

    def _draw_bar(self):
        self._clear_after_header(self._cbar)
        fig, ax, cv = self._mk_fig(self._cbar, (5.5,3.0))
        # Datos semanales del mes actual (LÓGICA INTACTA: api.get_monthly_movements())
        today = date.today()
        first = today.replace(day=1)
        last_d = today.replace(day=calendar.monthrange(today.year,today.month)[1])
        weeks = []
        cur = first
        while cur <= last_d:
            end = min(cur+timedelta(days=5), last_d); weeks.append((cur,end)); cur=end+timedelta(days=1)
        raw = self.api.get_monthly_movements()
        day_data = {int(r["day"]): r for r in raw}
        labels, entries, exits = [], [], []
        for ws, we in weeks:
            lbl = f"{ws.day:02d}-{we.day:02d} {today.strftime('%b')}"
            labels.append(lbl)
            entries.append(sum(day_data.get(d,{"entries":0})["entries"] for d in range(ws.day,we.day+1)))
            exits.append(sum(day_data.get(d,{"exits":0})["exits"]   for d in range(ws.day,we.day+1)))
        x=list(range(len(labels))); bw=0.35
        b1=ax.bar([i-bw/2 for i in x],entries,bw,label="Entradas",color=C["chart_green"],alpha=.92,zorder=3)
        b2=ax.bar([i+bw/2 for i in x],exits,  bw,label="Salidas", color=C["chart_red"],  alpha=.92,zorder=3)
        for bar in list(b1)+list(b2):
            h=bar.get_height()
            if h>0: ax.text(bar.get_x()+bar.get_width()/2,h+1,str(int(h)),ha="center",va="bottom",fontsize=7.5,color=C["txt_s"],fontweight="bold")
        ax.set_xticks(x); ax.set_xticklabels(labels,fontsize=8,color=C["txt_s"])
        ax.grid(axis="y",color=C["chart_grid"],linewidth=1,zorder=0)
        ax.yaxis.set_major_locator(ticker.MaxNLocator(integer=True,nbins=5))
        leg=ax.legend(fontsize=8,framealpha=1,edgecolor=C["border"],loc="upper right")
        for txt in leg.get_texts(): txt.set_color(C["txt_s"])
        fig.tight_layout(pad=.8); cv.draw()

    def _draw_hbar(self):
        self._clear_after_header(self._chbar)
        fig, ax, cv = self._mk_fig(self._chbar, (4.2,3.0))
        top = self.api.get_top_products(5)   # LÓGICA INTACTA
        if top:
            lbls=[r["description"][:20] for r in top]; vals=[r["total_moved"] for r in top]
            bars=ax.barh(lbls,vals,color=C["chart_blue"],alpha=.92,height=.52,zorder=3)
            ax.bar_label(bars,fmt="%d",color=C["txt_s"],fontsize=8.5,padding=4,fontweight="bold")
            ax.invert_yaxis(); ax.spines["left"].set_visible(False); ax.tick_params(left=False)
        ax.grid(axis="x",color=C["chart_grid"],linewidth=1,zorder=0); ax.set_xlim(left=0)
        fig.tight_layout(pad=.8); cv.draw()

    def _draw_donut(self):
        self._clear_after_header(self._cdonut)
        fig, ax, cv = self._mk_fig(self._cdonut, (3.8,3.0))
        locs = self.api.get_stock_by_location()   # LÓGICA INTACTA
        if locs:
            labels=[r["location"] for r in locs]; values=[r["total_stock"] for r in locs]
            total=sum(values); colors=CHART_COLORS[:len(labels)]
            _,_,ats=ax.pie(values,colors=colors,autopct="%1.0f%%",pctdistance=.78,
                wedgeprops=dict(width=.46,edgecolor="white",linewidth=2),startangle=90)
            for at in ats: at.set_fontsize(7); at.set_color("white"); at.set_fontweight("bold")
            ax.text(0,.12,"Total",ha="center",va="center",fontsize=8.5,color=C["txt_s"])
            ax.text(0,-.10,f"{total:,}",ha="center",va="center",fontsize=15,fontweight="bold",color=C["txt_h"])
            ax.text(0,-.33,"Unidades",ha="center",va="center",fontsize=8,color=C["txt_s"])
            patches=[matplotlib.patches.Patch(color=colors[i],label=f"{labels[i]}  {values[i]:,}") for i in range(len(labels))]
            leg=ax.legend(handles=patches,fontsize=7,loc="center right",bbox_to_anchor=(1.55,.5),
                framealpha=1,edgecolor=C["border"],handlelength=1,handleheight=.9)
            for txt in leg.get_texts(): txt.set_color(C["txt_b"])
        fig.tight_layout(pad=.4); cv.draw()

    # ── Tablas (LÓGICA INTACTA: api.get_movements(), api.get_low_stock_products()) ──
    def _update_tables(self):
        self._tree_mov.clear()
        for r in self.api.get_movements(limit=10):
            lbl = "Entrada" if r["type"]=="entrada" else "Salida"
            self._tree_mov.insert(
                (r["created_at"][:16], lbl, r["code"], r["description"],
                 r["quantity"], r["user_name"]), tags=(r["type"],))
        self._tree_alert.clear()
        for r in self.api.get_low_stock_products():
            tag = "critical" if r["stock"]==0 else "low"
            self._tree_alert.insert(
                (r["code"],r["description"],r["location"],r["stock"],r["min_stock"]),
                tags=(tag,))

    def _on_destroy(self, event):
        if event.widget==self:
            import matplotlib.pyplot as plt
            for f in self._figs: plt.close(f)
