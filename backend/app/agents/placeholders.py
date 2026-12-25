from typing import Dict, Any
from app.agents.base import Agent

class CropHealthAgent(Agent):
    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        return {"response": "यह सुविधा अभी विकसित की जा रही है।", "sources": []}

class MarketIntelligenceAgent(Agent):
    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        return {"response": "यह सुविधा अभी विकसित की जा रही है।", "sources": []}

class WeatherWaterAgent(Agent):
    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        return {"response": "यह सुविधा अभी विकसित की जा रही है।", "sources": []}

class SustainableFarmingAgent(Agent):
    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        return {"response": "यह सुविधा अभी विकसित की जा रही है।", "sources": []}
