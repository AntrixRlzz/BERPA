"""
client/config.py – Configuración UI JC Portal para el cliente ONLINE.
SOLO colores, fuentes y constantes visuales.
La lógica de negocio y API no se toca.
"""
import os

SERVER_URL = os.getenv("INVENTARIO_SERVER", "http://localhost:8000")

# ── Paleta JC Portal (tema claro profesional) ─────────────────────────────────
C = {
    "sidebar":        "#1e3a5f",
    "sidebar_active": "#2563eb",
    "sidebar_hover":  "#25497a",
    "sidebar_text":   "#8fa8c8",
    "sidebar_txt_a":  "#ffffff",
    "sidebar_border": "#16304f",
    "bg":             "#f0f4f8",
    "card":           "#ffffff",
    "card2":          "#f8fafc",
    "txt_h":          "#1e293b",
    "txt_b":          "#334155",
    "txt_s":          "#64748b",
    "txt_m":          "#94a3b8",
    "blue":           "#2563eb",
    "green":          "#16a34a",
    "red":            "#ef4444",
    "orange":         "#f59e0b",
    "purple":         "#7c3aed",
    "teal":           "#0891b2",
    "kpi_blue":       "#2563eb",
    "kpi_green":      "#16a34a",
    "kpi_red":        "#ef4444",
    "kpi_orange":     "#f59e0b",
    "kpi_purple":     "#7c3aed",
    "border":         "#e2e8f0",
    "border2":        "#f1f5f9",
    "row_alt":        "#f8fafc",
    "row_sel":        "#dbeafe",
    "chart_green":    "#16a34a",
    "chart_red":      "#ef4444",
    "chart_blue":     "#2563eb",
    "chart_grid":     "#f1f5f9",
}

# ── Fuentes ───────────────────────────────────────────────────────────────────
F = {
    "logo":       ("Segoe UI", 15, "bold"),
    "logo_sub":   ("Segoe UI",  8),
    "sidebar":    ("Segoe UI", 10),
    "sidebar_sm": ("Segoe UI",  9),
    "title":      ("Segoe UI", 20, "bold"),
    "subtitle":   ("Segoe UI", 13, "bold"),
    "heading":    ("Segoe UI", 11, "bold"),
    "body":       ("Segoe UI", 10),
    "body_sm":    ("Segoe UI",  9),
    "caption":    ("Segoe UI",  8),
    "kpi_num":    ("Segoe UI", 30, "bold"),
    "kpi_title":  ("Segoe UI", 11, "bold"),
    "kpi_sub":    ("Segoe UI",  9),
    "btn":        ("Segoe UI", 10, "bold"),
    "topbar_t":   ("Segoe UI", 15, "bold"),
    "topbar_s":   ("Segoe UI",  9),
}

# ── Branding ──────────────────────────────────────────────────────────────────
APP_TITLE   = "JC PORTAL"
APP_SUB     = "DRILLING SUPPLIES"
APP_VERSION = "2.1.0 Online"

# ── Sidebar items ─────────────────────────────────────────────────────────────
SIDEBAR_ITEMS = [
    ("Dashboard",     "⊞", "dashboard"),
    ("Inventario",    "▣", "inventory"),
    ("Entradas",      "⬇", "entries"),
    ("Salidas",       "⬆", "exits"),
    ("Scanner",       "◫", "scanner"),
    ("Reportes",      "▤", "reports"),
    ("Etiquetas",     "⬡", "labels"),
    ("Datos",         "◧", "data"),
    ("Usuarios",      "◉", "users"),
    ("Configuración", "◌", "settings"),
]

# ── Datos del negocio (para formularios) ──────────────────────────────────────
ROLES              = ["admin", "usuario"]
DEFAULT_CATEGORIES = ["Brocas","Tubería","Herramientas","Accesorios",
                       "Consumibles","Repuestos","Equipos","Otros"]
DEFAULT_LOCATIONS  = ["Piso","Bodega 1","Bodega 2","Exterior",
                       "Almacén A","Almacén B","Taller"]
DEFAULT_UNITS      = ["piezas","metros","pies","kg","litros","cajas","juegos","rollos"]
SHELF_LETTERS      = list("ABCDEFGHIJ")
SHELF_NUMBERS      = [str(n).zfill(2) for n in range(1, 21)]
SHELF_NONE         = "—"
IMAGE_TYPES        = [("Imágenes","*.png *.jpg *.jpeg *.bmp"),("Todos","*.*")]
CHART_COLORS       = ["#2563eb","#16a34a","#f59e0b","#ef4444",
                       "#7c3aed","#0891b2","#ea580c","#65a30d"]
