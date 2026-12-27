from fastapi import APIRouter, Depends, HTTPException, Request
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
from app.services.session_auth import create_session, create_account_chat_session, require_session, require_account_session, require_cookie_owned_session
from app.services.account_auth import current_account
from app.services.farmer_context import load_farmer_context
from app.core.config import get_settings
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
            entries = [
                cleaned
                for turn in reversed(turns)
                if (cleaned := _sanitize_history_entry(turn.entry))
            ]
        except SQLAlchemyError:
            logger.warning("chat_history_load_failed", exc_info=True)
        chat_history[session_id] = deque(entries, maxlen=6)
    return chat_history[session_id]


def _remember(db, session_id, *entries):
    for entry in entries:
        cleaned = _sanitize_history_entry(entry)
        if not cleaned:
            continue
        chat_history[session_id].append(cleaned)
        db.add(ChatTurn(session_id=session_id, entry=cleaned))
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


def _sanitize_history_entry(entry):
    """Keep valid user text and non-empty assistant text without rewriting either."""
    if not isinstance(entry, str) or not entry.strip():
        return None
    parts = _split_turn(entry)
    if not parts:
        return None
    cleaned = []
    for role, text in parts:
        if not isinstance(text, str) or not text.strip():
            continue
        if role == "user":
            cleaned.append(f"User: {text}")
        elif role == "assistant":
            cleaned.append(f"RAMU: {text}")
    return "\n".join(cleaned) if cleaned else None


@router.get("/history/{session_id}")
def chat_history_endpoint(
    session_id: str,
    request: Request,
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
    x_session_token: str = Header(default=None, alias="X-Session-Token"),
):
    """Stored conversation of the caller's own session, oldest first (same credential check as chat)."""
    cookie_account = None
    try:
        cookie_account = current_account(request, db)
    except HTTPException:
        cookie_account = None
    if cookie_account:
        require_cookie_owned_session(db, session_id, cookie_account.id)
    else:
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


