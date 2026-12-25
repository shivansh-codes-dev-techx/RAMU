from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import re
import uuid
from app.core.config import get_settings
from app.core.request_context import request_id_var
from app.api import router as api_router
from app.api.chat import router as chat_router
from app.api.profiles import router as profiles_router
from app.api.sessions import router as sessions_router
from app.database.session import Base, engine
from app.models import farmer_profile  # noqa: F401
from app.models import session as session_model  # noqa: F401

app = FastAPI(title="RAMU API")
Base.metadata.create_all(bind=engine)

settings = get_settings()
allowed_origins = [
    origin.strip()
    for origin in settings.CORS_ALLOWED_ORIGINS.split(",")
    if origin.strip() and origin.strip() != "*"
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=bool(allowed_origins),
    allow_methods=["*"],
    allow_headers=["*"],
)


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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
