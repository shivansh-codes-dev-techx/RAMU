from datetime import date
import re
from typing import Dict, Any
from app.agents.base import Agent
from app.core.config import get_settings
from app.services.district_names import find_district_in_text, key_from_text

class CropPlanningAgent(Agent):
    _RAG_TERMS = (
        "बुवाई", "बोआई", "बोना", "किस्म", "बीज", "नर्सरी", "रोपाई", "सिंचाई",
        "खाद", "उर्वरक", "फसल योजना", "उपज", "sowing", "variety", "seed",
        "nursery", "transplant", "irrigation", "fertilizer", "yield",
    )

    @staticmethod
    def _focused_evidence(evidence, max_items=3, max_chars=650):
        selected = []
        for item in sorted(evidence, key=lambda value: value.get("score", 0), reverse=True):
            metadata = item.get("metadata", {})
            text = " ".join(str(metadata.get("text", "")).split())
            if not text:
                continue
            if len(text) > max_chars:
                sentences = [part.strip() for part in re.split(r"(?<=[.!?।])\s+", text) if part.strip()]
                relevant = [
                    part for part in sentences
                    if any(term in part.lower() for term in ("गेहूँ", "गेहूं", "wheat", "धान", "rice", "बुवाई", "सिंचाई", "soil", "मिट्टी"))
                ]
                text = " ".join(relevant) or text
                text = text[:max_chars].rstrip() + ("…" if len(text) > max_chars else "")
            selected.append((item, text))
            if len(selected) >= max_items:
                break
        return selected

    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        combined = f"{message}\n{context}".lower()
        # Simple query analysis for filtering (copied from RAGService)
        filter_crop = None
        if "गेहूँ" in combined or "wheat" in combined:
            filter_crop = "wheat"
        elif "धान" in combined or "rice" in combined or "paddy" in combined:
            filter_crop = "rice"

        filter_region = None
        if "पश्चिमी" in message or "western" in message.lower():
            filter_region = "WesternUP"
        elif "पूर्वी" in message or "eastern" in message.lower():
            filter_region = "EasternUP"

        rag_requested = any(term in message.lower() for term in self._RAG_TERMS)
        evidence = []
        if rag_requested:
            evidence = self.retriever.search(message, filter_crop=filter_crop, filter_region=filter_region)
            evidence = [
                item for item in evidence
                if isinstance(item.get("metadata"), dict)
                and str(item["metadata"].get("text", "")).strip()
            ]
            requested_district = find_district_in_text(message)
            if requested_district:
                evidence = [
                    item for item in evidence
                    if not item["metadata"].get("district")
                    or key_from_text(item["metadata"].get("district")) in (None, requested_district)
                ]
            assessor = getattr(self.retriever, "assess_evidence", None)
            if callable(assessor) and assessor(message, evidence) != "sufficient":
                evidence = []

        if not evidence:
            direct_prompt = (
                "आप RAMU के कृषि सहायक हैं। किसान के सवाल का सीधा, उपयोगी उत्तर दें। "
                "नीचे कोई सत्यापित RAG प्रमाण नहीं दिया गया है, इसलिए स्रोत, पृष्ठ या स्थानीय सत्यापन का दावा न करें। "
                "जहाँ जानकारी क्षेत्र, मिट्टी या फसल अवस्था पर निर्भर हो वहाँ यह सीमा साफ़ बताएं। "
                "उत्तर किसान की भाषा में दें और अनावश्यक भूमिका न लिखें।"
            )
            response = await self.generate_direct([
                {"role": "system", "content": direct_prompt},
                {"role": "user", "content": f"पिछली बातचीत:\n{context}\n\nकिसान का सवाल:\n{message}"},
            ], max_tokens=min(get_settings().AI_RESPONSE_MAX_TOKENS, 500))
            if not response:
                return self.structured_response(
                    "crop_planning",
                    "AI सेवा अभी उपलब्ध नहीं है। कृपया थोड़ी देर बाद फिर प्रयास करें।",
                    status="provider_unavailable",
                )
            return self.structured_response("crop_planning", response, sources=[])

        focused = self._focused_evidence(evidence)
        context_str = "\n".join([
            f"Source: {e['metadata'].get('title', e['metadata'].get('source', 'उपलब्ध स्रोत'))}\n"
            f"Page: {e['metadata'].get('page', 'अज्ञात')}\n"
            f"Content: {text}"
            for e, text in focused
        ])
        focused_sources = [e["metadata"] for e, _ in focused]

        requested_district = find_district_in_text(message)
        regional_provenance_missing = bool(
            (filter_region and any(item.get("region_filter_applied") is False for item in evidence))
            or (requested_district and not any(item["metadata"].get("district") for item in evidence))
        )
        regional_note = (
            "\nनोट: उपलब्ध प्रमाण सामान्य स्रोतों से हैं; क्षेत्रीय उप-वर्गीकरण उपलब्ध नहीं है, इसलिए इन्हें क्षेत्र-विशेष (जैसे पश्चिमी/पूर्वी यूपी) प्रमाण न बताएं।"
            if regional_provenance_missing
            else ""
        )

        system_prompt = f"""
        आप RAMU के फसल योजना विशेषज्ञ (Crop Planning Agent) हैं।
        किसान का सवाल हिंदी में हो तो उसका उत्तर हमेशा सरल, प्राकृतिक देवनागरी हिंदी में दें।
        केवल नीचे दिए गए प्रमाणों के आधार पर उत्तर दें।{regional_note}
        आज की तारीख {date.today().isoformat()} है। प्रमाण में दी गई सलाह की तारीख/वर्ष आज से पुराना हो तो उसे साफ़ "पिछली (पुरानी) सलाह" कहें,
        उसे आज की या चालू स्थिति की तरह न बताएं।

        प्रमाण:
        {context_str}
        """

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"पिछली बातचीत:\n{context}\n\nकिसान का सवाल:\n{message}"}
        ]
        response = await self.generate_direct(
            messages,
            max_tokens=min(get_settings().AI_RESPONSE_MAX_TOKENS, 500),
        )
        if not response:
            return self.structured_response(
                "crop_planning",
                "विश्वसनीय हिंदी उत्तर अभी तैयार नहीं हो सका। उपलब्ध स्रोतों को स्थानीय कृषि अधिकारी या KVK की सलाह के साथ देखें।",
                sources=focused_sources,
                status="insufficient_evidence",
            )
        sources = focused_sources
        return self.structured_response(
            "crop_planning",
            response,
            sources=sources,
        )
