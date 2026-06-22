from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_role
from app.models import Brewery, User, RoleEnum
from app.schemas.brewery import BreweryCreate, BreweryUpdate, BreweryResponse

router = APIRouter(prefix="/api/breweries", tags=["breweries"])


@router.post("/", response_model=BreweryResponse)
def create_brewery(
    body: BreweryCreate,
    current_user: User = Depends(require_role(RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    brewery = Brewery(name=body.name, address=body.address)
    db.add(brewery)
    db.commit()
    db.refresh(brewery)
    return brewery


@router.get("/", response_model=list[BreweryResponse])
def list_breweries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == RoleEnum.super_admin:
        return db.query(Brewery).all()
    if current_user.brewery_id:
        brewery = db.query(Brewery).filter(Brewery.id == current_user.brewery_id).first()
        if brewery:
            return [brewery]
    return []


@router.get("/{brewery_id}", response_model=BreweryResponse)
def get_brewery(
    brewery_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    brewery = db.query(Brewery).filter(Brewery.id == brewery_id).first()
    if not brewery:
        raise HTTPException(status_code=404, detail="Brewery not found")
    if current_user.role != RoleEnum.super_admin and current_user.brewery_id != brewery_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return brewery


@router.put("/{brewery_id}", response_model=BreweryResponse)
def update_brewery(
    brewery_id: int,
    body: BreweryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    brewery = db.query(Brewery).filter(Brewery.id == brewery_id).first()
    if not brewery:
        raise HTTPException(status_code=404, detail="Brewery not found")
    if current_user.role != RoleEnum.super_admin:
        if current_user.role != RoleEnum.brewery_admin or current_user.brewery_id != brewery_id:
            raise HTTPException(status_code=403, detail="Access denied")
    if body.name is not None:
        brewery.name = body.name
    if body.address is not None:
        brewery.address = body.address
    db.commit()
    db.refresh(brewery)
    return brewery
