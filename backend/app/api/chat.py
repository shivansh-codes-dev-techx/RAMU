from fastapi import APIRouter, Depends, HTTPException
import logging
from pydantic import BaseModel, Field, field_validator
from app.services.ai_factory import get_ai_provider
from app.services.ai_provider import ChatMessage, AIProvider
from app.services.ai_provider import (
    ProviderUnavailableError,
    ProviderTimeoutError,
    ProviderModelNotFoundError,
    ProviderResponseError,
    ProviderError,
    ProviderConfigurationError,
    ProviderAuthenticationError,
    ProviderHTTPError,
    ProviderRateLimitError,
)
from app.services.scope_guard import ScopeGuard
from app.services.district_names import find_district_in_text
from app.agents.orchestrator import RAMUOrchestrator
from app.rag.retriever import Retriever
from app.database.session import get_db
from app.models.farmer_profile import FarmerProfile
from app.models.chat_turn import ChatTurn
from app.services.session_auth import create_session, require_session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from fastapi import File, Form, Header, Query, UploadFile
from PIL import Image, UnidentifiedImageError
import base64
import io
from collections import deque
from typing import Optional
import re
import uuid

router = APIRouter()
logger = logging.getLogger(__name__)

# Conversation context (last 6 entries): in-memory cache, persisted to SQLite so it survives restarts
chat_history = {}
pending_profile_updates = {}


def _history_for(db, session_id):
    if session_id not in chat_history:
        entries = []
        try:
            turns = (
                db.query(ChatTurn)
                .filter(ChatTurn.session_id == session_id)
                .order_by(ChatTurn.id.desc())
                .limit(6)
                .all()
            )
            entries = [turn.entry for turn in reversed(turns)]
        except SQLAlchemyError:
            logger.warning("chat_history_load_failed", exc_info=True)
        chat_history[session_id] = deque(entries, maxlen=6)
    return chat_history[session_id]


def _remember(db, session_id, *entries):
    for entry in entries:
        chat_history[session_id].append(entry)
        db.add(ChatTurn(session_id=session_id, entry=entry))
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.warning("chat_history_persist_failed", exc_info=True)


def _split_turn(entry):
    """A stored entry is "User: q", "RAMU: a" or "User: q\nRAMU: a" -> [(role, text), ...]."""
    if entry.startswith("User: "):
        body = entry[len("User: "):]
        marker = body.find("\nRAMU: ")
        if marker >= 0:
            return [("user", body[:marker]), ("assistant", body[marker + len("\nRAMU: "):])]
        return [("user", body)]
    if entry.startswith("RAMU: "):
        return [("assistant", entry[len("RAMU: "):])]
    return []


@router.get("/history/{session_id}")
def chat_history_endpoint(
    session_id: str,
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
    x_session_token: str = Header(default=None, alias="X-Session-Token"),
):
    """Stored conversation of the caller's own session, oldest first (same credential check as chat)."""
    require_session(db, session_id, x_session_token)
    turns = (
        db.query(ChatTurn)
        .filter(ChatTurn.session_id == session_id)
        .order_by(ChatTurn.id.desc())
        .limit(limit)
        .all()
    )
    messages = []
    for turn in reversed(turns):
        created = turn.created_at.isoformat() + ("" if turn.created_at.tzinfo else "Z") if turn.created_at else None
        for index, (role, text) in enumerate(_split_turn(turn.entry)):
            if text.strip():
                messages.append({"id": f"{turn.id}-{index}", "role": role, "text": text, "created_at": created})
    return {"session_id": session_id, "messages": messages[-limit:]}


