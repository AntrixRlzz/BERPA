"""
backend/main.py – Punto de entrada FastAPI.
Crea tablas, siembra datos y monta todos los routers.
"""
import logging
from contextlib import asynccontextmanager
from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from config import settings
from database import engine, AsyncSessionLocal, Base
from models import User, Setting, Product
from auth import hash_password
from routers.auth_router import router as auth_router
from routers.products    import router as products_router
from routers.movements   import router as movements_router
from routers.users       import router as users_router
from routers.dashboard   import router as dashboard_router
from routers.ws_router   import router as ws_router

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("main")


async def _seed() -> None:
    async with AsyncSessionLocal() as db:
        if (await db.execute(select(User))).first():
            return
        for u in [
            User(name="Administrador", username="admin",   password=hash_password("admin123"), role="admin"),
            User(name="Juan López",    username="jlopez",  password=hash_password("user123"),  role="usuario"),
            User(name="María García",  username="mgarcia", password=hash_password("user123"),  role="usuario"),
        ]:
            db.add(u)
        for p in [
            Product(code="ELEC-001",description="Cable HDMI 2m",     category="Electrónicos",   location="Almacén A",        unit="piezas",stock=45,min_stock=10,shelf_letter="A",shelf_number="03"),
            Product(code="ELEC-002",description="Teclado USB",        category="Electrónicos",   location="Almacén A",        unit="piezas",stock=18,min_stock=5, shelf_letter="A",shelf_number="04"),
            Product(code="ELEC-003",description="Mouse Inalámbrico",  category="Electrónicos",   location="Almacén B",        unit="piezas",stock=3, min_stock=5, shelf_letter="B",shelf_number="01"),
            Product(code="HERR-001",description="Desarmador Cruz",    category="Herramientas",   location="Bodega Principal", unit="piezas",stock=25,min_stock=8, shelf_letter="C",shelf_number="02"),
            Product(code="CONS-001",description="Papel Bond A4",      category="Consumibles",    location="Almacén C",        unit="cajas", stock=60,min_stock=20,shelf_letter="D",shelf_number="01"),
            Product(code="CONS-002",description="Tóner HP LaserJet",  category="Consumibles",    location="Almacén C",        unit="piezas",stock=2, min_stock=3, shelf_letter="D",shelf_number="02"),
            Product(code="MATM-001",description="Cobre en rollo 10m", category="Materia Prima",  location="Almacén B",        unit="rollos",stock=12,min_stock=4, shelf_letter="E",shelf_number="05"),
            Product(code="REFC-001",description="Filtro de Aire",     category="Refacciones",    location="Bodega Secundaria",unit="piezas",stock=7, min_stock=3, shelf_letter="F",shelf_number="01"),
            Product(code="REFC-002",description="Correa Distribución",category="Refacciones",    location="Bodega Secundaria",unit="piezas",stock=2, min_stock=4, shelf_letter="F",shelf_number="02"),
            Product(code="PROD-001",description="Ensamble Tablero",   category="Prod. Terminado",location="Piso Producción",  unit="piezas",stock=15,min_stock=5, shelf_letter="G",shelf_number="01"),
        ]:
            db.add(p)
        for s in [
            Setting(key="company_name",value="Mi Empresa S.A."),
            Setting(key="currency",value="MXN"),
            Setting(key="low_stock_alert",value="5"),
            Setting(key="license_expiry",value=str(date.today()+timedelta(days=365))),
        ]:
            db.add(s)
        await db.commit()
        logger.info("Datos iniciales insertados")


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _seed()
    logger.info(f"Servidor {settings.APP_NAME} v{settings.APP_VERSION} listo")
    yield
    await engine.dispose()


app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(auth_router,      prefix="/auth",      tags=["Auth"])
app.include_router(products_router,  prefix="/products",  tags=["Productos"])
app.include_router(movements_router, prefix="/movements", tags=["Movimientos"])
app.include_router(users_router,     prefix="/users",     tags=["Usuarios"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])
app.include_router(ws_router,                             tags=["WebSocket"])

@app.get("/health")
async def health():
    return {"status": "ok", "version": settings.APP_VERSION,
            "connections": __import__("ws_manager").manager.total_connections}
