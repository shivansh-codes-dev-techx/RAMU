from typing import Any, Dict

from app.data_sources.demo_crop_plans import BAREILLY_WHEAT_DEMO


ACRE_TO_HECTARE = 0.40468564224


def _area_hectares(area: float, unit: str):
    if unit == "hectare":
        return area
    if unit == "acre":
        return area * ACRE_TO_HECTARE
    return None


def _demo_bareilly_wheat_plan(plan: Dict[str, Any], sowing_timing: str, area_ha: float, irrigation: str | None):
    record = BAREILLY_WHEAT_DEMO
    timing = record["sowing_conditions"][sowing_timing]
    scale = lambda value: round(value * area_ha, 2)
    seed_total = scale(timing["seed_rate_kg_ha"])
    fertilizer = {name: scale(value) for name, value in record["fertilizer_kg_ha"].items()}
    costs = {name: scale(value) for name, value in record["cost_inr_ha"].items()}
    total_cost = round(sum(costs.values()), 2)
    expected_yield = record["harvest"]["yield_q_ha"]
    plan["data_type"] = record["data_type"]
    plan["demo_scope"] = "Bareilly / Western UP wheat prototype dataset"
    plan["sections"]["seed_varieties"] = {"status": "demo", "data_type": "DEMO DATA", "message": "प्रोटोटाइप प्रदर्शन के लिए नमूना किस्में और बीज-दर।", "details": [{"label": "किस्में", "value": ", ".join(timing["varieties"])}, {"label": "बुवाई स्थिति", "value": timing["label"]}, {"label": "फसल अवधि", "value": f"{timing['duration_days']} दिन"}, {"label": "नमूना बीज दर", "value": f"{timing['seed_rate_kg_ha']} kg/ha"}, {"label": "इस क्षेत्र के लिए कुल बीज", "value": f"{seed_total} kg ({area_ha:.4f} ha × {timing['seed_rate_kg_ha']} kg/ha)"}]}
    plan["sections"]["land_preparation"] = {"status": "demo", "data_type": "DEMO DATA", "message": "नमूना भूमि तैयारी और बुवाई निर्देश।", "details": [{"label": "तैयारी", "value": "समतल, भुरभुरी और खरपतवार-मुक्त मिट्टी तैयार करें।"}, {"label": "सावधानी", "value": "बुवाई से पहले खेत की नमी और बीज की गुणवत्ता जाँचें।"}, {"label": "बुवाई समय", "value": timing["label"]}]}
    plan["sections"]["fertilizer"] = {"status": "demo", "data_type": "DEMO DATA", "message": "नमूना पोषक मात्रा; मिट्टी-जाँच के बिना इसे अंतिम सिफारिश न मानें।", "details": [{"label": "नाइट्रोजन", "value": f"{fertilizer['nitrogen']} kg कुल ({record['fertilizer_kg_ha']['nitrogen']} kg/ha)"}, {"label": "फॉस्फोरस", "value": f"{fertilizer['phosphorus']} kg कुल ({record['fertilizer_kg_ha']['phosphorus']} kg/ha)"}, {"label": "पोटाश", "value": f"{fertilizer['potash']} kg कुल ({record['fertilizer_kg_ha']['potash']} kg/ha)"}, {"label": "आधार", "value": "मिट्टी-जाँच उपलब्ध नहीं; स्थानीय विशेषज्ञ से पुष्टि करें।"}]}
    plan["sections"]["irrigation"] = {"status": "demo", "data_type": "DEMO DATA", "message": "नमूना चरण-आधारित सिंचाई योजना; वास्तविक खेत की नमी और मौसम के अनुसार बदलें।", "details": [{"label": "चरण 1", "value": record["irrigation_stages"][0]}, {"label": "चरण 2", "value": record["irrigation_stages"][1]}, {"label": "निकास", "value": record["irrigation_stages"][2]}, {"label": "क्षेत्र स्थिति", "value": irrigation or "उपलब्ध नहीं"}]}
    plan["sections"]["protection"] = {"status": "demo", "data_type": "DEMO DATA", "message": "नमूना गैर-रासायनिक निगरानी और रोकथाम सलाह।", "details": [{"label": "निगरानी", "value": record["protection"][0]}, {"label": "लक्षण दिखें तो", "value": record["protection"][1]}, {"label": "रसायन", "value": "डेटा उपलब्ध नहीं; कोई मात्रा नहीं दी गई।"}]}
    plan["sections"]["harvest"] = {"status": "demo", "data_type": "DEMO DATA", "message": "नमूना उत्पादन अनुमान, गारंटी नहीं है।", "details": [{"label": "अपेक्षित अवधि", "value": f"{record['harvest']['duration_days']} दिन"}, {"label": "नमूना उपज सीमा", "value": f"{expected_yield} क्विंटल/हेक्टेयर"}, {"label": "इस क्षेत्र का संकेत", "value": f"{expected_yield} क्विंटल/हेक्टेयर × {area_ha:.4f} ha (कुल गणना उपलब्ध नहीं)"}, {"label": "नोट", "value": record["harvest"]["note"]}]}
    gross_low = round(float(expected_yield.split("–")[0]) * area_ha * record["price_inr_q"], 2)
    gross_high = round(float(expected_yield.split("–")[1]) * area_ha * record["price_inr_q"], 2)
    plan["sections"]["economics"] = {"status": "demo", "data_type": "DEMO DATA", "message": "नमूना लागत और आय गणना; कीमत/उपज बाजार या खेत में बदल सकती है।", "details": [{"label": "कुल नमूना लागत", "value": f"₹{total_cost:,.0f}"}, {"label": "लागत आधार", "value": f"₹{total_cost:,.0f} ({area_ha:.4f} ha × ₹{sum(record['cost_inr_ha'].values()):,.0f}/ha)"}, {"label": "नमूना सकल आय सीमा", "value": f"₹{gross_low:,.0f}–₹{gross_high:,.0f}"}, {"label": "नमूना कीमत", "value": f"₹{record['price_inr_q']}/क्विंटल; demo value"}, {"label": "शुद्ध लाभ", "value": "डेटा उपलब्ध नहीं; इसे निश्चित लाभ न मानें।"}]}
    plan["sources"] = [{"title": "RAMU Bareilly Wheat Prototype Dataset", "authority": "DEMO DATA", "status": "DEMO DATA"}]
    plan["limitations"] = ["यह पूरा Bareilly wheat record DEMO DATA है, सत्यापित कृषि सिफारिश नहीं।", *plan["limitations"]]
    return plan


