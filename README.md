# SistemaInventario Pro — Versión Online Multiusuario

Sistema de inventarios empresarial con backend FastAPI, MySQL y sincronización
en tiempo real vía WebSockets. Múltiples clientes Python/Tkinter conectados
simultáneamente a la misma base de datos central.

---

## Arquitectura

```
PC Cliente 1 ──┐
PC Cliente 2 ──┼── HTTPS/REST + WSS ──► FastAPI Backend ──► MySQL
PC Cliente N ──┘                        (Python)             (Nube/VPS)
```

---

## Requisitos

- **Python 3.10+** en servidor y en cada cliente
- **MySQL 8.0+** accesible desde el servidor
- **Red local o internet** para conectar clientes al servidor

---

## 1. Configurar MySQL

```sql
-- Opción A: ejecutar el script SQL
mysql -u root -p < database/schema.sql

-- Opción B: solo crear la base de datos (el backend crea las tablas)
CREATE DATABASE inventario_db CHARACTER SET utf8mb4;
```

---

## 2. Configurar y ejecutar el Backend

```bash
cd backend
pip install -r requirements.txt

# Crear archivo .env con credenciales MySQL
cat > .env << EOF
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=TU_PASSWORD
MYSQL_DB=inventario_db
SECRET_KEY=clave_secreta_minimo_32_caracteres_cambiala
DEBUG=false
EOF

# Ejecutar el servidor
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

El backend queda disponible en:
- API REST:  http://IP_SERVIDOR:8000
- Docs:      http://IP_SERVIDOR:8000/docs
- WebSocket: ws://IP_SERVIDOR:8000/ws?token=JWT

---

## 3. Configurar y ejecutar cada Cliente

```bash
cd client
pip install -r requirements.txt

# Configurar la IP del servidor (editar config.py o usar variable de entorno)
export INVENTARIO_SERVER=http://192.168.1.100:8000

# Ejecutar el cliente
python main.py
```

**Credenciales de demo:**
| Usuario | Contraseña | Rol   |
|---------|-----------|-------|
| admin   | admin123  | Admin |
| jlopez  | user123   | Usuario |
| mgarcia | user123   | Usuario |

---

## 4. Ejecutar múltiples clientes simultáneamente

Cada PC ejecuta `python main.py` con la misma IP de servidor.
Cuando cualquier cliente registra una entrada o salida, **todos los demás
reciben el evento WebSocket y actualizan su vista automáticamente**.

---

## Estructura del proyecto

```
inventario_online/
├── backend/
│   ├── main.py              # FastAPI app + lifespan + seed
│   ├── config.py            # Settings desde .env
│   ├── database.py          # Motor SQLAlchemy async + aiomysql
│   ├── models.py            # ORM: User, Product, Movement, Setting
│   ├── schemas.py           # Pydantic: request/response validation
│   ├── auth.py              # JWT: hash, tokens, dependencias
│   ├── ws_manager.py        # Pool WebSocket + broadcast
│   ├── routers/
│   │   ├── auth_router.py   # POST /auth/login, GET /auth/me
│   │   ├── products.py      # CRUD /products con ORDER BY
│   │   ├── movements.py     # POST /movements con SELECT FOR UPDATE
│   │   ├── users.py         # CRUD /users
│   │   ├── dashboard.py     # GET /dashboard/stats|monthly|top|…
│   │   └── ws_router.py     # WS /ws?token=JWT
│   └── requirements.txt
├── client/
│   ├── main.py              # Entrada: verifica deps y abre login
│   ├── config.py            # Colores, fuentes, SERVER_URL
│   ├── api_client.py        # Drop-in para Database: misma interfaz
│   ├── ws_client.py         # WS en hilo daemon con reconexión
│   ├── session.py           # Usuario activo + JWT token
│   └── views/
│       ├── widgets.py       # StyledTreeview con sort callback
│       ├── login.py         # Autenticación vía API
│       ├── app.py           # Ventana principal + WS events
│       ├── dashboard.py     # KPIs, gráficas, tablas; refresh()
│       ├── inventory.py     # CRUD productos + sort server-side
│       ├── entries.py       # Entradas + sort historial
│       ├── exits.py         # Salidas + sort historial
│       ├── users.py         # CRUD usuarios + sort
│       ├── reports.py       # Reportes filtrados + sort + CSV
│       ├── scanner.py       # Scanner con acción rápida
│       ├── labels.py        # Generación de etiquetas
│       ├── data_view.py     # Import/export CSV
│       └── settings_view.py # Preferencias locales del cliente
├── database/
│   └── schema.sql           # CREATE TABLE + índices MySQL
└── README.md
```

---

## Sincronización en tiempo real

```
Cliente A registra entrada
    │
    └─► POST /movements
            │
            ├─► MySQL: SELECT FOR UPDATE (bloqueo de fila)
            ├─► UPDATE products SET stock = stock + qty
            ├─► INSERT INTO movements …
            └─► WebSocket broadcast a TODOS los clientes:
                {
                  "event": "movement_created",
                  "data": {
                    "code": "ELEC-001",
                    "movement_type": "entrada",
                    "quantity": 5,
                    "new_stock": 50,
                    "user": "jlopez"
                  }
                }

Cliente B recibe evento WS
    │
    └─► _handle_ws_event()
            │
            ├─► Actualiza notificación en topbar
            └─► Llama refresh() en la vista activa
```

---

## Ordenamiento de columnas

Todas las tablas soportan click en el encabezado:

- **Inventario, Usuarios**: envía `sort_by` + `sort_order` al backend → SQL `ORDER BY`
- **Entradas, Salidas, Reportes**: idem, el backend ordena los resultados
- **Dashboard, Labels, Scanner**: orden local en memoria (datos ya cargados)
- Indicador visual `▲`/`▼` en el encabezado de la columna activa

---

## Despliegue en producción

### Opción A – VPS propio (recomendado para empresas)
```bash
# En el servidor VPS (Ubuntu 22.04)
sudo apt install mysql-server python3.11 python3-pip nginx
pip install uvicorn gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Opción B – Railway.app (deploy automático)
1. Subir `backend/` a GitHub
2. Conectar repo en railway.app
3. Configurar variables de entorno (MySQL, SECRET_KEY)
4. Railway asigna URL pública automáticamente

### Opción C – Servidor local de red (para empresas sin internet)
```bash
# En una PC del servidor de la empresa
uvicorn main:app --host 0.0.0.0 --port 8000
# Clientes usan la IP local: http://192.168.1.X:8000
```

---

## Payloads de ejemplo

### Login
```
POST /auth/login
{"username": "admin", "password": "admin123"}

Respuesta:
{"access_token": "eyJ…", "token_type": "bearer",
 "user_id": 1, "username": "admin", "name": "Administrador", "role": "admin"}
```

### Registrar entrada con stock atómico
```
POST /movements
Authorization: Bearer eyJ…
{"product_id": 1, "type": "entrada", "quantity": 10, "notes": "Compra proveedor"}

Respuesta 201:
{"id": 45, "product_id": 1, "type": "entrada", "quantity": 10,
 "code": "ELEC-001", "description": "Cable HDMI 2m", "user_name": "admin",
 "created_at": "2026-05-07T18:30:00"}

WS broadcast simultáneo:
{"event": "movement_created", "data": {"code": "ELEC-001", "new_stock": 55, …}}
```

### Listar inventario con ordenamiento
```
GET /products?sort_by=stock&sort_order=asc&category=Electrónicos
Authorization: Bearer eyJ…
```
