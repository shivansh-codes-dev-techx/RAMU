from app.core.config import get_settings
from app.services.ai_provider import GeminiProvider, OpenAICompatibleProvider, OllamaProvider, AIProvider

SUPPORTED_AI_PROVIDERS = {"gemini", "ollama", "openai-compatible"}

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
    if provider == "gemini":
        return GeminiProvider(
            api_key=settings.GEMINI_API_KEY,
            model_name=settings.GEMINI_MODEL,
            base_url=settings.GEMINI_API_BASE_URL,
            timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
            temperature=settings.AI_TEMPERATURE,
            top_p=settings.AI_TOP_P,
        )
    return OpenAICompatibleProvider(
        base_url=settings.AI_API_BASE_URL,
        api_key=settings.AI_API_KEY,
        model_name=settings.AI_MODEL_NAME,
        timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
    )
