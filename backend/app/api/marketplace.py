"""Read-only directory of public agricultural resources and services.

No ordering, payment or transactions: entries only point farmers to official
sources. Each entry carries url_verified / contact_verified flags. url_verified=True means the
site was opened and checked on 2026-12-25; contact numbers have NOT been verified.
"""
from typing import Optional

from fastapi import APIRouter

router = APIRouter()

CATEGORIES = {
    "advisory": "सलाह और प्रशिक्षण",
    "market": "मंडी और बिक्री",
    "soil": "मिट्टी जाँच",
    "schemes": "सरकारी योजनाएँ",
    "research": "शोध संस्थान",
}

_DIRECTORY = [
    {
        "id": "kcc",
        "category": "advisory",
        "name": "किसान कॉल सेंटर",
        "description": "खेती से जुड़े सवालों पर विशेषज्ञ से फोन पर सलाह (टोल-फ्री)।",
        "contact": "1800-180-1551",
        "url": "https://mkisan.gov.in",
        "url_verified": False,
        "contact_verified": False,
    },
    {
        "id": "kvk",
        "category": "advisory",
        "name": "कृषि विज्ञान केंद्र (KVK)",
        "description": "जिले के नज़दीकी KVK से प्रशिक्षण, बीज और स्थानीय सलाह लें।",
        "contact": "",
        "url": "https://kvk.icar.gov.in",
        "url_verified": False,
        "contact_verified": False,
    },
    {
        "id": "agmarknet",
        "category": "market",
        "name": "Agmarknet (मंडी भाव)",
        "description": "सरकारी पोर्टल पर देश भर की मंडियों के भाव देखें।",
        "contact": "",
        "url": "https://agmarknet.gov.in",
        "url_verified": True,
        "contact_verified": False,
    },
    {
        "id": "enam",
        "category": "market",
        "name": "e-NAM (राष्ट्रीय कृषि बाज़ार)",
        "description": "ऑनलाइन मंडी मंच; पंजीकृत मंडियों में फसल बेचने की जानकारी।",
        "contact": "",
        "url": "https://enam.gov.in",
        "url_verified": True,
        "contact_verified": False,
    },
    {
        "id": "soil_health_card",
        "category": "soil",
        "name": "मृदा स्वास्थ्य कार्ड",
        "description": "मिट्टी की जाँच रिपोर्ट और खाद की संतुलित सलाह के लिए सरकारी पोर्टल।",
        "contact": "",
        "url": "https://soilhealth.dac.gov.in",
        "url_verified": True,
        "contact_verified": False,
    },
    {
        "id": "pmkisan",
        "category": "schemes",
        "name": "पीएम-किसान सम्मान निधि",
        "description": "पात्र किसानों के लिए आय सहायता योजना; पंजीकरण व स्थिति देखें।",
        "contact": "155261 / 011-24300606",
        "url": "https://pmkisan.gov.in",
        "url_verified": True,
        "contact_verified": False,
    },
    {
        "id": "farmer_portal",
        "category": "schemes",
        "name": "किसान पोर्टल (कृषि मंत्रालय)",
        "description": "कृषि मंत्रालय की योजनाओं और सेवाओं की जानकारी एक जगह।",
        "contact": "",
        "url": "https://farmer.gov.in",
        "url_verified": False,
        "contact_verified": False,
    },
    {
        "id": "icar",
        "category": "research",
        "name": "ICAR (भारतीय कृषि अनुसंधान परिषद)",
        "description": "फसल किस्मों, तकनीकों और सलाह के लिए प्रमुख सरकारी शोध संस्था।",
        "contact": "",
        "url": "https://icar.org.in",
        "url_verified": True,
        "contact_verified": False,
    },
    {
        "id": "iiwbr",
        "category": "research",
        "name": "ICAR-भारतीय गेहूँ एवं जौ अनुसंधान संस्थान, करनाल",
        "description": "गेहूँ की किस्मों और पाक्षिक कृषि सलाह की जानकारी।",
        "contact": "",
        "url": "https://iiwbr.icar.gov.in",
        "url_verified": False,
        "contact_verified": False,
    },
]


@router.get("/marketplace")
def list_marketplace(category: Optional[str] = None):
    items = [i for i in _DIRECTORY if not category or i["category"] == category]
    return {
        "categories": CATEGORIES,
        "items": items,
        "disclaimer": "यह केवल सरकारी/शोध संसाधनों की सूची है। फ़ोन नंबर अभी आधिकारिक रूप से जाँचे नहीं गए हैं, और जिन वेबसाइटों पर 'अपुष्ट' लिखा है वे जाँच के समय खुल नहीं सकीं। उपयोग से पहले आधिकारिक स्रोत से पुष्टि करें।",
    }
