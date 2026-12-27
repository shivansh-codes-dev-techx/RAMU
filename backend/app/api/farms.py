from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, selectinload
from app.database.session import get_db
from app.models.account import FarmPlot, FarmCrop
from app.services.account_auth import current_account, require_csrf

router = APIRouter()

class FarmPayload(BaseModel):
    plot_name: Optional[str] = None
    area: float = Field(gt=0)
    area_unit: str = Field(min_length=1, max_length=20)
    soil_type: Optional[str] = None
    irrigation_type: Optional[str] = None
    water_source: Optional[str] = None

class CropPayload(BaseModel):
    crop_name: str = Field(min_length=1, max_length=120)
    cultivated_area: Optional[float] = Field(default=None, gt=0)
    area_unit: Optional[str] = None
    sowing_date: Optional[str] = None
    current_stage: Optional[str] = None
    season: Optional[str] = None
    next_crop_plan: Optional[str] = None

def farm_dict(f):
    return {"id": f.id, "plot_name": f.plot_name, "area": f.area, "area_unit": f.area_unit, "soil_type": f.soil_type, "irrigation_type": f.irrigation_type, "water_source": f.water_source, "crops": [crop_dict(c) for c in f.crops]}
def crop_dict(c): return {"id": c.id, "plot_id": c.plot_id, "crop_name": c.crop_name, "cultivated_area": c.cultivated_area, "area_unit": c.area_unit, "sowing_date": c.sowing_date, "current_stage": c.current_stage, "season": c.season, "next_crop_plan": c.next_crop_plan}
def own_farm(db, account, farm_id):
    farm = db.query(FarmPlot).filter(FarmPlot.id == farm_id, FarmPlot.account_id == account.id).first()
    if not farm: raise HTTPException(404, "खेत नहीं मिला।")
    return farm

@router.get("/farms")
def list_farms(request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db)
    farms = db.query(FarmPlot).options(selectinload(FarmPlot.crops)).filter_by(account_id=account.id).all()
    return {"farms": [farm_dict(f) for f in farms]}

@router.post("/farms", status_code=201)
def create_farm(payload: FarmPayload, request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db); require_csrf(request, db)
    farm = FarmPlot(account_id=account.id, **payload.model_dump()); db.add(farm); db.commit(); db.refresh(farm)
    return farm_dict(farm)

@router.put("/farms/{farm_id}")
def update_farm(farm_id: int, payload: FarmPayload, request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db); require_csrf(request, db); farm = own_farm(db, account, farm_id)
    for key, value in payload.model_dump().items(): setattr(farm, key, value)
    db.commit(); db.refresh(farm); return farm_dict(farm)

@router.delete("/farms/{farm_id}", status_code=204)
def delete_farm(farm_id: int, request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db); require_csrf(request, db); farm = own_farm(db, account, farm_id); db.delete(farm); db.commit()

@router.get("/farms/{farm_id}/crops")
def list_crops(farm_id: int, request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db); farm = own_farm(db, account, farm_id); return {"crops": [crop_dict(c) for c in farm.crops]}

@router.post("/farms/{farm_id}/crops", status_code=201)
def create_crop(farm_id: int, payload: CropPayload, request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db); require_csrf(request, db); own_farm(db, account, farm_id)
    crop = FarmCrop(plot_id=farm_id, **payload.model_dump()); db.add(crop); db.commit(); db.refresh(crop); return crop_dict(crop)

def own_crop(db, account, crop_id):
    crop = db.query(FarmCrop).join(FarmPlot).filter(FarmCrop.id == crop_id, FarmPlot.account_id == account.id).first()
    if not crop: raise HTTPException(404, "फसल नहीं मिली।")
    return crop

@router.put("/crops/{crop_id}")
def update_crop(crop_id: int, payload: CropPayload, request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db); require_csrf(request, db); crop = own_crop(db, account, crop_id)
    for key, value in payload.model_dump().items(): setattr(crop, key, value)
    db.commit(); db.refresh(crop); return crop_dict(crop)

@router.delete("/crops/{crop_id}", status_code=204)
def delete_crop(crop_id: int, request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db); require_csrf(request, db); db.delete(own_crop(db, account, crop_id)); db.commit()
