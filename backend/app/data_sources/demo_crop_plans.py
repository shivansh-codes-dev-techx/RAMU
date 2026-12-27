"""Prototype-only crop planning records.

These values are intentionally marked DEMO DATA and must not be presented as
verified agricultural recommendations.
"""

BAREILLY_WHEAT_DEMO = {
    "data_type": "DEMO DATA",
    "crop": "गेहूँ",
    "region": "Western UP",
    "districts": ["बरेली"],
    "sowing_conditions": {
        "जल्दी बुवाई": {"label": "Early", "seed_rate_kg_ha": 100, "duration_days": "135–145", "varieties": ["HD 2967", "PBW 343"]},
        "समय पर बुवाई": {"label": "Timely", "seed_rate_kg_ha": 100, "duration_days": "135–145", "varieties": ["HD 2967", "DBW 187"]},
        "देर से बुवाई": {"label": "Late", "seed_rate_kg_ha": 125, "duration_days": "120–130", "varieties": ["HD 3059", "DBW 173"]},
    },
    "fertilizer_kg_ha": {"nitrogen": 120, "phosphorus": 60, "potash": 40},
    "irrigation_stages": ["पहली सिंचाई: अंकुरण के बाद खेत की नमी देखकर", "कल्ले निकलने और बालियां निकलने के समय नमी पर विशेष ध्यान", "बारिश या भारी मिट्टी में पानी खड़ा न रहने दें"],
    "protection": ["खेत का नियमित निरीक्षण करें और खरपतवार/रोग के शुरुआती लक्षण नोट करें।", "पीली पत्तियों या रतुआ जैसे लक्षणों पर स्थानीय कृषि विशेषज्ञ से पुष्टि लें।"],
    "harvest": {"duration_days": "120–145 (बुवाई समय पर निर्भर)", "yield_q_ha": "35–48", "note": "उपज मिट्टी, मौसम, प्रबंधन और किस्म के अनुसार बदल सकती है।"},
    "cost_inr_ha": {"seed": 5500, "fertilizer": 8500, "irrigation": 4500, "labour": 12000, "protection": 2500, "other": 5000},
    "price_inr_q": 2400,
}
