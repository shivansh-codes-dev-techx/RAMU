from app.core.config import get_settings
from app.services.ai_provider import OpenAICompatibleProvider, OllamaProvider, AIProvider

SUPPORTED_AI_PROVIDERS = {"ollama", "openai-compatible"}

def get_ai_provider() -> AIProvider:
    settings = get_settings()
    provider = settings.AI_PROVIDER.strip().lower()
    if provider not in SUPPORTED_AI_PROVIDERS:
        raise ValueError(
            f"Unsupported AI_PROVIDER '{settings.AI_PROVIDER}'. "
            f"Supported values: {', '.join(sorted(SUPPORTED_AI_PROVIDERS))}"
        )
    if provider == "ollama":
        return OllamaProvider(
            base_url=settings.AI_API_BASE_URL,
            model_name=settings.AI_MODEL_NAME
        )
    return OpenAICompatibleProvider(
        base_url=settings.AI_API_BASE_URL,
        api_key=settings.AI_API_KEY,
        model_name=settings.AI_MODEL_NAME,
        timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
    )
