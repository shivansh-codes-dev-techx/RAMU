from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.crop_plan_engine import generate_crop_plan

router = APIRouter()


class CropPlanRequest(BaseModel):
    crop: str = Field(min_length=1, max_length=80)
    district: str = Field(min_length=1, max_length=96)
    sowing_timing: str = Field(min_length=1, max_length=40)
    area: float = Field(gt=0, le=100000)
    area_unit: str
    soil_type: str | None = None
    irrigation: str | None = None


@router.post("/crop-plan")
def crop_plan(payload: CropPlanRequest):
    if payload.area_unit not in {"acre", "hectare"}:
        raise HTTPException(status_code=422, detail="बिघा के लिए विश्वसनीय जिला-विशेष रूपांतरण उपलब्ध नहीं है। एकड़ या हेक्टेयर चुनें।")
    return generate_crop_plan(**payload.model_dump())
