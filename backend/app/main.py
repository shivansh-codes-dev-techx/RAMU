from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import re
import uuid
from app.core.config import get_settings
from app.core.request_context import request_id_var
from app.core.rate_limit import RateLimiter
from app.api import router as api_router
from app.api.chat import router as chat_router
from app.api.profiles import router as profiles_router
from app.api.sessions import router as sessions_router
from app.api.marketplace import router as marketplace_router
from app.database.session import Base, engine
from app.models import farmer_profile  # noqa: F401
from app.models import session as session_model  # noqa: F401
from app.models import gov_data  # noqa: F401
from app.models import account  # noqa: F401
from app.api.auth import router as auth_router
from app.api.farms import router as farms_router
from app.api.insights import router as insights_router
from app.api.locations import router as locations_router
from app.api.crop_plans import router as crop_plans_router
from app.api.residue import router as residue_router
from app.api.agent_demo import router as agent_demo_router

settings = get_settings()
_is_production = settings.APP_ENV.lower() == "production"


@asynccontextmanager
async def lifespan(_app):
    try:
        yield
    finally:
        from app.services.ai_provider import close_shared_gemini_clients
        await close_shared_gemini_clients()


# API docs/schema are hidden in production.
app = FastAPI(
    title="RAMU API",
    lifespan=lifespan,
    docs_url=None if _is_production else "/docs",
    redoc_url=None if _is_production else "/redoc",
    openapi_url=None if _is_production else "/openapi.json",
)
if settings.AUTO_CREATE_SCHEMA:
    Base.metadata.create_all(bind=engine)

allowed_origins = [
    origin.strip()
    for origin in settings.CORS_ALLOWED_ORIGINS.split(",")
    if origin.strip() and origin.strip() != "*"
]
_limiter = RateLimiter(settings.RATE_LIMIT_CHAT_PER_MINUTE, settings.RATE_LIMIT_SESSIONS_PER_MINUTE)


@app.middleware("http")
async def rate_limit(request, call_next):
    bucket = _limiter.bucket_for(request.method, request.url.path)
    if bucket:
        client = request.client.host if request.client else "unknown"
        allowed, retry_after = _limiter.check(client, bucket)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "बहुत ज़्यादा अनुरोध हो गए हैं। कृपया थोड़ी देर बाद फिर कोशिश करें।"},
                headers={"Retry-After": str(retry_after)},
            )
    return await call_next(request)


@app.middleware("http")
async def add_request_id(request, call_next):
    incoming = request.headers.get("X-Request-ID", "")
    request_id = incoming if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", incoming) else str(uuid.uuid4())
    token = request_id_var.set(request_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        request_id_var.reset(token)


# Added last so CORS is the outermost middleware (429 responses still carry CORS headers).
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=bool(allowed_origins),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "RAMU Backend"}

@app.get("/ready")
def readiness_check():
    try:
        from app.rag.retriever import Retriever
        retriever = Retriever()
        if retriever.index_data:
            return {"status": "ready", "service": "RAMU Backend"}
    except (OSError, ValueError, TypeError):
        pass
    return JSONResponse(
        status_code=503,
        content={"status": "not_ready", "service": "RAMU Backend"},
    )

# Include API routers
app.include_router(api_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1/chat")
app.include_router(profiles_router, prefix="/api/v1")
app.include_router(sessions_router, prefix="/api/v1")
app.include_router(marketplace_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(farms_router, prefix="/api/v1")
app.include_router(insights_router, prefix="/api/v1")
app.include_router(locations_router, prefix="/api/v1")
app.include_router(crop_plans_router, prefix="/api/v1")
app.include_router(residue_router, prefix="/api/v1")
app.include_router(agent_demo_router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