def _build_direct_system_message(message: str) -> str:
    prompt = (
        "आप RAMU के लिए सीधे उत्तर देने वाले Gemini हैं। किसान के प्रश्न का पहला वाक्य ही सीधा उत्तर हो। "
        "सरल, स्वाभाविक और व्याकरणिक हिंदी में लिखें, जो उत्तर प्रदेश के सामान्य किसान को आसानी से समझ आए। "
        "छोटे वाक्य रखें; केवल जरूरत होने पर छोटे बुलेट दें और अनावश्यक भूमिका, दोहराव या निष्कर्ष न जोड़ें। "
        "किसान को नाम से तभी संबोधित करें जब संदर्भ में सचमुच जरूरी हो; नाम को बार-बार न दोहराएं और बिना जरूरत अभिवादन न करें। "
        "कृषि के मानक तकनीकी शब्दों का गलत शाब्दिक अनुवाद न करें। CRI को 'क्राउन रूट इनिशिएशन (CRI) अवस्था' लिखें "
        "और जरूरत हो तो समझाएं: 'जड़ें बनने और कल्ले निकलने की शुरुआती अवस्था'। अन्य आम तकनीकी या मशीन के नाम "
        "English में रखकर उनका छोटा हिंदी अर्थ दें, यदि अनुवाद से अर्थ बिगड़ सकता हो। "
        "कृषि सलाह को सार्वभौमिक नियम की तरह न लिखें। जहां जरूरी हो वहां मिट्टी, बुवाई की तारीख, फसल की अवस्था, "
        "मौसम या सिंचाई की उपलब्धता जैसी शर्तों का उल्लेख करें। सामान्य जानकारी को जिले-विशेष या सरकारी स्वीकृत सलाह न बताएं, "
        "और अनिश्चित होने पर उसे साफ बताएं; जानकारी न गढ़ें। गैर-कृषि प्रश्न का भी सीधे, सही और संक्षिप्त उत्तर दें। "
        "किसी RAG, PDF, खोज, स्रोत या सत्यापन का दावा न करें क्योंकि इस direct mode में कोई दस्तावेज़ नहीं भेजा गया है। "
        "किसान का उपलब्ध संदर्भ उपयोग करें, लेकिन उसे उत्तर में अनावश्यक रूप से दोहराएं।"
    )
    residue_terms = (
        "पराली", "फसल अवशेष", "अवशेष", "stubble", "residue", "जलाना", "burning",
        "happy seeder", "super seeder", "mulcher", "straw management", "कम्पोस्ट", "compost",
    )
    if any(term in (message or "").lower() for term in residue_terms):
        prompt += (
            " यह फसल-अवशेष/PS14 प्रश्न है: अवशेष जलाने की सलाह कभी न दें। पहले सीधी व्यावहारिक सिफारिश दें, "
            "फिर किसान का अगला कदम, जरूरी उपकरण/संसाधन, लाभ और सीमाएं बताएं। खेत में अवशेष रखने या मिलाने की "
            "in-situ विधि, Happy Seeder/Super Seeder, Mulcher/Straw Management System, उपयुक्त incorporation, "
            "कम्पोस्ट/जैविक अपघटन, biomass collection और सुरक्षित होने पर cattle fodder जैसे विकल्पों की उपयुक्तता "
            "और सीमाएं समझाएं; किसी एक मशीन को हर खेत के लिए सही न बताएं। सलाह देते समय फसल और अवशेष का प्रकार, "
            "मात्रा, कटाई हो चुकी है या नहीं, अगली फसल, उपलब्ध मशीन, बजट और स्पष्ट रूप से दिए जिले को ध्यान में रखें। "
            "ताजा अवशेष मिलाने की सलाह से पहले समय, मिट्टी की नमी, अपघटन और nitrogen management का ध्यान रखें। "
            "कम्पोस्ट, biomass energy/industrial use, सुरक्षित चारा और collection/aggregation को resource विकल्प के रूप में बताएं, "
            "लेकिन संभावित business opportunity को पक्की आय न बताएं। स्थानीय मशीन, खरीदार, collection centre, कीमत, "
            "योजना, subsidy या income का दावा न करें; इनके लिए स्थानीय पुष्टि जरूरी बताएं। महत्वपूर्ण जानकारी न हो तो "
            "एक ही सरल follow-up सवाल पूछें, कई सवाल एक साथ नहीं।"
        )
    return prompt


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
            kind = "weather"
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
            "source_type": source.get("source_type"),
            "freshness": source.get("freshness"),
        })
    return normalized


def _with_issued_token(payload, issued_token):
    if issued_token:
        payload["session_token"] = issued_token
    return payload


