from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship

from app.core.database import Base


class Brewery(Base):
    __tablename__ = "breweries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), nullable=False)
    address = Column(String(256), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="brewery")
    recipes = relationship("Recipe", back_populates="brewery")
    inventory_items = relationship("InventoryItem", back_populates="brewery")
