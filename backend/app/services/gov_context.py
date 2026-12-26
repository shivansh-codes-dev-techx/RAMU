"""Farmer-facing Hindi text built from stored data.gov.in datasets.

All blocks are labelled as historical and never imply current conditions. Every function returns
None when there is no supporting data (or the database is unavailable), so callers just skip the block.
"""
import logging
from typing import Callable, Optional

from app.services import gov_data_service as svc
from app.services.district_names import hindi_name

logger = logging.getLogger(__name__)

_SEASON_HI = {"Rabi": "रबी", "Kharif": "खरीफ", "Summer": "जायद", "Whole Year": "पूरे वर्ष"}
_MONTH_HI = {
    1: "जनवरी", 2: "फ़रवरी", 3: "मार्च", 4: "अप्रैल", 5: "मई", 6: "जून",
    7: "जुलाई", 8: "अगस्त", 9: "सितंबर", 10: "अक्टूबर", 11: "नवंबर", 12: "दिसंबर",
}
_CROP_HI = {"wheat": "गेहूँ", "rice": "धान"}

CROP_SOURCE = {
    "title": "District-wise, Season-wise Crop Production Statistics (1997–2014)",
    "source": "data.gov.in — Ministry of Agriculture & Farmers Welfare",
    "type": "historical_statistics",
}
RAIN_SOURCE = {
    "title": "Daily District-wise Rainfall Data (2018–2025, model-based)",
    "source": "data.gov.in — Department of Water Resources (NRSC VIC / IMD grid model)",
    "type": "historical_statistics",
}


def _session(factory: Optional[Callable]):
    if factory:
        return factory()
    from app.database.session import SessionLocal

    return SessionLocal()


def crop_history_text(dkey: Optional[str], crop: str, session_factory: Optional[Callable] = None) -> Optional[str]:
    if not dkey:
        return None
    try:
        db = _session(session_factory)
        try:
            s = svc.crop_yield_summary(db, dkey, crop)
        finally:
            db.close()
    except Exception as exc:
        logger.warning("crop history unavailable: %s", type(exc).__name__)
        return None
    if not s:
        return None
    name = hindi_name(dkey) or s["district"]
    crop_hi = _CROP_HI.get(s["crop"], s["crop"])
    season = _SEASON_HI.get(s["season"], s["season"])
    y0, y1 = s["recent_years"][0], s["recent_years"][-1]
    text = (
        f"पुराने सरकारी आँकड़े (केवल इतिहास, {s['first_year']}–{s['last_year']}; यह आज की स्थिति नहीं है): "
        f"{name} में {crop_hi} ({season}) की औसत उपज (उत्पादन ÷ क्षेत्रफल) वर्ष {y0}–{y1} में लगभग {s['recent_yield']:.2f} रही"
    )
    state = s["state_yield_same_years"]
    if state:
        rel = "ज़्यादा" if s["recent_yield"] > state * 1.03 else ("कम" if s["recent_yield"] < state * 0.97 else "लगभग बराबर")
        text += f", जो उसी अवधि में उत्तर प्रदेश के औसत ({state:.2f}) से {rel} है"
    text += "।"
    if s["trend_pct_first3_vs_last3"] is not None:
        text += f" शुरुआती 3 वर्षों की तुलना में अंतिम 3 वर्षों में उपज {s['trend_pct_first3_vs_last3']:+.1f}% बदली।"
    text += " (स्रोत में इकाइयाँ नहीं दी गई हैं, इसलिए केवल अनुपात और तुलना दी गई है। बुवाई का फ़ैसला अपने KVK की सलाह से करें।)"
    return text


def rainfall_history_text(dkey: Optional[str], months, session_factory: Optional[Callable] = None) -> Optional[str]:
    if not dkey:
        return None
    try:
        db = _session(session_factory)
        try:
            rows = svc.rainfall_climatology(db, dkey, months)
        finally:
            db.close()
    except Exception as exc:
        logger.warning("rainfall history unavailable: %s", type(exc).__name__)
        return None
    if not rows:
        return None
    name = hindi_name(dkey) or rows[0]["district"]
    parts = [
        f"{_MONTH_HI[r['month']]}: औसत {r['mean_mm']:.0f} मिमी (कम से कम {r['min_mm']:.0f}, ज़्यादा से ज़्यादा {r['max_mm']:.0f})"
        for r in rows
    ]
    y0, y1 = min(r["years"][0] for r in rows), max(r["years"][1] for r in rows)
    return (
        f"पिछले वर्षों की औसत वर्षा, {name} ({y0}–{y1}; मॉडल-आधारित सरकारी आँकड़े, यह आज का पूर्वानुमान नहीं है): "
        + "; ".join(parts) + "।"
    )
