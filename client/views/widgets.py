"""
client/views/widgets.py – Widgets UI JC Portal para cliente ONLINE.
Misma funcionalidad, nuevo estilo visual. NO modifica lógica de negocio.
"""
import tkinter as tk
from tkinter import ttk
from config import C, F


def apply_ttk_style(root):
    """Aplica el tema claro JC Portal a todos los widgets ttk."""
    s = ttk.Style(root); s.theme_use("clam")
    s.configure(".", background=C["card"], foreground=C["txt_b"],
        fieldbackground=C["card2"], bordercolor=C["border"],
        troughcolor=C["border2"], selectbackground=C["blue"],
        selectforeground="#ffffff", relief="flat")
    s.configure("JC.Treeview",
        background=C["card"], foreground=C["txt_b"],
        fieldbackground=C["card"], rowheight=34, borderwidth=0, font=F["body"])
    s.configure("JC.Treeview.Heading",
        background=C["bg"], foreground=C["txt_s"],
        relief="flat", font=F["caption"], padding=(8, 6), borderwidth=0)
    s.map("JC.Treeview",
        background=[("selected", C["row_sel"])],
        foreground=[("selected", C["blue"])])
    s.map("JC.Treeview.Heading",
        background=[("active", C["border"])], relief=[("active","flat")])
    s.configure("JC.Vertical.TScrollbar",
        background=C["bg"], troughcolor=C["border2"],
        arrowcolor=C["txt_m"], borderwidth=0, width=6)
    s.configure("JC.Horizontal.TScrollbar",
        background=C["bg"], troughcolor=C["border2"],
        arrowcolor=C["txt_m"], borderwidth=0, height=6)
    s.configure("JC.TCombobox",
        fieldbackground=C["card"], foreground=C["txt_b"],
        background=C["card"], arrowcolor=C["txt_s"], borderwidth=1, padding=4)
    s.map("JC.TCombobox",
        fieldbackground=[("readonly", C["card2"])],
        selectbackground=[("readonly", C["blue"])])


# ── Tarjeta KPI ───────────────────────────────────────────────────────────────

class KPICard(tk.Frame):
    """Tarjeta KPI con ícono sólido de color + número grande + subtítulo."""
    def __init__(self, parent, number, title, subtitle, icon, icon_color, **kw):
        bg = kw.pop("bg", C["card"])
        super().__init__(parent, bg=bg,
                         highlightbackground=C["border"], highlightthickness=1, **kw)
        self.configure(padx=18, pady=16)
        icon_box = tk.Frame(self, bg=icon_color, width=58, height=58)
        icon_box.pack(side="left", padx=(0, 16)); icon_box.pack_propagate(False)
        tk.Label(icon_box, text=icon, font=("Segoe UI", 26),
                 fg="#ffffff", bg=icon_color).pack(expand=True)
        col = tk.Frame(self, bg=bg); col.pack(side="left", fill="both", expand=True)
        self._num = tk.Label(col, text=str(number), font=F["kpi_num"],
                             fg=C["txt_h"], bg=bg, anchor="w")
        self._num.pack(anchor="w")
        tk.Label(col, text=title,    font=F["kpi_title"], fg=C["txt_b"],  bg=bg).pack(anchor="w")
        tk.Label(col, text=subtitle, font=F["kpi_sub"],   fg=C["txt_m"],  bg=bg).pack(anchor="w")

    def update_value(self, v): self._num.configure(text=str(v))


# ── Botones ───────────────────────────────────────────────────────────────────

class BtnPrimary(tk.Button):
    def __init__(self, parent, text, command=None, **kw):
        super().__init__(parent, text=text, command=command,
            bg=C["blue"], fg="#ffffff", activebackground="#1d4ed8",
            activeforeground="#ffffff", font=F["btn"], relief="flat",
            cursor="hand2", padx=16, pady=7, borderwidth=0, **kw)
        self.bind("<Enter>", lambda e: self.configure(bg="#1d4ed8"))
        self.bind("<Leave>", lambda e: self.configure(bg=C["blue"]))


class BtnDanger(tk.Button):
    def __init__(self, parent, text, command=None, **kw):
        super().__init__(parent, text=text, command=command,
            bg=C["red"], fg="#ffffff", activebackground="#dc2626",
            activeforeground="#ffffff", font=F["btn"], relief="flat",
            cursor="hand2", padx=16, pady=7, borderwidth=0, **kw)


class BtnSecondary(tk.Button):
    def __init__(self, parent, text, command=None, **kw):
        super().__init__(parent, text=text, command=command,
            bg=C["bg"], fg=C["txt_b"], activebackground=C["border"],
            activeforeground=C["txt_b"], font=F["btn"], relief="flat",
            cursor="hand2", padx=16, pady=7, borderwidth=1,
            highlightbackground=C["border"], highlightthickness=1, **kw)


class BtnViewAll(tk.Button):
    """Botón 'Ver todos →' del screenshot."""
    def __init__(self, parent, text, command=None, **kw):
        super().__init__(parent, text=text + "  →", command=command,
            bg=C["blue"], fg="#ffffff", activebackground="#1d4ed8",
            activeforeground="#ffffff", font=F["body"], relief="flat",
            cursor="hand2", padx=20, pady=8, borderwidth=0, **kw)


