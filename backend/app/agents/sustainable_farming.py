import re
from typing import Dict, Any, List, Optional
from app.agents.base import Agent
from app.core.config import get_settings
from app.services.district_names import find_district_in_text, key_from_text

class SustainableFarmingAgent(Agent):
    _RAG_TERMS = (
        "पराली", "अवशेष", "stubble", "residue", "कम्पोस्ट", "compost", "मल्च", "mulch",
        "फसल चक्र", "जैविक", "मृदा स्वास्थ्य", "soil health", "organic matter", "crop rotation",
        "हैप्पी सीडर", "happy seeder", "स्मार्ट सीडर", "smart seeder", "अवशेष मिलाना",
        "जल संरक्षण", "water conservation",
    )

    @staticmethod
    def _focused_evidence(evidence, max_items=3, max_chars=650):
        selected = []
        terms = ("अवशेष", "पराली", "residue", "stubble", "मल्च", "mulch", "कम्पोस्ट", "compost", "सीडर", "seeder", "जलाना", "burn")
        for item in sorted(evidence, key=lambda value: value.get("score", 0), reverse=True):
            metadata = item.get("metadata", {})
            text = " ".join(str(metadata.get("text", "")).split())
            if not text:
                continue
            if len(text) > max_chars:
                sentences = [part.strip() for part in re.split(r"(?<=[.!?।])\s+", text) if part.strip()]
                relevant = [part for part in sentences if any(term in part.lower() for term in terms)]
                text = " ".join(relevant) or text
                text = text[:max_chars].rstrip() + ("…" if len(text) > max_chars else "")
            selected.append((item, text))
            if len(selected) >= max_items:
                break
        return selected

    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        # Identify crop/region if possible
        crop = self._extract_crop(message)
        if not crop and ("गेहूँ" in context or "wheat" in context.lower()):
            crop = "wheat"
        elif not crop and ("धान" in context or "rice" in context.lower() or "paddy" in context.lower()):
            crop = "rice"
        region = self._extract_region(message)

        rag_requested = any(term in message.lower() for term in self._RAG_TERMS)
        evidence = []
        if rag_requested:
            evidence = self.retriever.search(message, filter_crop=crop, filter_region=region)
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
                "आप RAMU के टिकाऊ खेती सहायक हैं। किसान के सवाल का सीधा और व्यावहारिक उत्तर दें। "
                "नीचे कोई सत्यापित RAG प्रमाण नहीं दिया गया है, इसलिए स्रोत, पृष्ठ, स्थानीय खरीदार, मशीन, कीमत या योजना का दावा न करें। "
                "अवशेष न जलाने और सुरक्षित विकल्पों पर जोर दें; जहाँ स्थानीय पुष्टि जरूरी हो वहाँ साफ़ बताएं। "
                "अनावश्यक भूमिका के बिना किसान की भाषा में उत्तर दें।"
            )
            response = await self.generate_direct([
                {"role": "system", "content": direct_prompt},
                {"role": "user", "content": f"पिछली बातचीत:\n{context}\n\nकिसान का सवाल:\n{message}"},
            ], max_tokens=min(get_settings().AI_RESPONSE_MAX_TOKENS, 500))
            if not response:
                return self.structured_response(
                    "sustainable_farming",
                    "AI सेवा अभी उपलब्ध नहीं है। कृपया थोड़ी देर बाद फिर प्रयास करें।",
                    status="provider_unavailable",
                )
            return self.structured_response("sustainable_farming", response, sources=[])

        # Keep provider context short and focused; never expose raw chunks as a fallback.
        focused = self._focused_evidence(evidence)
        context_str = "\n".join([
            f"Source: {item['metadata'].get('title') or item['metadata'].get('filename') or 'उपलब्ध स्रोत'}, "
            f"Page: {item['metadata'].get('page', 'अज्ञात')}\nContent: {text}"
            for item, text in focused
        ])
        focused_sources = [item["metadata"] for item, _ in focused]
        residue_query = bool(re.search(r"पराली|अवशेष|stubble|residue|मल्च|कम्पोस्ट|जलाने", message, re.I))

        requested_district = find_district_in_text(message)
        regional_provenance_missing = bool(
            (region and any(item.get("region_filter_applied") is False for item in evidence))
            or (requested_district and not any(item["metadata"].get("district") for item in evidence))
        )
        regional_note = (
            "\n- उपलब्ध प्रमाण सामान्य स्रोतों से हैं; क्षेत्रीय उप-वर्गीकरण उपलब्ध नहीं है, इसलिए इन्हें क्षेत्र-विशेष प्रमाण न बताएं।"
            if regional_provenance_missing
            else ""
        )

        task_instructions = (
            "किसान के प्रश्न का सीधा उत्तर दें; किसी सामान्य अंग्रेज़ी भूमिका से शुरू न करें। "
            "उत्तर में खेत में मिलाने/मल्चिंग, मशीन की उपयुक्तता, समय की सावधानी और सुरक्षित विकल्प बताएं। "
            "स्थानीय खरीदार, मशीन उपलब्धता, कीमत, संपर्क या सरकारी योजना तभी बताएं जब प्रमाण में साफ़ दी गई हो; "
            "अन्यथा स्थानीय पुष्टि आवश्यक होने की बात कहें।"
            if residue_query
            else "किसान के प्रश्न का सीधा उत्तर दें और अनिश्चितता स्पष्ट करें; किसी सामान्य अंग्रेज़ी भूमिका से शुरू न करें।"
        )

        system_prompt = f"""
        आप RAMU के टिकाऊ खेती विशेषज्ञ (Sustainable Farming Agent) हैं।
        किसान को फसल अवशेष प्रबंधन, मृदा स्वास्थ्य, और टिकाऊ कृषि पद्धतियों के बारे में जानकारी दें।
        - अवशेष जलाने (stubble burning) की सलाह कभी न दें।
        - केवल प्रमाणित अवशेष प्रबंधन और टिकाऊ विकल्पों का सुझाव दें।
        - उर्वरक या रसायनों की मात्रा का सुझाव न दें।
        - अनिश्चितता को स्पष्ट करें।
        - सरल, प्राकृतिक, व्याकरण-सम्मत देवनागरी हिंदी में उत्तर दें; अंग्रेज़ी वाक्य, गुजराती/अन्य लिपि, दोहराव या अर्थहीन शब्द न लिखें।
        - प्रमाण की हूबहू नकल न करें।{regional_note}
        {task_instructions}

        प्रमाण:
        {context_str}
        """

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"फसल/क्षेत्र: {crop}/{region}\nसवाल: {message}"}
        ]
        response = await self.generate_direct(
            messages,
            max_tokens=min(get_settings().AI_RESPONSE_MAX_TOKENS, 500),
        )
        if not response:
            return self.structured_response(
                "sustainable_farming",
                "विश्वसनीय हिंदी उत्तर अभी तैयार नहीं हो सका। कृपया स्थानीय कृषि अधिकारी या KVK से सुरक्षित सलाह लें।",
                sources=focused_sources,
                status="insufficient_evidence",
            )
        sources = focused_sources
        return self.structured_response("sustainable_farming", response, sources=sources)

    def _extract_crop(self, message: str) -> Optional[str]:
        if "गेहूँ" in message or "wheat" in message.lower(): return "wheat"
        if "धान" in message or "rice" in message.lower(): return "rice"
        return None

    def _extract_region(self, message: str) -> Optional[str]:
        if "पश्चिमी" in message or "western" in message.lower(): return "WesternUP"
        if "पूर्वी" in message or "eastern" in message.lower(): return "EasternUP"
        return None
