from typing import Dict, Any, Optional
from app.services.ai_provider import ProviderError

class Agent:
    def __init__(self, provider, retriever):
        self.provider = provider
        self.retriever = retriever

    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        raise NotImplementedError("Subclasses must implement get_response")

    async def generate_safely(self, messages):
        try:
            response = await self.provider.generate_response(messages)
            if isinstance(response, str) and response.strip():
                return response.strip()
        except (ProviderError, RuntimeError):
            pass
        return None

    def structured_response(self, domain: str, response: str, sources=None, status: str = "ok", data=None):
        return {
            "domain": domain,
            "status": status,
            "response": response,
            "sources": sources or [],
            "data": data or {},
        }
