"""
backend/routers/dashboard.py – Estadísticas en tiempo real para el dashboard.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case, text
from datetime import date

from database import get_db
from models import Product, Movement, User
from schemas import DashboardStats, DailyMovement, TopProduct, StockByLocation
from auth import get_current_user

router = APIRouter()


@router.get("/stats", response_model=DashboardStats)
async def get_stats(db: AsyncSession = Depends(get_db),
                    _: User = Depends(get_current_user)):
    today   = date.today()
    month_s = today.replace(day=1).strftime("%Y-%m-%d")
    today_s = today.strftime("%Y-%m-%d")

    total_products = (await db.execute(select(func.count(Product.id)))).scalar_one()

    total_entries = (await db.execute(
        select(func.coalesce(func.sum(Movement.quantity), 0))
        .where(Movement.type == "entrada", Movement.created_at >= month_s)
    )).scalar_one()

    total_exits = (await db.execute(
        select(func.coalesce(func.sum(Movement.quantity), 0))
        .where(Movement.type == "salida", Movement.created_at >= month_s)
    )).scalar_one()

    low_stock = (await db.execute(
        select(func.count(Product.id)).where(Product.stock <= Product.min_stock)
    )).scalar_one()

    movements_today = (await db.execute(
        select(func.count(Movement.id)).where(Movement.created_at >= today_s)
    )).scalar_one()

    return DashboardStats(
        total_products=total_products,
        total_entries=int(total_entries),
        total_exits=int(total_exits),
        low_stock=low_stock,
        movements_today=movements_today,
    )


@router.get("/monthly", response_model=list[DailyMovement])
async def get_monthly(db: AsyncSession = Depends(get_db),
                      _: User = Depends(get_current_user)):
    month_s = date.today().replace(day=1).strftime("%Y-%m-%d")
    result = await db.execute(text("""
        SELECT
          DATE_FORMAT(created_at, '%d')   AS day,
          SUM(CASE WHEN type='entrada' THEN quantity ELSE 0 END) AS entries,
          SUM(CASE WHEN type='salida'  THEN quantity ELSE 0 END) AS exits
        FROM movements
        WHERE created_at >= :month_s
        GROUP BY DATE_FORMAT(created_at, '%d')
        ORDER BY day
    """), {"month_s": month_s})
    rows = result.fetchall()
    return [DailyMovement(day=r[0], entries=int(r[1]), exits=int(r[2])) for r in rows]


@router.get("/top-products", response_model=list[TopProduct])
async def get_top_products(
    n: int = 5,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(text("""
        SELECT p.code, p.description, SUM(m.quantity) AS total_moved
        FROM movements m
        JOIN products p ON p.id = m.product_id
        GROUP BY m.product_id
        ORDER BY total_moved DESC
        LIMIT :n
    """), {"n": n})
    rows = result.fetchall()
    return [TopProduct(code=r[0], description=r[1], total_moved=int(r[2])) for r in rows]


@router.get("/stock-by-location", response_model=list[StockByLocation])
async def get_stock_by_location(db: AsyncSession = Depends(get_db),
                                _: User = Depends(get_current_user)):
    result = await db.execute(text("""
        SELECT location, SUM(stock) AS total_stock
        FROM products
        GROUP BY location
        ORDER BY total_stock DESC
    """))
    rows = result.fetchall()
    return [StockByLocation(location=r[0], total_stock=int(r[1])) for r in rows]


@router.get("/low-stock", response_model=list[dict])
async def get_low_stock(db: AsyncSession = Depends(get_db),
                        _: User = Depends(get_current_user)):
    result = await db.execute(
        select(Product).where(Product.stock <= Product.min_stock).order_by(Product.stock)
    )
    prods = result.scalars().all()
    return [
        {"id": p.id, "code": p.code, "description": p.description,
         "location": p.location, "stock": p.stock, "min_stock": p.min_stock}
        for p in prods
    ]
