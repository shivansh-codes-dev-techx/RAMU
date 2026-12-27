from typing import Any, Dict

from app.data_sources.ps14_demo_data import PS14_LISTINGS


AREA_TO_HECTARE = {"acre": 0.40468564224, "hectare": 1.0}


def analyze_residue(crop: str, district: str, area: float, area_unit: str, residue_type: str, quantity: float | None, machinery: str, intended_use: str) -> Dict[str, Any]:
    area_ha = round(area * AREA_TO_HECTARE[area_unit], 4)
    desired_categories = {
        "बेचना": {"biomass_buyer"},
        "मशीनरी/सेवा ढूँढना": {"machinery_provider", "custom_hiring_centre"},
        "कम्पोस्ट/प्रसंस्करण देखना": {"processing_unit"},
        "खेत में प्रबंधन": {"machinery_provider", "processing_unit"},
    }.get(intended_use, set())
    matches = []
    for listing in PS14_LISTINGS:
        if residue_type not in listing["supported_residue_types"]:
            continue
        score = 35
        reasons = [f"{residue_type} के लिए सेवा/अवसर उपलब्ध"]
        if listing["district"] == district:
            score += 40
            reasons.append("बरेली जिले में")
        if listing["category"] in desired_categories:
            score += 20
            reasons.append("आपके चुने हुए उपयोग से मेल")
        if machinery and machinery in listing["requirements"]:
            score += 5
        matches.append({**listing, "match_score": score, "match_reason": "; ".join(reasons), "data_type": "DEMO DATA", "is_demo": True, "verification_status": "demo"})
    matches.sort(key=lambda item: item["match_score"], reverse=True)
    soil_impact = {
        "खेत में प्रबंधन": "अवशेष को सतह पर रखने/मिलाने से नमी संरक्षण और जैविक पदार्थ प्रबंधन में मदद हो सकती है; वास्तविक लाभ मिट्टी और प्रबंधन पर निर्भर है।",
        "कम्पोस्ट/प्रसंस्करण देखना": "कम्पोस्टिंग से जैविक पदार्थ वापस खेत में लाने का विकल्प मिलता है; तैयार खाद की गुणवत्ता जाँचें।",
        "बेचना": "अवशेष खेत से बाहर जाएगा; खेत में जैविक पदार्थ लौटाने के लिए अलग प्रबंधन योजना रखें।",
        "मशीनरी/सेवा ढूँढना": "सही मशीन से अवशेष को जलाने के बजाय काटना, मिलाना या बेल करना संभव हो सकता है।",
    }.get(intended_use, "अवशेष न जलाएँ; खेत की मिट्टी और अगले फसल चक्र को ध्यान में रखकर विकल्प चुनें।")
    return {"data_type": "DEMO DATA", "is_demo": True, "verification_status": "demo", "inputs": {"crop": crop, "district": district, "area": area, "area_unit": area_unit, "area_hectares": area_ha, "residue_type": residue_type, "quantity": quantity, "machinery": machinery, "intended_use": intended_use}, "soil_impact": soil_impact, "options": ["खेत में अवशेष मिलाना/मल्चिंग", "बेल बनाकर संभावित खरीदार से संपर्क", "कस्टम हायरिंग सेंटर से मशीन लेना", "कम्पोस्ट/प्रसंस्करण इकाई से शर्तें पूछना"], "matches": matches, "message": "किसी भी खरीदार या सेवा की उपलब्धता/खरीद सहमति पहले फोन पर स्वयं पुष्टि करें।"}
