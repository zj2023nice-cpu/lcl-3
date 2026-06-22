import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Text, Enum, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.core.database import Base


class AdditionTypeEnum(enum.Enum):
    boil_start = "boil_start"
    boil = "boil"
    whirlpool = "whirlpool"
    dry_hop = "dry_hop"


class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), nullable=False)
    name_pinyin = Column(String(64), nullable=True)
    tags = Column(JSON, nullable=True)
    brewery_id = Column(Integer, ForeignKey("breweries.id"), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    current_version_id = Column(Integer, ForeignKey("recipe_versions.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    brewery = relationship("Brewery", back_populates="recipes")
    creator = relationship("User", back_populates="created_recipes", foreign_keys=[created_by])
    current_version = relationship("RecipeVersion", foreign_keys=[current_version_id], back_populates="current_for_recipe", uselist=False)
    versions = relationship("RecipeVersion", back_populates="recipe", foreign_keys="RecipeVersion.recipe_id")


class RecipeView(Base):
    __tablename__ = "recipe_views"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(128), nullable=False)
    filters = Column(JSON, nullable=False)
    sort_by = Column(String(64), nullable=True)
    sort_order = Column(String(8), nullable=True, default="desc")
    is_default = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User")


class RecipeVersion(Base):
    __tablename__ = "recipe_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    recipe_id = Column(Integer, ForeignKey("recipes.id"), nullable=False)
    version_number = Column(Integer, nullable=False)
    target_volume_liters = Column(Float, nullable=False)
    fermentation_days = Column(Integer, nullable=True, default=14)
    conditioning_days = Column(Integer, nullable=True, default=7)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    recipe = relationship("Recipe", back_populates="versions", foreign_keys=[recipe_id])
    current_for_recipe = relationship("Recipe", back_populates="current_version", foreign_keys="Recipe.current_version_id")
    malt_bill = relationship("MaltBillItem", back_populates="version", cascade="all, delete-orphan")
    hop_schedule = relationship("HopScheduleItem", back_populates="version", cascade="all, delete-orphan")
    yeast_selections = relationship("YeastSelection", back_populates="version", cascade="all, delete-orphan")
    water_profiles = relationship("WaterProfile", back_populates="version", cascade="all, delete-orphan")
    batches = relationship("Batch", back_populates="recipe_version")


class MaltBillItem(Base):
    __tablename__ = "malt_bill_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    version_id = Column(Integer, ForeignKey("recipe_versions.id"), nullable=False)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=True)
    name = Column(String(128), nullable=True)
    weight_kg = Column(Float, nullable=False)
    potential_yield = Column(Float, nullable=True)

    version = relationship("RecipeVersion", back_populates="malt_bill")
    inventory_item = relationship("InventoryItem", back_populates="malt_bill_items")


class HopScheduleItem(Base):
    __tablename__ = "hop_schedule_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    version_id = Column(Integer, ForeignKey("recipe_versions.id"), nullable=False)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=True)
    name = Column(String(128), nullable=True)
    weight_g = Column(Float, nullable=False)
    aa_percent = Column(Float, nullable=True)
    add_time_minutes = Column(Float, nullable=True)
    addition_type = Column(Enum(AdditionTypeEnum), nullable=False)

    version = relationship("RecipeVersion", back_populates="hop_schedule")
    inventory_item = relationship("InventoryItem", back_populates="hop_schedule_items")


class YeastSelection(Base):
    __tablename__ = "yeast_selections"

    id = Column(Integer, primary_key=True, autoincrement=True)
    version_id = Column(Integer, ForeignKey("recipe_versions.id"), nullable=False)
    strain_name = Column(String(128), nullable=False)
    pitch_rate = Column(Float, nullable=True)
    cell_count = Column(Float, nullable=True)

    version = relationship("RecipeVersion", back_populates="yeast_selections")


class WaterProfile(Base):
    __tablename__ = "water_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    version_id = Column(Integer, ForeignKey("recipe_versions.id"), nullable=False)
    source_ca = Column(Float, nullable=True)
    source_mg = Column(Float, nullable=True)
    source_na = Column(Float, nullable=True)
    source_so4 = Column(Float, nullable=True)
    source_cl = Column(Float, nullable=True)
    source_hco3 = Column(Float, nullable=True)
    target_style = Column(String(64), nullable=True)
    adjustments = Column(JSON, nullable=True)

    version = relationship("RecipeVersion", back_populates="water_profiles")
