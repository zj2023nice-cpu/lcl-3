from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class BreweryCreate(BaseModel):
    name: str
    address: Optional[str] = None


class BreweryUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None


class BreweryResponse(BaseModel):
    id: int
    name: str
    address: Optional[str]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
