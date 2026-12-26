import logging
import re
from collections import Counter
from typing import Any, Dict, List, Optional
from app.agents.base import Agent

logger = logging.getLogger(__name__)

_WHEAT_TERMS = ("गेहूँ", "गेहूं", "गेहू", "wheat")
_RICE_TERMS = ("धान", "चावल", "rice", "paddy")
_OTHER_CROPS = (
    "चना", "चने", "चनों", "chickpea", "gram", "सरसों", "mustard", "मक्का", "maize",
    "अरहर", "मटर", "सोयाबीन", "soybean", "आलू", "potato", "गन्ना", "sugarcane",
)

_GENERIC_YELLOW_TERMS = ("पीला", "पीले", "पीली", "पीलापन", "yellow", "yellowing")
_STRIPE_TERMS = ("धारी", "धारियाँ", "धारिया", "stripe", "stripes")
_PUSTULE_POWDER_TERMS = (
    "पाउडर", "चूर्ण", "धूल", "फफोले", "फफोला", "पस्ट्यूल", "उभार", "नारंगी", "हल्दी",
    "powder", "powdery", "pustule", "pustules", "orange",
)
_INCORRECT_YELLOW_RUST_TERMS = ("पॉड रस्ट", "पोड रस्ट", "pod rust")
_SPECIFIC_SYMPTOM_TERMS = (
    "धब्ब", "धारी", "धारियाँ", "रतुआ", "झुलसा", "कीट", "इल्ली", "छेद", "सड़न", "मुरझ",
    "फफूंद", "माहू", "तना छेदक", "भूरा", "काला", "सफेद", "पाउडर", "जड़", "कंडुआ",
    "pustule", "spot", "stripe", "rust", "blight", "wilt", "hole", "borer", "hopper", "rot",
)
_HEALTH_EVIDENCE_TERMS = (
    "रोग", "बीमारी", "कीट", "इल्ली", "रतुआ", "झुलसा", "धब्ब", "धारी", "मुरझ", "फफूंद",
    "लक्षण", "पोषक", "कमी", "नाइट्रोजन", "जिंक", "disease", "pest", "rust", "blight",
    "spot", "stripe", "pustule", "wilt", "symptom", "deficiency", "fungus", "insect",
    "borer", "hopper", "chlorosis", "yellowing",
)
_CHEMICAL_RECOMMENDATION_TERMS = (
    "यूरिया", "डी.ए.पी", "डीएपी", "एनपीके", "कीटनाशक", "कवकनाशी", "फफूंदनाशी",
    "स्प्रे", "छिड़काव", "urea", "dap", "npk", "fungicide", "pesticide", "insecticide",
    "carbendazim", "mancozeb", "propiconazole", "chlorpyrifos", "imidacloprid",
)

_SAFE_CLARIFICATION_FALLBACK = (
    "उपलब्ध प्रमाणों से अभी पक्का और सुरक्षित हिंदी निदान तैयार नहीं हो सका। "
    "सही सलाह के लिए कृपया प्रभावित पत्ती की साफ़ फोटो भेजें या बताएं कि पीले धब्बे/धारियाँ कितनी पुरानी हैं और क्या पत्ती पर पाउडर दिख रहा है? "
    "किसी भी दवा के छिड़काव से पहले अपने नजदीकी कृषि विज्ञान केंद्र (KVK) से सलाह लें।"
)


_OTHER_CROP_WORDS = "आलू|टमाटर|प्याज|सरसों|मक्का|गन्ना|चना|चने|अरहर|मटर|मसूर|बैंगन|गोभी|मिर्च|केला|आम|अमरूद"
# whole-word match (Devanagari-aware) so e.g. "सूचना" is not read as "चना"
_OTHER_CROP_PATTERN = (
    rf"(?<![\u0900-\u097F])(?:{_OTHER_CROP_WORDS})(?![\u0900-\u097F])|"
    r"\b(?:potato|tomato|onion|mustard|maize|sugarcane|chickpea|pea|brinjal|cauliflower|chilli|banana|mango)\b"
)


