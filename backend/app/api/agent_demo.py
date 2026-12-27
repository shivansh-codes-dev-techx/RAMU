from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.crop_planning import CropPlanningAgent
from app.agents.sustainable_farming import SustainableFarmingAgent
from app.agents.weather_water import WeatherWaterAgent
from app.database.session import get_db
from app.rag.retriever import Retriever
from app.models.farmer_profile import FarmerProfile
from app.services.account_auth import current_account
from app.services.ai_factory import get_ai_provider
from app.services.ai_provider import AIProvider
from app.services.session_auth import require_cookie_owned_session, require_session

router = APIRouter()


class AgentDemoRequest(BaseModel):
    agent: str = Field(pattern="^(crop_planning|weather_water|sustainable_farming)$")
    message: str = Field(min_length=1, max_length=600)
    session_id: str = Field(min_length=1, max_length=120)


@router.post("/agent-demo")
async def agent_demo(
    payload: AgentDemoRequest,
    request: Request,
    provider: AIProvider = Depends(get_ai_provider),
    db: Session = Depends(get_db),
    x_session_token: str = Header(default=None, alias="X-Session-Token"),
):
    account = None
    try:
        account = current_account(request, db)
    except HTTPException:
        pass
    if account:
        require_cookie_owned_session(db, payload.session_id, account.id)
    else:
        require_session(db, payload.session_id, x_session_token)

    # Pass only agricultural profile context to the selected agent. Credentials
    # and direct account identifiers are deliberately excluded.
    profile_query = db.query(FarmerProfile).filter(FarmerProfile.session_id == payload.session_id)
    if account:
        profile_query = db.query(FarmerProfile).filter(
            (FarmerProfile.session_id == payload.session_id) | (FarmerProfile.account_id == account.id)
        )
    profile = profile_query.first()
    profile_fields = {
        "राज्य": profile.state if profile else None,
        "जिला": profile.district if profile else None,
        "गाँव": profile.village if profile else None,
        "क्षेत्रफल": f"{profile.land_area} {profile.land_unit or ''}".strip() if profile and profile.land_area else None,
        "मिट्टी": profile.soil_type if profile else None,
        "सिंचाई": profile.irrigation_available if profile else None,
        "मुख्य फसलें": profile.primary_crops if profile else None,
        "वर्तमान फसलें": profile.current_crops if profile else None,
    }
    available_profile = "\n".join(
        f"{key}: {value}" for key, value in profile_fields.items()
        if value not in (None, "", [], {})
    )
    agent_context = (
        "किसान की उपलब्ध कृषि प्रोफ़ाइल:\n" + available_profile
        if available_profile else "किसान की अतिरिक्त कृषि प्रोफ़ाइल उपलब्ध नहीं है।"
    )

    retriever = Retriever()
    agents = {
        "crop_planning": CropPlanningAgent(provider, retriever),
        "weather_water": WeatherWaterAgent(provider, retriever),
        "sustainable_farming": SustainableFarmingAgent(provider, retriever),
    }
    try:
        result = await agents[payload.agent].get_response(payload.message, context=agent_context)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="यह AI एजेंट अभी उपलब्ध नहीं है।") from exc
    return {"agent": payload.agent, **result}