def _provider_error_message(exc):
    if isinstance(exc, ProviderConfigurationError):
        return "AI सेवा की सेटिंग पूरी नहीं है। कृपया व्यवस्थापक से जाँच करवाएँ।"
    if isinstance(exc, ProviderAuthenticationError):
        return "AI सेवा के लिए प्रमाणीकरण असफल हुआ। कृपया व्यवस्थापक से जाँच करवाएँ।"
    if isinstance(exc, ProviderTimeoutError):
        return "AI सेवा ने उत्तर देने में देर की। कृपया थोड़ी देर बाद पुनः प्रयास करें।"
    if isinstance(exc, ProviderUnavailableError):
        return "AI सेवा अभी नेटवर्क से उपलब्ध नहीं है। कृपया थोड़ी देर बाद पुनः प्रयास करें।"
    if isinstance(exc, ProviderRateLimitError):
        return "AI सेवा पर अभी अधिक भार है। कृपया कुछ सेकंड बाद पुनः प्रयास करें।"
    if isinstance(exc, ProviderHTTPError):
        return "AI सेवा से अस्थायी HTTP प्रतिक्रिया समस्या हुई। कृपया बाद में पुनः प्रयास करें।"
    if isinstance(exc, ProviderModelNotFoundError):
        return "AI मॉडल उपलब्ध नहीं है। कृपया व्यवस्थापक से मॉडल सेटिंग जाँच करवाएँ।"
    if isinstance(exc, ProviderResponseError):
        return "AI सेवा से प्राप्त उत्तर पढ़ा नहीं जा सका। कृपया पुनः प्रयास करें।"
    return "AI सेवा में अस्थायी समस्या है। कृपया बाद में पुनः प्रयास करें।"


def _source_metadata(sources):
    normalized = []
    for source in sources or []:
        if isinstance(source, str):
            normalized.append({"kind": "reference", "name": source, "page": None, "url": None, "date": None})
            continue
        if not isinstance(source, dict):
            continue
        provider = str(source.get("source") or source.get("provider") or "")
        name = (
            source.get("title")
            or source.get("filename")
            or source.get("document")
            or source.get("name")
            or provider
            or "उपलब्ध स्रोत"
        )
        if source.get("type") == "historical_statistics":
            kind = "historical_stats"
        elif "data.gov" in provider.lower() or "agmarknet" in provider.lower():
            kind = "mandi_status_unknown"
        elif "open-meteo" in provider.lower():
            kind = "weather_status_unknown"
        elif source.get("filename") or source.get("page") or source.get("text"):
            kind = "rag"
        else:
            kind = "reference"
        normalized.append({
            "kind": kind,
            "name": name,
            "page": source.get("page"),
            "url": source.get("source_url") or source.get("url"),
            "date": source.get("updated_at") or source.get("date"),
        })
    return normalized


def _with_issued_token(payload, issued_token):
    if issued_token:
        payload["session_token"] = issued_token
    return payload


