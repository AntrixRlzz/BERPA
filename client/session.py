_user = None
_token = ""
def login(u): global _user,_token; _user=u; _token=u.get("token","")
def logout(): global _user,_token; _user=None; _token=""
def get_user(): return _user
def get_token(): return _token
def get_user_id(): return _user["id"] if _user else None
def get_username(): return _user["username"] if _user else "?"
def get_display_name(): return _user["name"] if _user else ""
def is_admin(): return bool(_user and _user.get("role")=="admin")
def is_logged_in(): return _user is not None
