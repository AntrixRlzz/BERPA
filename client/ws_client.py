"""
client/ws_client.py – Cliente WebSocket en hilo daemon.
Recibe eventos del servidor y los despacha al hilo principal de tkinter.
"""
import json, threading, time, logging
try:
    import websocket  # pip install websocket-client
    WS_AVAILABLE = True
except ImportError:
    WS_AVAILABLE = False

logger = logging.getLogger("ws_client")

class WSClient:
    """
    Se ejecuta en un hilo daemon separado.
    Llama on_event(dict) en el hilo WS, el caller debe usar root.after(0, …)
    para marshalar a tkinter.
    """
    def __init__(self, base_url: str, on_event, on_connect=None, on_disconnect=None):
        self.base_url      = base_url.replace("http://","ws://").replace("https://","wss://")
        self.on_event      = on_event
        self.on_connect    = on_connect
        self.on_disconnect = on_disconnect
        self._running      = False
        self._ws           = None
        self._thread       = None
        self.connected     = False

    def start(self, token: str) -> None:
        if not WS_AVAILABLE:
            logger.warning("websocket-client no instalado; sin tiempo real")
            return
        self._running = True
        self._token   = token
        self._thread  = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._ws:
            try: self._ws.close()
            except: pass

    def _run(self) -> None:
        while self._running:
            url = f"{self.base_url}/ws?token={self._token}"
            try:
                self._ws = websocket.WebSocketApp(
                    url,
                    on_open    = self._on_open,
                    on_message = self._on_message,
                    on_error   = self._on_error,
                    on_close   = self._on_close,
                )
                self._ws.run_forever(ping_interval=30, ping_timeout=10)
            except Exception as e:
                logger.error(f"WS error: {e}")
            if self._running:
                logger.info("WS reconectando en 5s…")
                time.sleep(5)

    def _on_open(self, ws) -> None:
        self.connected = True
        logger.info("WS conectado al servidor")
        if self.on_connect: self.on_connect()

    def _on_message(self, ws, message) -> None:
        try:
            data = json.loads(message)
            self.on_event(data)
        except Exception as e:
            logger.error(f"WS parse error: {e}")

    def _on_error(self, ws, error) -> None:
        logger.warning(f"WS error: {error}")

    def _on_close(self, ws, code, msg) -> None:
        self.connected = False
        logger.info(f"WS cerrado code={code}")
        if self.on_disconnect: self.on_disconnect()

    def ping(self) -> None:
        if self._ws and self.connected:
            try: self._ws.send(json.dumps({"type":"ping"}))
            except: pass
