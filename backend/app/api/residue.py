from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.data_sources.ps14_demo_data import PS14_CATEGORIES, PS14_LISTINGS
from app.services.residue_engine import analyze_residue

router = APIRouter()


class ResidueRequest(BaseModel):
    crop: str = Field(min_length=1, max_length=80)
    district: str = Field(min_length=1, max_length=96)
    area: float = Field(gt=0, le=100000)
    area_unit: str
    residue_type: str = Field(min_length=1, max_length=100)
    quantity: Optional[float] = Field(default=None, ge=0)
    machinery: str = ""
    intended_use: str = Field(min_length=1, max_length=80)


@router.get("/residue-directory")
def residue_directory(category: Optional[str] = None, district: Optional[str] = None, residue_type: Optional[str] = None):
    items = [item for item in PS14_LISTINGS if (not category or item["category"] == category) and (not district or item["district"] == district) and (not residue_type or residue_type in item["supported_residue_types"])]
    return {"data_type": "DEMO DATA", "categories": PS14_CATEGORIES, "items": items}


@router.post("/residue-analysis")
def residue_analysis(payload: ResidueRequest):
    if payload.area_unit not in {"acre", "hectare"}:
        raise HTTPException(status_code=422, detail="क्षेत्रफल के लिए एकड़ या हेक्टेयर चुनें।")
    if payload.crop not in {"धान", "गेहूँ"} or payload.residue_type not in {"धान का पुआल", "गेहूँ का अवशेष"}:
        raise HTTPException(status_code=422, detail="डेमो में केवल धान और गेहूँ के अवशेष उपलब्ध हैं।")
    return analyze_residue(**payload.model_dump())