def generate_crop_plan(crop: str, district: str, sowing_timing: str, area: float, area_unit: str, soil_type: str | None, irrigation: str | None) -> Dict[str, Any]:
    area_ha = _area_hectares(area, area_unit)
    plan = {
        "status": "ok",
        "inputs": {"crop": crop, "district": district, "sowing_timing": sowing_timing, "area": area, "area_unit": area_unit, "area_hectares": round(area_ha, 4) if area_ha is not None else None, "soil_type": soil_type or None, "irrigation": irrigation or None},
        "sections": {
            "seed_varieties": {"status": "insufficient_data", "message": "इस फसल, जिले और बुवाई समय के लिए सत्यापित किस्म/बीज-दर का डेटा उपलब्ध नहीं है।"},
            "land_preparation": {"status": "insufficient_data", "message": "स्थानीय और फसल-विशेष भूमि तैयारी की सत्यापित सलाह उपलब्ध नहीं है।"},
            "fertilizer": {"status": "insufficient_data", "message": "विश्वसनीय मिट्टी-जाँच और क्षेत्र-विशेष उर्वरक डेटा के बिना मात्रा नहीं बताई जाएगी।"},
            "irrigation": {"status": "insufficient_data", "message": "सत्यापित फसल-चरण सिंचाई डेटा और खेत की वास्तविक नमी उपलब्ध नहीं है।"},
            "protection": {"status": "insufficient_data", "message": "इस चयन के लिए सत्यापित क्षेत्र-विशेष कीट/रोग प्रबंधन पैकेज उपलब्ध नहीं है।"},
            "harvest": {"status": "insufficient_data", "message": "विश्वसनीय क्षेत्र-विशेष अवधि और उपज-सीमा उपलब्ध नहीं है।"},
            "economics": {"status": "unavailable", "message": "बीज, लागत और बिक्री मूल्य का विश्वसनीय वर्तमान डेटा उपलब्ध नहीं है।"},
        },
        "sources": [],
        "limitations": ["बिघा को एकड़/हेक्टेयर में बदलने का विश्वसनीय जिला-विशेष नियम उपलब्ध नहीं है; इसलिए बिघा विकल्प बंद रखा गया है।", "मिट्टी की वास्तविक नमी, मिट्टी-जाँच और वर्तमान कीमत के बिना मात्रा/लाभ का अनुमान नहीं बनाया गया है."],
    }

    if crop == "गेहूँ" and district == "बरेली" and sowing_timing in BAREILLY_WHEAT_DEMO["sowing_conditions"] and area_ha is not None:
        return _demo_bareilly_wheat_plan(plan, sowing_timing, area_ha, irrigation)

    # The repository contains one explicitly verified source limited to late-sown,
    # irrigated wheat in the CSAUAT Kanpur advisory. Keep its scope narrow.
    if crop == "गेहूँ" and district in {"कानपुर नगर", "कानपुर"} and sowing_timing == "देर से बुवाई" and irrigation:
        varieties = ["Malviya-234", "U.P.-2338", "K.-7903", "K.-1902", "K.-9533", "ND-2643", "H.P.-1744", "N.W.-1014", "U.P.-2425", "D.B.W.-14", "P.B.W.-524", "N.W.-510", "N.W.-1076"]
        plan["sections"]["seed_varieties"] = {"status": "available", "message": "CSAUAT Kanpur की सत्यापित सलाह में देर से बोई जाने वाली सिंचित गेहूँ के लिए ये किस्में दी गई हैं। बीज-दर/कीमत इस स्रोत में उपलब्ध नहीं है, इसलिए कुल बीज मात्रा नहीं निकाली गई है।", "items": [{"name": name, "why": "देर से बुवाई और सिंचित स्थिति के लिए स्रोत में सूचीबद्ध", "duration": "डेटा उपलब्ध नहीं है", "limitations": "स्थानीय कृषि अधिकारी/बीज स्रोत से उपलब्धता और उपयुक्तता की पुष्टि करें।"} for name in varieties], "source": {"title": "CSAUAT Kanpur Nagar Agricultural Advisory 2026", "authority": "CSAUAT Kanpur", "page": 2, "status": "VERIFIED_CURRENT"}}
        plan["sources"].append(plan["sections"]["seed_varieties"]["source"])

    return plan
