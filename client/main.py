#!/usr/bin/env python3
"""
client/main.py – Punto de entrada del cliente desktop online.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def check_deps():
    missing = []
    for dep in ["httpx","matplotlib","websocket"]:
        try: __import__(dep)
        except ImportError:
            missing.append("websocket-client" if dep=="websocket" else dep)
    if missing:
        print("Dependencias faltantes: pip install " + " ".join(missing))
        return False
    return True

def main():
    if not check_deps(): sys.exit(1)
    from api_client import APIClient
    from config import SERVER_URL
    api = APIClient(base_url=SERVER_URL)
    print(f"Conectando a {SERVER_URL}…")
    from views.login import LoginWindow
    LoginWindow(api).mainloop()

if __name__ == "__main__":
    main()