@router.post("/image")
async def image_chat_endpoint(
    http_request: Request,
    file: UploadFile = File(...),
    session_id: str = Form(...),
    question: str = Form(""),
    provider: AIProvider = Depends(get_ai_provider),
    db: Session = Depends(get_db),
    x_session_token: str = Header(default=None, alias="X-Session-Token"),
):
    cookie_account = None
    try:
        cookie_account = current_account(http_request, db)
    except HTTPException:
        cookie_account = None
    if cookie_account:
        require_cookie_owned_session(db, session_id, cookie_account.id)
    else:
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

    profile_query = db.query(FarmerProfile).filter(FarmerProfile.session_id == session_id)
    if cookie_account:
        profile_query = db.query(FarmerProfile).filter(
            (FarmerProfile.session_id == session_id) | (FarmerProfile.account_id == cookie_account.id)
        )
    profile = profile_query.first()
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
    http_request: Request,
    provider: AIProvider = Depends(get_ai_provider),
    db: Session = Depends(get_db),
    x_session_token: str = Header(default=None, alias="X-Session-Token"),
):
    issued_token = None
    cookie_account = None
    try:
        cookie_account = current_account(http_request, db)
    except HTTPException:
        cookie_account = None
    if request.session_id:
        if cookie_account:
            require_cookie_owned_session(db, request.session_id, cookie_account.id)
        else:
            require_session(db, request.session_id, x_session_token)
        session_id = request.session_id
    else:
        session_id, issued_token = create_account_chat_session(db, cookie_account) if cookie_account else create_session(db)

    context = "\n".join(_history_for(db, session_id))

    profile_query = db.query(FarmerProfile).filter(FarmerProfile.session_id == session_id)
    if cookie_account:
        profile_query = db.query(FarmerProfile).filter(
            (FarmerProfile.session_id == session_id) | (FarmerProfile.account_id == cookie_account.id)
        )
    profile = profile_query.first()

    # Keep the showcase response direct, but enforce RAMU's agriculture-only
    # domain before sending a message to Gemini.
    scope_result = await ScopeGuard(provider).check_scope(request.message, context=context)
    if scope_result.classification != "IN_SCOPE":
        return _with_issued_token({
            "session_id": session_id,
            "response": "मैं केवल खेती, फसल, मिट्टी, मौसम, सिंचाई, मंडी और कृषि से जुड़े सवालों में मदद कर सकता हूँ। कृपया खेती से जुड़ा सवाल पूछें।",
            "sources": [],
            "source_metadata": [],
        }, issued_token)

    # Direct Gemini showcase mode: the chat message is sent once to the
    # configured provider. RAG, scope classification, orchestration, response
    # rewriting, and source fabrication are intentionally bypassed here.
    farmer_context = {}
    if profile:
        farmer_context = {
            key: value for key, value in {
                "name": profile.name,
                "state": profile.state,
                "district": profile.district,
                "village": profile.village,
                "land_area": profile.land_area,
                "land_unit": profile.land_unit,
                "soil_type": profile.soil_type,
                "irrigation_available": profile.irrigation_available,
                "water_source": profile.water_source,
                "primary_crops": profile.primary_crops,
                "current_crops": profile.current_crops,
            }.items()
            if value not in (None, "", [], {})
        }
    if cookie_account:
        structured_context = load_farmer_context(db, cookie_account.id)
        farmer_context.update({
            key: value for key, value in structured_context.items()
            if value not in (None, "", [], {}) and key not in {"account_id", "preferred_language"}
        })
    request_context = {
        key: value for key, value in {
            **(request.farmer_profile or {}),
            "district": request.district,
            "season": request.season,
            "soil": request.soil,
        }.items()
        if value not in (None, "", [], {})
    }
    farmer_context.update(request_context)

    system_message = _build_direct_system_message(request.message)
    user_message = request.message
    if context or farmer_context:
        user_message = (
            f"किसान का संदर्भ:\n{farmer_context or 'उपलब्ध नहीं'}\n\n"
            f"पिछली बातचीत:\n{context or 'उपलब्ध नहीं'}\n\n"
            f"नया प्रश्न:\n{request.message}"
        )
    try:
        response_text = await provider.generate_response([
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_message},
        ], max_tokens=get_settings().AI_RESPONSE_MAX_TOKENS)
        if not isinstance(response_text, str) or not response_text.strip():
            raise ProviderResponseError("Gemini returned an empty response.")
        response_text = response_text.strip()
        _remember(db, session_id, f"User: {request.message}\nRAMU: {response_text}")
        return _with_issued_token({
            "session_id": session_id,
            "response": response_text,
            "sources": [],
            "source_metadata": [],
        }, issued_token)
    except ProviderError as exc:
        if isinstance(exc, ProviderTimeoutError):
            status_code = 504
        elif isinstance(exc, ProviderRateLimitError):
            status_code = 429
        else:
            status_code = 503
        timeout_type = getattr(exc, "timeout_type", None) or "none"
        logger.warning(
            "chat_provider_error provider=%s category=%s timeout_type=%s status_code=%d",
            provider.__class__.__name__,
            exc.__class__.__name__,
            timeout_type,
            status_code,
            extra={
                "provider": provider.__class__.__name__,
                "category": exc.__class__.__name__,
                "timeout_type": timeout_type,
                "status_code": status_code,
            },
        )
        raise HTTPException(status_code=status_code, detail=_provider_error_message(exc))
    except Exception as exc:
        logger.exception("Unhandled AI chat request failure")
        raise HTTPException(status_code=502, detail="AI chat request failed unexpectedly.")
