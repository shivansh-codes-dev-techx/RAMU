from typing import Dict, Any, Optional
import logging
import time
import re
from app.agents.base import Agent
from app.agents.crop_planning import CropPlanningAgent
from app.agents.crop_health import CropHealthAgent
from app.agents.weather_water import WeatherWaterAgent
from app.agents.sustainable_farming import SustainableFarmingAgent
from app.agents.market_intelligence import MarketIntelligenceAgent
from app.services.ai_provider import ProviderError
from app.services.data_hub import DataIntegrationHub
from app.core.config import get_settings
from app.core.request_context import get_request_id

logger = logging.getLogger(__name__)

class RAMUOrchestrator:
    def __init__(self, provider, retriever):
        self.provider = provider
        self.data_hub = DataIntegrationHub(retriever)
        self.agents = {
            "crop_planning": CropPlanningAgent(provider, retriever),
            "crop_health": CropHealthAgent(provider, retriever),
            "market_intelligence": MarketIntelligenceAgent(provider, retriever, data_hub=self.data_hub),
            "weather_water": WeatherWaterAgent(provider, retriever, data_hub=self.data_hub),
            "sustainable_farming": SustainableFarmingAgent(provider, retriever),
        }

    async def route_and_get_response(
        self,
        message: str,
        context: str = "",
        farmer_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if farmer_info:
            profile = ", ".join(
                f"{key}: {value}"
                for key, value in farmer_info.items()
                if value not in (None, "")
            )
            if profile:
                context = f"{context}\nकिसान विवरण: {profile}".strip()
        # Simple intent classification prompt
        prompt = f"""
        किसान का सवाल: {message}

        इस सवाल को निम्नलिखित में से एक श्रेणी में वर्गीकृत करें:
        - crop_planning
        - crop_health
        - market_intelligence
        - weather_water
        - sustainable_farming

        उत्तर केवल श्रेणी का नाम दें।
        """

        heuristic_domains = self._heuristic_domains(message)
        if heuristic_domains:
            domains = heuristic_domains
        else:
            classification = ""
            try:
                classification_messages = [{"role": "user", "content": prompt}]
                raw_classification = await self.provider.generate_response(
                    classification_messages,
                    max_tokens=get_settings().AI_CLASSIFICATION_MAX_TOKENS,
                )
                classification = self._parse_classification(raw_classification)
            except (ProviderError, RuntimeError) as exc:
                logger.warning(
                    "orchestrator_classification_fallback",
                    extra={"failure_category": type(exc).__name__, "request_id": get_request_id()},
                )
            domains = [classification] if classification in self.agents else []

        if not domains:
            return {"domain": "clarification", "status": "ok", "response": "आपका सवाल स्पष्ट नहीं हो पाया। कृपया फसल, रोग, मौसम, मंडी भाव या खेती की विधि के बारे में थोड़ा और बताएं।", "sources": [], "data": {}}

        if len(domains) == 1:
            result = await self._execute_agent(domains[0], message, context)
            if result.get("status") == "agent_error":
                return result
            return result

        answers = []
        sources = []
        seen = set()
        for domain in domains:
            result = await self._execute_agent(domain, message, context)
            text = str(result.get("response", "")).strip()
            if text and text not in seen:
                answers.append(text)
                seen.add(text)
            for source in result.get("sources", []) or []:
                if source not in sources:
                    sources.append(source)
        return {
            "domain": "multi_domain",
            "domains": domains,
            "status": "ok",
            "response": "\n\n".join(answers),
            "sources": sources,
            "data": {},
        }

    async def _execute_agent(self, domain: str, message: str, context: str) -> Dict[str, Any]:
        started = time.monotonic()
        try:
            result = await self.agents[domain].get_response(message, context)
            duration_ms = round((time.monotonic() - started) * 1000, 2)
            logger.info(
                "agent_execution",
                extra={
                    "agent": domain,
                    "outcome": "success",
                    "failure_category": "",
                    "request_id": get_request_id(),
                    "duration_ms": duration_ms,
                },
            )
            return result
        except Exception as exc:
            duration_ms = round((time.monotonic() - started) * 1000, 2)
            category = type(exc).__name__ or "unknown"
            logger.warning(
                "agent_execution",
                extra={
                    "agent": domain,
                    "outcome": "failure",
                    "failure_category": category,
                    "request_id": get_request_id(),
                    "duration_ms": duration_ms,
                },
            )
            return {
                "domain": domain,
                "status": "agent_error",
                "response": "इस विषय की सहायता अभी पूरी नहीं हो सकी। कृपया फिर प्रयास करें।",
                "sources": [],
                "data": {},
            }

    def _heuristic_domains(self, message: str):
        text = message.lower().strip()
        def has(*terms):
            return any(re.search(rf"(?<![a-z]){re.escape(term)}(?![a-z])", text) if term.isascii() else term in text for term in terms)

        irrigation_query = self._is_irrigation_query(text)
        current_weather = self._is_current_weather_query(text)
        domains = []
        if has("बीमारी", "रोग", "कीट", "pest", "disease", "yellow leaves", "leaf spots", "rust", "धब्बे", "पाउडर", "सूखना") or any(x in text for x in ("पत्तियां पीली", "पत्तियाँ पीली", "पत्ते पीले", "पीली पत्त")):
            domains.append("crop_health")
        if any(x in text for x in ("भाव", "मंडी")) or has("price", "market"):
            domains.append("market_intelligence")
        if any(x in text for x in ("मौसम", "बारिश", "वर्षा")) or has("weather", "rain"):
            domains.append("weather_water")
        if any(word in text for word in (
            "मिट्टी", "मृदा", "जैविक", "फसल चक्र", "soil", "organic", "rotation",
            "पराली", "अवशेष", "कम्पोस्ट", "मल्चिंग", "टिकाऊ", "stubble", "residue",
            "पानी बचा", "जल संरक्षण", "जल-संरक्षण", "water conservation", "ड्रिप",
        )):
            domains.append("sustainable_farming")
        if any(word in text for word in (
            "बुवाई", "बोना", "बोएं", "किस्म", "फसल योजना", "crop planning", "sowing",
            "नर्सरी", "रोपाई", "nursery", "transplant",
        )):
            domains.append("crop_planning")
        # A short crop declaration is a contextual crop-planning follow-up.
        # Do not send it to an LLM classifier that may invent another domain.
        if not domains and not irrigation_query and not current_weather and len(text) <= 80 and any(term in text for term in ("गेहूँ", "गेहूं", "धान", "wheat", "rice", "paddy")):
            domains.append("crop_planning")
        # Irrigation is handled by the existing weather/water agent, but the
        # agent distinguishes evidence-based crop guidance from live-weather
        # decisions. Keep this branch after the more specific intent checks so
        # generic crop irrigation is not treated as a weather-only question.
        if irrigation_query or current_weather:
            if "weather_water" not in domains:
                domains.append("weather_water")
        if "crop_health" in domains:
            domains = ["crop_health"] + [d for d in domains if d != "crop_health"]
        return domains

    @staticmethod
    def _is_irrigation_query(text: str) -> bool:
        return any(term in text for term in ("सिंचाई", "irrigation", "irrigate", "watering", "पानी देना", "पानी की जरूरत"))

    @staticmethod
    def _is_current_weather_query(text: str) -> bool:
        return any(term in text for term in (
            "मौसम", "बारिश", "वर्षा", "तापमान", "पूर्वानुमान",
            "weather", "rain", "rainfall", "temperature", "forecast",
        ))

    @staticmethod
    def _parse_classification(value: str) -> str:
        text = str(value).strip().lower()
        for domain in (
            "crop_planning",
            "crop_health",
            "market_intelligence",
            "weather_water",
            "sustainable_farming",
        ):
            if domain in text:
                return domain
        return ""
