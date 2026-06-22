from datetime import datetime

from sqlalchemy import Column, Integer, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.core.database import Base


class TastingNote(Base):
    __tablename__ = "tasting_notes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    batch_id = Column(Integer, ForeignKey("batches.id"), nullable=False)
    appearance = Column(Float, nullable=True)
    aroma = Column(Float, nullable=True)
    flavor = Column(Float, nullable=True)
    mouthfeel = Column(Float, nullable=True)
    overall = Column(Float, nullable=True)
    flavor_tags = Column(JSON, nullable=True)
    comment = Column(Text, nullable=True)
    tasted_at = Column(DateTime, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    batch = relationship("Batch", back_populates="tasting_notes")
    creator = relationship("User", back_populates="tasting_notes", foreign_keys=[created_by])