@router.post("/image")
async def image_chat_endpoint(
    file: UploadFile = File(...),
    session_id: str = Form(...),
    question: str = Form(""),
    provider: AIProvider = Depends(get_ai_provider),
    db: Session = Depends(get_db),
    x_session_token: str = Header(default=None, alias="X-Session-Token"),
):
    require_session(db, session_id, x_session_token)
    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    allowed_formats = {"JPEG", "PNG", "WEBP"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="केवल JPG, PNG या WEBP चित्र स्वीकार किए जाते हैं।")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="चित्र 10 MB से छोटा होना चाहिए।")
    if not content:
        raise HTTPException(status_code=400, detail="चित्र फ़ाइल खाली है।")

    try:
        with Image.open(io.BytesIO(content)) as image:
            image.verify()
        with Image.open(io.BytesIO(content)) as image:
            if image.format not in allowed_formats:
                raise HTTPException(status_code=415, detail="अमान्य चित्र फ़ॉर्मेट।")
            mime_by_format = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
            if mime_by_format.get(image.format) != file.content_type:
                raise HTTPException(status_code=415, detail="चित्र का declared और वास्तविक प्रकार मेल नहीं खाते।")
            width, height = image.size
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(status_code=400, detail="वैध चित्र फ़ाइल नहीं मिली।")
    if width < 32 or height < 32 or width > 8192 or height > 8192:
        raise HTTPException(status_code=400, detail="चित्र का आकार अनुमत सीमा से बाहर है।")

    profile = db.query(FarmerProfile).filter(FarmerProfile.session_id == session_id).first()
    profile_context = ""
    if profile:
        profile_context = ", ".join(
            f"{key}: {value}"
            for key, value in {
                "district": profile.district,
                "soil": profile.soil_type,
                "current_crops": profile.current_crops,
                "irrigation": profile.irrigation_available,
            }.items()
            if value not in (None, "", [], {})
        )

    retriever = Retriever()
    crop = "wheat" if any(term in (question or "").lower() for term in ("गेहूँ", "wheat")) else "rice" if any(term in (question or "").lower() for term in ("धान", "paddy", "rice")) else None
    evidence = retriever.search(question or "फसल के पत्तों पर दिखाई देने वाली समस्या", top_k=3, filter_crop=crop)
    evidence_context = "\n".join(
        f"Source: {item.get('metadata', {}).get('title')}, page {item.get('metadata', {}).get('page')}: {item.get('metadata', {}).get('text')}"
        for item in evidence
    )

    prompt = f"""
आप एक कृषि दृश्य-जाँच सहायक हैं। यह निश्चित निदान नहीं है।
किसान का प्रश्न: {question or 'इस फसल चित्र की जाँच करें'}
किसान विवरण: {profile_context or 'उपलब्ध नहीं'}
केवल उपलब्ध प्रमाणों का प्रयोग करें:
{evidence_context or 'विश्वसनीय RAG प्रमाण उपलब्ध नहीं'}

उत्तर सरल देवनागरी हिंदी में दें और स्पष्ट रूप से अलग करें:
1. चित्र में दिखाई देने वाली वस्तुनिष्ठ टिप्पणियाँ
2. संभावित फसल
3. संभावित रोग/कीट/पोषक कमी/जल तनाव या पर्यावरणीय कारण
4. अनिश्चितता और वैकल्पिक व्याख्याएँ
5. अतिरिक्त जानकारी जो निदान के लिए आवश्यक है
6. अगले निरीक्षण कदम
किसी रसायन/कीटनाशक की मात्रा न दें। यदि प्रमाण पर्याप्त नहीं है तो स्पष्ट करें।
"""
    encoded = base64.b64encode(content).decode("ascii")
    mime = file.content_type
    data_url = f"data:{mime};base64,{encoded}"

    from app.services.vision_service import VisionService

    try:
        result = await VisionService(provider).analyze(prompt, data_url)
    except ProviderError as exc:
        raise HTTPException(status_code=422, detail=_provider_error_message(exc))
    except Exception as exc:
        logger.exception("Unexpected vision analysis failure")
        raise HTTPException(status_code=502, detail="छवि विश्लेषण सेवा उपलब्ध नहीं है।")

    return {
        "session_id": session_id,
        "response": result,
        "sources": [item.get("metadata", {}) for item in evidence],
        "source_metadata": _source_metadata([item.get("metadata", {}) for item in evidence]),
        "analysis_type": "vision",
    }

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: Optional[str] = None
    district: Optional[str] = None
    season: Optional[str] = None
    soil: Optional[str] = None
    farmer_profile: Optional[dict] = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must not be empty")
        return value