# ── Treeview JC Portal ────────────────────────────────────────────────────────

class JCTreeview(tk.Frame):
    """
    Treeview con tema claro JC Portal.
    - Sort por columna: clic en encabezado → ▲▼
      · Server-side: registra set_sort_callback(cb)
      · Local: llama enable_local_sort()
    - Clic derecho para copiar celda o fila
    - Filas alternas sombreadas
    """
    def __init__(self, parent, columns: list[dict], height=12, **kw):
        bg = kw.pop("bg", C["card"])
        super().__init__(parent, bg=bg, **kw)
        self._columns   = columns
        self._sort_col  = None
        self._sort_asc  = True
        self._data: list[dict] = []
        self._sort_cb   = None

        col_ids = [c["id"] for c in columns]
        self.tree = ttk.Treeview(self, columns=col_ids, show="headings",
                                  style="JC.Treeview", height=height,
                                  selectmode="browse")
        for col in columns:
            self.tree.heading(col["id"], text=col["label"],
                              command=lambda c=col["id"]: self._head_click(c))
            self.tree.column(col["id"],
                             width=col.get("width", 120),
                             anchor=col.get("anchor", "w"),
                             stretch=col.get("stretch", True))

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview,
                             style="JC.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1); self.columnconfigure(0, weight=1)
        self.tree.tag_configure("alt", background=C["row_alt"])

        self._ctx = tk.Menu(self, tearoff=0, bg=C["card"], fg=C["txt_b"],
                            activebackground=C["blue"], activeforeground="#ffffff",
                            relief="flat")
        self.tree.bind("<Button-3>", self._rclick)
        self.tree.bind("<Button-2>", self._rclick)

    # ── API pública ───────────────────────────────────────────────────────────
    def clear(self):
        self._data.clear(); self.tree.delete(*self.tree.get_children())

    def insert(self, values, tags=()):
        idx = len(self._data)
        row_tags = list(tags) + (["alt"] if idx % 2 else [])
        self._data.append({"values": values, "tags": tuple(tags)})
        self.tree.insert("", "end", values=values, tags=row_tags)

    def get_selected(self):
        sel = self.tree.selection()
        return self.tree.item(sel[0], "values") if sel else None

    def bind_select(self, cb): self.tree.bind("<<TreeviewSelect>>", cb)
    def bind_double(self, cb): self.tree.bind("<Double-1>", cb)
    def tag_configure(self, tag, **kw): self.tree.tag_configure(tag, **kw)
    def set_sort_callback(self, cb): self._sort_cb = cb
    def enable_local_sort(self): self._sort_cb = None

    # ── Sort ──────────────────────────────────────────────────────────────────
    def _head_click(self, col_id):
        if self._sort_col == col_id: self._sort_asc = not self._sort_asc
        else: self._sort_col = col_id; self._sort_asc = True
        self._refresh_heads()
        if self._sort_cb: self._sort_cb(col_id, "asc" if self._sort_asc else "desc")
        else: self._local_sort(col_id)

    def _refresh_heads(self):
        for col in self._columns:
            lbl = col["label"] + ("  ▲" if col["id"]==self._sort_col and self._sort_asc
                                  else "  ▼" if col["id"]==self._sort_col else "")
            self.tree.heading(col["id"], text=lbl,
                              command=lambda c=col["id"]: self._head_click(c))

    def _local_sort(self, col_id):
        idx = next((i for i,c in enumerate(self._columns) if c["id"]==col_id), 0)
        def key(r):
            v = str(r["values"][idx]) if idx < len(r["values"]) else ""
            clean = "".join(c for c in v if c.isdigit() or c in ".-")
            try: return (0, float(clean))
            except: return (1, v.lower())
        self._data.sort(key=key, reverse=not self._sort_asc)
        self.tree.delete(*self.tree.get_children())
        for i, row in enumerate(self._data):
            tags = list(row["tags"]) + (["alt"] if i%2 else [])
            self.tree.insert("", "end", values=row["values"], tags=tags)

    # ── Clic derecho ──────────────────────────────────────────────────────────
    def _rclick(self, event):
        item = self.tree.identify_row(event.y)
        if not item: return
        self.tree.selection_set(item)
        values = self.tree.item(item, "values")
        try:
            ci = int(self.tree.identify_column(event.x).replace("#","")) - 1
            cell = str(values[ci]) if ci < len(values) else ""
        except: cell = ""
        row_txt = " | ".join(str(v) for v in values)
        m = self._ctx; m.delete(0, "end")
        if cell:
            m.add_command(label='Copiar: "'+cell[:40]+'"',
                          command=lambda v=cell: (self.clipboard_clear(), self.clipboard_append(v)))
            m.add_separator()
        m.add_command(label="Copiar fila completa",
                      command=lambda v=row_txt: (self.clipboard_clear(), self.clipboard_append(v)))
        try: m.tk_popup(event.x_root, event.y_root)
        finally: m.grab_release()


# ── Helpers ───────────────────────────────────────────────────────────────────
def divider(parent, **kw): return tk.Frame(parent, height=1, bg=C["border"], **kw)
def card_frame(parent, **kw):
    bg = kw.pop("bg", C["card"])
    return tk.Frame(parent, bg=bg,
                    highlightbackground=C["border"], highlightthickness=1, **kw)
