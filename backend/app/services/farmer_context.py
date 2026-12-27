from dataclasses import asdict, dataclass
from typing import Any
from sqlalchemy.orm import Session, selectinload
from app.models.account import FarmerAccount, FarmPlot
from app.models.farmer_profile import FarmerProfile

@dataclass
class FarmerContext:
    account_id: int
    name: str | None = None
    state: str | None = None
    district: str | None = None
    block_tehsil: str | None = None
    village: str | None = None
    preferred_language: str = "hi"
    farms: list[dict[str, Any]] | None = None

def load_farmer_context(db: Session, account_id: int) -> dict[str, Any]:
    account = db.get(FarmerAccount, account_id)
    if not account: return {}
    farms = db.query(FarmPlot).options(selectinload(FarmPlot.crops)).filter_by(account_id=account_id).all()
    result = FarmerContext(account_id=account.id, name=account.name, state=account.state, district=account.district, block_tehsil=account.block_tehsil, village=account.village, preferred_language=account.preferred_language, farms=[])
    for farm in farms:
        result.farms.append({"plot_id": farm.id, "area": farm.area, "area_unit": farm.area_unit, "soil_type": farm.soil_type, "irrigation_type": farm.irrigation_type, "water_source": farm.water_source, "crops": [{"crop_name": c.crop_name, "cultivated_area": c.cultivated_area, "area_unit": c.area_unit, "sowing_date": c.sowing_date, "current_stage": c.current_stage, "season": c.season, "next_crop_plan": c.next_crop_plan} for c in farm.crops]})
    return asdict(result)