@router.post("")
async def chat_endpoint(
    request: ChatRequest,
    provider: AIProvider = Depends(get_ai_provider),
    db: Session = Depends(get_db),
    x_session_token: str = Header(default=None, alias="X-Session-Token"),
):
    issued_token = None
    if request.session_id:
        require_session(db, request.session_id, x_session_token)
        session_id = request.session_id
    else:
        session_id, issued_token = create_session(db)

    context = "\n".join(_history_for(db, session_id))

    profile = db.query(FarmerProfile).filter(FarmerProfile.session_id == session_id).first()

    confirmation = request.message.strip()
    if session_id in pending_profile_updates and confirmation in {"हाँ", "हां", "yes", "confirm", "पुष्टि"}:
        update = pending_profile_updates.pop(session_id)
        if profile:
            for key, value in update.items():
                if getattr(profile, key, None) in (None, "", [], {}):
                    setattr(profile, key, value)
        else:
            profile = FarmerProfile(session_id=session_id, **update)
            db.add(profile)
        db.commit()
        db.refresh(profile)
        _remember(db, session_id, f"User: {request.message}", "RAMU: जानकारी सहेज ली गई।")
        result = {"session_id": session_id, "response": "जानकारी सहेज ली गई।"}
        if issued_token:
            result["session_token"] = issued_token
        return result

    district_match = re.search(
        r"(?:मेरा जिला|district)\s*(?:है|:|-)?\s*([^\s,]+)",
        request.message,
        flags=re.I,
    )
    if district_match:
        district = district_match.group(1).strip("।,. ")
        if profile and profile.district and profile.district != district:
            return _with_issued_token({
                "session_id": session_id,
                "response": f"वर्तमान प्रोफ़ाइल में जिला {profile.district} है। क्या आप इसे {district} से बदलना चाहते हैं? कृपया पुष्टि करें।",
            }, issued_token)
        pending_profile_updates[session_id] = {"district": district}
        return _with_issued_token({
            "session_id": session_id,
            "response": f"क्या मैं जिला {district} को आपकी प्रोफ़ाइल में सहेजूँ? कृपया हाँ/नहीं में पुष्टि करें।",
        }, issued_token)

    farmer_info = {
        "district": profile.district if profile else request.district,
        "season": profile.current_season if profile else request.season,
        "soil": profile.soil_type if profile else request.soil,
        "village": profile.village if profile else None,
        "land_area": profile.land_area if profile else None,
        "land_unit": profile.land_unit if profile else None,
        "irrigation_available": profile.irrigation_available if profile else None,
        "water_source": profile.water_source if profile else None,
        "current_crops": profile.current_crops if profile else None,
        "primary_crops": profile.primary_crops if profile else None,
    }
    farmer_info = {key: value for key, value in farmer_info.items() if value not in (None, "", [], {})}

    if (
        not farmer_info.get("district")
        and not find_district_in_text(request.message)
        and any(word in request.message for word in ("किस किस्म", "कौन-सी किस्म", "बुवाई", "कौन सी किस्म"))
    ):
        return _with_issued_token({
            "session_id": session_id,
            "response": "सही किस्म और तैयारी के लिए आपका जिला/क्षेत्र बताएं। क्या आप जिला प्रोफ़ाइल में जोड़ना चाहते हैं?",
        }, issued_token)

    try:
        guard = ScopeGuard(provider)
        scope_result = await guard.check_scope(request.message, context=context)
    except ProviderError as exc:
        if isinstance(exc, ProviderTimeoutError):
            status_code = 504
        elif isinstance(exc, ProviderRateLimitError):
            status_code = 429
        else:
            status_code = 503
        raise HTTPException(status_code=status_code, detail=_provider_error_message(exc))

    if scope_result.classification == "OUT_OF_SCOPE":
        _remember(db, session_id, f"User: {request.message}", "RAMU: कृषि सहायक सीमा का उत्तर")
        return _with_issued_token({
            "session_id": session_id,
            "response": "मैं RAMU हूँ, उत्तर प्रदेश के किसानों के लिए बनाया गया कृषि सहायक। मैं खेती, फसल, मिट्टी, सिंचाई, मौसम, मंडी भाव और कृषि योजनाओं से जुड़े सवालों में मदद कर सकता हूँ। कृपया खेती से संबंधित कोई सवाल पूछें."
        }, issued_token)

    if scope_result.classification == "NEEDS_CLARIFICATION":
        response_text = scope_result.clarification_question or "क्या आप खेती से संबंधित अपना सवाल स्पष्ट कर सकते हैं?"
        _remember(db, session_id, f"User: {request.message}", f"RAMU: {response_text}")
        return _with_issued_token({
            "session_id": session_id,
            "response": response_text
        }, issued_token)

    # IN_SCOPE (Use Orchestrator)
    try:
        retriever = Retriever()
        orchestrator = RAMUOrchestrator(provider, retriever=retriever)
        request_profile = dict(request.farmer_profile or {})
        if request.district:
            request_profile.setdefault("district", request.district)
        if request.season:
            request_profile.setdefault("season", request.season)
        if request.soil:
            request_profile.setdefault("soil", request.soil)
        combined_farmer_info = {**request_profile, **farmer_info}
        result = await orchestrator.route_and_get_response(
            request.message,
            context=context,
            farmer_info=combined_farmer_info,
        )

        # Update context
        _remember(db, session_id, f"User: {request.message}\nRAMU: {result['response']}")

        return _with_issued_token({
            "session_id": session_id,
            "response": result['response'],
            "sources": result.get('sources', []),
            "source_metadata": _source_metadata(result.get('sources', [])),
        }, issued_token)
    except ProviderError as exc:
        if isinstance(exc, ProviderTimeoutError):
            status_code = 504
        elif isinstance(exc, ProviderRateLimitError):
            status_code = 429
        else:
            status_code = 503
        raise HTTPException(status_code=status_code, detail=_provider_error_message(exc))
    except Exception as exc:
        logger.exception("Unhandled AI chat request failure")
        raise HTTPException(status_code=502, detail="AI chat request failed unexpectedly.")
