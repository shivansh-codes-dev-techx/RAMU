from fastapi import APIRouter

from app.services.district_names import district_options

router = APIRouter(prefix="/locations")


@router.get("/districts")
def districts():
    return {"state": "उत्तर प्रदेश", "districts": district_options()}
