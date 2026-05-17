"""
client/api_client.py – Cliente HTTP, reemplaza la clase Database local.
Misma interfaz de métodos, las vistas no cambian su lógica.
"""
import httpx
import session

BASE_URL = "http://localhost:8000"
TIMEOUT  = 10


class APIError(Exception):
    def __init__(self, code: int, detail: str):
        self.status_code = code
        self.detail = detail
        super().__init__(f"HTTP {code}: {detail}")


class APIClient:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url

    def _h(self) -> dict:
        t = session.get_token()
        return {"Authorization": f"Bearer {t}"} if t else {}

    def _get(self, path: str, params: dict = None) -> list | dict:
        with httpx.Client(base_url=self.base_url, timeout=TIMEOUT) as c:
            r = c.get(path, params=params or {}, headers=self._h())
            self._raise(r); return r.json()

    def _post(self, path: str, json: dict = None) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=TIMEOUT) as c:
            r = c.post(path, json=json, headers=self._h())
            self._raise(r); return r.json()

    def _put(self, path: str, json: dict) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=TIMEOUT) as c:
            r = c.put(path, json=json, headers=self._h())
            self._raise(r); return r.json()

    def _delete(self, path: str) -> None:
        with httpx.Client(base_url=self.base_url, timeout=TIMEOUT) as c:
            r = c.delete(path, headers=self._h())
            self._raise(r)

    @staticmethod
    def _raise(r: httpx.Response) -> None:
        if r.status_code >= 400:
            try: detail = r.json().get("detail", r.text)
            except: detail = r.text
            raise APIError(r.status_code, str(detail))

    # ── Auth ──────────────────────────────────────────────────────────────────
    def authenticate(self, username: str, password: str) -> dict | None:
        try:
            d = self._post("/auth/login", json={"username": username, "password": password})
            return {"id": d["user_id"], "username": d["username"],
                    "name": d["name"], "role": d["role"], "token": d["access_token"]}
        except Exception:
            return None

    # ── Usuarios ──────────────────────────────────────────────────────────────
    def get_users(self, sort_by="name", sort_order="asc") -> list:
        return self._get("/users", {"sort_by": sort_by, "sort_order": sort_order})
    def get_user(self, uid: int) -> dict | None:
        try: return self._get(f"/users/{uid}")
        except: return None
    def add_user(self, name, username, password, role) -> bool:
        try: self._post("/users", json={"name":name,"username":username,"password":password,"role":role}); return True
        except: return False
    def update_user(self, uid, name, username, role, active, password="") -> bool:
        try:
            p = {"name":name,"username":username,"role":role,"active":active}
            if password: p["password"] = password
            self._put(f"/users/{uid}", p); return True
        except: return False
    def delete_user(self, uid: int) -> None:
        try: self._delete(f"/users/{uid}")
        except: pass

    # ── Productos ─────────────────────────────────────────────────────────────
    def get_products(self, search="", sort_by="description", sort_order="asc", category="") -> list:
        p = {"search": search, "sort_by": sort_by, "sort_order": sort_order}
        if category and category != "Todas": p["category"] = category
        return self._get("/products", p)
    def get_product(self, pid: int) -> dict | None:
        try: return self._get(f"/products/{pid}")
        except: return None
    def get_product_by_code(self, code: str) -> dict | None:
        results = self.get_products(search=code)
        for p in results:
            if p["code"] == code.upper(): return p
        return None
    def add_product(self, code, description, category, location, unit, stock, min_stock,
                    image_path=None, shelf_letter=None, shelf_number=None) -> bool:
        try:
            self._post("/products", json={"code":code,"description":description,"category":category,
                "location":location,"unit":unit,"stock":stock,"min_stock":min_stock,
                "image_path":image_path,"shelf_letter":shelf_letter,"shelf_number":shelf_number})
            return True
        except: return False
    def update_product(self, pid, code, description, category, location, unit, stock, min_stock,
                       image_path=None, shelf_letter=None, shelf_number=None) -> bool:
        try:
            self._put(f"/products/{pid}", {"code":code,"description":description,"category":category,
                "location":location,"unit":unit,"stock":stock,"min_stock":min_stock,
                "image_path":image_path,"shelf_letter":shelf_letter,"shelf_number":shelf_number})
            return True
        except: return False
    def delete_product(self, pid: int) -> None:
        try: self._delete(f"/products/{pid}")
        except: pass
    def update_stock(self, pid: int, delta: int) -> None: pass  # maneja el backend

    # ── Movimientos ───────────────────────────────────────────────────────────
    def add_movement(self, product_id, mtype, quantity, notes, user_id) -> bool:
        try:
            self._post("/movements", json={"product_id":product_id,"type":mtype,
                                           "quantity":quantity,"notes":notes})
            return True
        except APIError as e:
            return False
    def get_movements(self, limit=50, mtype="", sort_by="created_at", sort_order="desc") -> list:
        p = {"limit":limit,"sort_by":sort_by,"sort_order":sort_order}
        if mtype: p["type"] = mtype
        return self._get("/movements", p)
    def get_movements_filtered(self, date_from="", date_to="", mtype="", product_code="",
                               sort_by="created_at", sort_order="desc") -> list:
        p = {"limit":10000,"sort_by":sort_by,"sort_order":sort_order}
        if date_from: p["date_from"] = date_from
        if date_to:   p["date_to"]   = date_to
        if mtype:     p["type"]      = mtype
        if product_code: p["search"] = product_code
        return self._get("/movements", p)

    # ── Dashboard ─────────────────────────────────────────────────────────────
    def get_dashboard_stats(self) -> dict:    return self._get("/dashboard/stats")
    def get_monthly_movements(self) -> list:  return self._get("/dashboard/monthly")
    def get_top_products(self, n=5) -> list:  return self._get("/dashboard/top-products", {"n":n})
    def get_stock_by_location(self) -> list:  return self._get("/dashboard/stock-by-location")
    def get_low_stock_products(self) -> list: return self._get("/dashboard/low-stock")

    # ── Settings locales (no viajan al servidor) ──────────────────────────────
    def get_setting(self, key: str, default: str = "") -> str:
        import json, os
        try:
            cfg = json.loads(open("client_settings.json").read())
            return cfg.get(key, default)
        except: return default
    def set_setting(self, key: str, value: str) -> None:
        import json, os
        cfg_file = "client_settings.json"
        try: cfg = json.loads(open(cfg_file).read())
        except: cfg = {}
        cfg[key] = value
        open(cfg_file,"w").write(json.dumps(cfg, indent=2))
    def get_all_settings(self) -> dict:
        import json
        try: return json.loads(open("client_settings.json").read())
        except: return {}
