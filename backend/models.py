"""
backend/models.py – Modelos ORM SQLAlchemy para MySQL.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey,
    Enum, SmallInteger, Index,
)
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    name       = Column(String(100), nullable=False)
    username   = Column(String(50),  nullable=False, unique=True)
    password   = Column(String(255), nullable=False)             # bcrypt
    role       = Column(Enum("admin", "usuario"), nullable=False, default="usuario")
    active     = Column(SmallInteger, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    movements  = relationship("Movement", back_populates="user", lazy="select")


class Product(Base):
    __tablename__ = "products"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    code         = Column(String(30),  nullable=False, unique=True)
    description  = Column(String(200), nullable=False)
    category     = Column(String(60),  nullable=False)
    location     = Column(String(100), nullable=False)
    unit         = Column(String(20),  nullable=False, default="piezas")
    stock        = Column(Integer,     nullable=False, default=0)
    min_stock    = Column(Integer,     nullable=False, default=5)
    image_path   = Column(String(500), nullable=True)
    shelf_letter = Column(String(1),   nullable=True)
    shelf_number = Column(String(3),   nullable=True)
    created_at   = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at   = Column(DateTime, nullable=False, default=datetime.utcnow,
                          onupdate=datetime.utcnow)

    movements = relationship("Movement", back_populates="product", lazy="select")

    __table_args__ = (
        Index("idx_category", "category"),
        Index("idx_stock", "stock"),
    )


class Movement(Base):
    __tablename__ = "movements"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False)
    type       = Column(Enum("entrada", "salida"), nullable=False)
    quantity   = Column(Integer, nullable=False)
    notes      = Column(Text, nullable=True, default="")
    user_id    = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    product = relationship("Product", back_populates="movements", lazy="joined")
    user    = relationship("User",    back_populates="movements", lazy="joined")

    __table_args__ = (
        Index("idx_mov_product", "product_id"),
        Index("idx_mov_date",    "created_at"),
        Index("idx_mov_type",    "type"),
    )


class Setting(Base):
    __tablename__ = "settings"

    key   = Column(String(60), primary_key=True)
    value = Column(Text, nullable=False)