class CropHealthAgent(Agent):
    async def get_response(self, message: str, context: str = "") -> Dict[str, Any]:
        crop = self._extract_crop(message)
        if not crop:
            crop = self._extract_crop(context)
        symptoms = self._extract_symptoms(message)

        if not self._extract_crop(message) and re.search(_OTHER_CROP_PATTERN, message, flags=re.IGNORECASE):
            return self.structured_response(
                "crop_health",
                "अभी RAMU की रोग-कीट जाँच केवल गेहूँ और धान के लिए भरोसेमंद स्रोतों पर तैयार है। "
                "इस फसल के लिए मैं अंदाज़े से दवा या मात्रा नहीं बताऊँगा। कृपया अपने नज़दीकी कृषि विज्ञान केंद्र (KVK) "
                "या कृषि विभाग से संपर्क करें, और संभव हो तो पत्ती/पौधे की साफ़ फोटो साथ ले जाएँ।",
                status="unsupported_crop",
            )

        if not crop:
            return self.structured_response(
                "crop_health",
                "क्या आप बता सकते हैं कि यह समस्या किस फसल (जैसे गेहूँ या धान) में है?",
                status="clarification",
            )

        if not symptoms:
            crop_hi = "गेहूँ" if crop == "wheat" else "धान"
            return self.structured_response(
                "crop_health",
                f"{crop_hi} में कौन-कौन से लक्षण दिख रहे हैं? कृपया पत्ती का रंग, धब्बे, कीट या पौधे के प्रभावित हिस्से की जानकारी दें।",
                status="clarification",
            )

        if self._is_only_generic_yellowing(message):
            crop_hi = "गेहूँ" if crop == "wheat" else "धान"
            return self.structured_response(
                "crop_health",
                (
                    f"{crop_hi} में केवल पत्ती पीली पड़ना कई कारणों (जैसे पानी की कमी/अधिकता, पोषक तत्व की कमी, या रोग/कीट) से हो सकता है। "
                    "सही सलाह के लिए कृपया बताएं: 1) क्या पत्तियों पर धब्बे, पाउडर या कीट दिख रहे हैं? "
                    "2) क्या निचली पत्तियाँ पीली हैं या ऊपरी नई पत्तियाँ? 3) फसल की उम्र कितने दिन की है?"
                ),
                status="clarification",
            )

        if self._is_unconfirmed_yellow_stripe_query(crop, message):
            return self.structured_response(
                "crop_health",
                (
                    "गेहूँ की पत्तियों पर केवल पीले धब्बे और धारियाँ देखकर किसी रोग की पुष्टि नहीं की जा सकती। "
                    "कृपया जाँचकर बताएं: 1) क्या पत्तियों पर धारियों में सजे हुए पीले-नारंगी पाउडर जैसे फफोले/उभार दिख रहे हैं जो उँगली से छूने पर लगते हैं? "
                    "2) क्या ये लक्षण निचली पत्तियों पर हैं या ऊपरी नई पत्तियों पर? "
                    "सही पहचान के लिए प्रभावित पत्ती की साफ़ नज़दीकी फोटो भेजें और किसी भी दवा के उपयोग से पहले अपने नजदीकी कृषि विज्ञान केंद्र (KVK) से पुष्टि अवश्य कराएँ।"
                ),
                status="clarification",
            )

        evidence = self.retriever.search(message, filter_crop=crop)
        evidence = self._validate_evidence(evidence, crop)

        if not evidence:
            return self.structured_response(
                "crop_health",
                (
                    "क्षमा करें, मुझे इस फसल और लक्षण के लिए पर्याप्त विश्वसनीय जानकारी नहीं मिली। "
                    "सही जाँच के लिए प्रभावित हिस्से की साफ़ फोटो भेजें या अपने नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।"
                ),
                status="insufficient_evidence",
            )

        context_str = "\n".join(
            f"Source: {e['metadata'].get('title') or e['metadata'].get('filename') or 'उपलब्ध स्रोत'}\n"
            f"Page: {e['metadata'].get('page', 'अज्ञात')}\n"
            f"Content: {e['metadata']['text']}"
            for e in evidence
        )

        system_prompt = f"""
आप RAMU के फसल स्वास्थ्य विशेषज्ञ (Crop Health Agent) हैं।
किसान के लक्षणों के आधार पर केवल नीचे दिए गए प्रमाणों का उपयोग करके संभावित कारण बताएं।
नियम:
- उत्तर केवल सरल, शुद्ध देवनागरी हिंदी में दें। कोई अंग्रेज़ी वाक्य या परिचय न लिखें।
- केवल {crop} फसल पर ही बात करें; किसी अन्य फसल (जैसे चना, सरसों, धान/गेहूँ) का जिक्र न करें।
- निदान अनिश्चित होने पर स्पष्ट कहें कि "संभावित कारण यह हो सकते हैं" और पक्की जाँच के लिए KVK से संपर्क करें।
- गेहूँ के पीले रतुआ के लिए सही नाम केवल "पीला रतुआ (Yellow Rust / Stripe Rust)" लिखें। कभी भी "पॉड रस्ट" या "पोड रस्ट" शब्द का प्रयोग न करें।
- जब तक पीले-नारंगी पाउडर जैसे फफोलों की पुष्टि न हो, केवल पीले धब्बे या धारियों के आधार पर पीला रतुआ का निदान न करें।
- किसी भी खाद, यूरिया, कीटनाशक या कवकनाशी की सलाह या खुराक तब तक न दें जब तक वह सीधे नीचे दिए गए प्रमाण में न हो।
- एक ही बात या वाक्य को बार-बार न दोहराएँ।

प्रमाण:
{context_str}
"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"फसल: {crop}\nलक्षण: {symptoms}\nकिसान का सवाल: {message}"},
        ]

        response = await self.generate_safely(messages)
        if not response:
            return self.structured_response(
                "crop_health",
                "AI सेवा उपलब्ध नहीं है। अभी निदान न मानें और KVK/कृषि अधिकारी से जाँच करवाएँ।",
                sources=[e["metadata"] for e in evidence],
                status="provider_unavailable",
            )

        if not self._is_valid_response(response, crop, message, evidence):
            retry_messages = [
                {
                    "role": "system",
                    "content": system_prompt + "\nचेतावनी: पिछला उत्तर अमान्य था। केवल संक्षिप्त शुद्ध देवनागरी हिंदी में उत्तर दें और कोई बाहरी फसल या दोहराव न लिखें।",
                },
                {"role": "user", "content": f"फसल: {crop}\nलक्षण: {symptoms}\nकिसान का सवाल: {message}"},
            ]
            retry_response = await self.generate_safely(retry_messages)
            if retry_response and self._is_valid_response(retry_response, crop, message, evidence):
                response = retry_response
            else:
                logger.warning("crop_health_response_rejected", extra={"crop": crop})
                return self.structured_response(
                    "crop_health",
                    _SAFE_CLARIFICATION_FALLBACK,
                    sources=[e["metadata"] for e in evidence],
                    status="insufficient_evidence",
                )

        return self.structured_response("crop_health", response, sources=[e["metadata"] for e in evidence])

    def _extract_crop(self, text: str) -> Optional[str]:
        if not text:
            return None
        lower = text.lower()

        def _matches(term: str) -> bool:
            if term.isascii():
                return re.search(rf"\b{re.escape(term)}\b", lower, flags=re.IGNORECASE) is not None
            return term in lower

        has_wheat = any(_matches(term) for term in _WHEAT_TERMS)
        has_rice = any(_matches(term) for term in _RICE_TERMS)
        if has_wheat and not has_rice:
            return "wheat"
        if has_rice and not has_wheat:
            return "rice"
        return None

    def _extract_symptoms(self, message: str) -> str:
        lower = message.lower()
        if any(term in lower for term in _GENERIC_YELLOW_TERMS + _SPECIFIC_SYMPTOM_TERMS):
            return message
        return ""

    @staticmethod
    def _is_only_generic_yellowing(message: str) -> bool:
        lower = message.lower()
        has_yellow = any(term in lower for term in _GENERIC_YELLOW_TERMS)
        has_specific = any(term in lower for term in _SPECIFIC_SYMPTOM_TERMS)
        return has_yellow and not has_specific

    @staticmethod
    def _is_unconfirmed_yellow_stripe_query(crop: str, message: str) -> bool:
        if crop != "wheat":
            return False
        lower = (message or "").lower()
        has_yellow = any(term in lower for term in _GENERIC_YELLOW_TERMS)
        has_stripe = any(term in lower for term in _STRIPE_TERMS)
        has_pustule_or_powder = any(term in lower for term in _PUSTULE_POWDER_TERMS)
        return has_yellow and has_stripe and not has_pustule_or_powder

    def _validate_evidence(self, evidence: List[Dict[str, Any]], crop: str) -> List[Dict[str, Any]]:
        valid = []
        for item in evidence or []:
            if not isinstance(item, dict):
                continue
            meta = item.get("metadata")
            if not isinstance(meta, dict):
                continue
            text = str(meta.get("text") or "").strip()
            if not text:
                continue

            doc_crop = str(meta.get("crop") or "").strip().lower()
            if doc_crop and doc_crop != crop:
                continue

            title = str(meta.get("title") or meta.get("filename") or meta.get("source") or "").lower()
            combined = f"{title} {text}".lower()
            if crop == "rice":
                if "iiwbr" in title:
                    continue
                if any(t in combined for t in _WHEAT_TERMS) and not any(t in combined for t in _RICE_TERMS):
                    continue
            elif crop == "wheat":
                if "crri" in title:
                    continue
                if any(t in combined for t in _RICE_TERMS) and not any(t in combined for t in _WHEAT_TERMS):
                    continue

            if not any(term in combined for term in _HEALTH_EVIDENCE_TERMS):
                continue
            valid.append(item)
        return valid

    def _is_valid_response(
        self,
        response: str,
        crop: str,
        message: str,
        evidence: List[Dict[str, Any]],
    ) -> bool:
        return (
            self._is_valid_hindi_response(response)
            and not self._has_repetitive_text(response)
            and not self._violates_evidence_or_crop(response, crop, message, evidence)
        )

    @staticmethod
    def _is_valid_hindi_response(text: str) -> bool:
        cleaned = (text or "").strip()
        if len(cleaned) < 12:
            return False
        if re.search(r"(.)\1{6,}", cleaned):
            return False
        # Reject English introductions/sentences at the start of the response
        if re.match(r"^[A-Za-z][A-Za-z0-9\s,.:;'-]{10,}", cleaned):
            return False
        devanagari_chars = len(re.findall(r"[\u0900-\u097F]", cleaned))
        latin_chars = len(re.findall(r"[A-Za-z]", cleaned))
        total_alpha = devanagari_chars + latin_chars
        if devanagari_chars < 12 or total_alpha == 0:
            return False
        if (devanagari_chars / total_alpha) < 0.65:
            return False
        return True

    @staticmethod
    def _has_repetitive_text(text: str) -> bool:
        cleaned = " ".join((text or "").split())
        raw_words = [w.strip("।,.!?:;\"'()") for w in cleaned.split()]
        words = [w for w in raw_words if len(w) >= 2]
        # Accurate consecutive-word check for both Devanagari and ASCII
        for prev, curr in zip(words, words[1:]):
            if len(curr) >= 3 and prev == curr:
                return True
        if len(words) >= 10:
            counts = Counter(words)
            if counts.most_common(1)[0][1] / len(words) > 0.35:
                return True
            bigrams = Counter(zip(words, words[1:]))
            if bigrams and bigrams.most_common(1)[0][1] >= 3:
                return True
        sentences = [s.strip() for s in re.split(r"[।\n.!?]+", text or "") if len(s.strip()) >= 15]
        if len(sentences) >= 2:
            sent_counts = Counter(sentences)
            if sent_counts.most_common(1)[0][1] >= 2:
                return True
        return False

    @staticmethod
    def _contains_term(text: str, term: str) -> bool:
        if term.isascii():
            return re.search(rf"\b{re.escape(term)}\b", text, flags=re.IGNORECASE) is not None
        # For Hindi standalone words (e.g. चना/चने), avoid matching inside सूचना/बचना/रचना
        tokens = {tok.strip("।,.!?:;\"'()-") for tok in text.split()}
        return term in tokens

    @classmethod
    def _violates_evidence_or_crop(
        cls,
        response: str,
        crop: str,
        message: str,
        evidence: List[Dict[str, Any]],
    ) -> bool:
        resp_lower = response.lower()
        msg_lower = (message or "").lower()
        evidence_text = " ".join(
            f"{e.get('metadata', {}).get('title', '')} {e.get('metadata', {}).get('text', '')}"
            for e in evidence
        ).lower()
        allowed_context = f"{msg_lower} {evidence_text}"

        if crop == "rice":
            if "iiwbr" in resp_lower and "iiwbr" not in evidence_text:
                return True
            if any(cls._contains_term(resp_lower, t) for t in _WHEAT_TERMS) and not any(
                cls._contains_term(allowed_context, t) for t in _WHEAT_TERMS
            ):
                return True
        elif crop == "wheat":
            if any(cls._contains_term(resp_lower, t) for t in _RICE_TERMS) and not any(
                cls._contains_term(allowed_context, t) for t in _RICE_TERMS
            ):
                return True

        if any(bad in resp_lower for bad in _INCORRECT_YELLOW_RUST_TERMS):
            return True

        if crop == "wheat" and "पीला रस्ट" in resp_lower and "पीला रतुआ" not in resp_lower:
            return True

        for other in _OTHER_CROPS:
            if cls._contains_term(resp_lower, other) and not cls._contains_term(allowed_context, other):
                return True

        for term in _CHEMICAL_RECOMMENDATION_TERMS:
            if (term.isascii() and cls._contains_term(resp_lower, term) and not cls._contains_term(evidence_text, term)) or (
                not term.isascii() and term in resp_lower and term not in evidence_text
            ):
                return True
        return False
