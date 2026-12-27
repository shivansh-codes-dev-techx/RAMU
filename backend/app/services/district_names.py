"""UP district name normalisation shared by all data.gov.in datasets.

Each source spells districts differently (mandi: "Kanpur", "Raebarelli",
"Kannuj"; rainfall: "Kanpur Nagar", "Rae Bareli"; crop production:
"KANPUR NAGAR", "ALLAHABAD"). Everything is mapped to one canonical key.
"""
import re
from typing import Optional

# (canonical English name, Hindi name)
_DISTRICTS = [
    ("Agra", "आगरा"), ("Aligarh", "अलीगढ़"), ("Ambedkar Nagar", "अंबेडकर नगर"), ("Amethi", "अमेठी"),
    ("Amroha", "अमरोहा"), ("Auraiya", "औरैया"), ("Ayodhya", "अयोध्या"), ("Azamgarh", "आज़मगढ़"),
    ("Baghpat", "बागपत"), ("Bahraich", "बहराइच"), ("Ballia", "बलिया"), ("Balrampur", "बलरामपुर"),
    ("Banda", "बाँदा"), ("Barabanki", "बाराबंकी"), ("Bareilly", "बरेली"), ("Basti", "बस्ती"),
    ("Bhadohi", "भदोही"), ("Bijnor", "बिजनौर"), ("Budaun", "बदायूँ"), ("Bulandshahr", "बुलंदशहर"),
    ("Chandauli", "चंदौली"), ("Chitrakoot", "चित्रकूट"), ("Deoria", "देवरिया"), ("Etah", "एटा"),
    ("Etawah", "इटावा"), ("Farrukhabad", "फर्रुखाबाद"), ("Fatehpur", "फतेहपुर"), ("Firozabad", "फिरोज़ाबाद"),
    ("Gautam Buddha Nagar", "गौतम बुद्ध नगर"), ("Ghaziabad", "गाज़ियाबाद"), ("Ghazipur", "गाज़ीपुर"),
    ("Gonda", "गोंडा"), ("Gorakhpur", "गोरखपुर"), ("Hamirpur", "हमीरपुर"), ("Hapur", "हापुड़"),
    ("Hardoi", "हरदोई"), ("Hathras", "हाथरस"), ("Jalaun", "जालौन"), ("Jaunpur", "जौनपुर"),
    ("Jhansi", "झाँसी"), ("Kannauj", "कन्नौज"), ("Kanpur Dehat", "कानपुर देहात"), ("Kanpur Nagar", "कानपुर नगर"),
    ("Kasganj", "कासगंज"), ("Kaushambi", "कौशांबी"), ("Kheri", "लखीमपुर खीरी"), ("Kushinagar", "कुशीनगर"),
    ("Lalitpur", "ललितपुर"), ("Lucknow", "लखनऊ"), ("Maharajganj", "महराजगंज"), ("Mahoba", "महोबा"),
    ("Mainpuri", "मैनपुरी"), ("Mathura", "मथुरा"), ("Mau", "मऊ"), ("Meerut", "मेरठ"),
    ("Mirzapur", "मिर्ज़ापुर"), ("Moradabad", "मुरादाबाद"), ("Muzaffarnagar", "मुज़फ़्फ़रनगर"),
    ("Pilibhit", "पीलीभीत"), ("Pratapgarh", "प्रतापगढ़"), ("Prayagraj", "प्रयागराज"), ("Raebareli", "रायबरेली"),
    ("Rampur", "रामपुर"), ("Saharanpur", "सहारनपुर"), ("Sambhal", "संभल"), ("Sant Kabir Nagar", "संत कबीर नगर"),
    ("Shahjahanpur", "शाहजहाँपुर"), ("Shamli", "शामली"), ("Shravasti", "श्रावस्ती"),
    ("Siddharthnagar", "सिद्धार्थनगर"), ("Sitapur", "सीतापुर"), ("Sonbhadra", "सोनभद्र"),
    ("Sultanpur", "सुल्तानपुर"), ("Unnao", "उन्नाव"), ("Varanasi", "वाराणसी"),
]

# source spelling (after key normalisation) -> canonical key
_ALIASES = {
    "kanpur": "kanpurnagar",          # mandi "Kanpur" = Kanpur Nagar; UI chip "कानपुर"
    "kannuj": "kannauj", "raebarelli": "raebareli", "bulandshahar": "bulandshahr",
    "farukhabad": "farrukhabad", "badaun": "budaun", "chitrakut": "chitrakoot",
    "khiri": "kheri", "lakhimpur": "kheri", "lakhimpurkheri": "kheri", "pillibhit": "pilibhit",
    "santkabeernagar": "santkabirnagar", "kushi nagar": "kushinagar", "kushinagar": "kushinagar",
    "siddharthnagar": "siddharthnagar", "shrawasti": "shravasti", "bagpat": "baghpat",
    "allahabad": "prayagraj", "faizabad": "ayodhya", "ambedkarnagar": "ambedkarnagar",
    "santravidasnagar": "bhadohi", "jyotibaphulenagar": "amroha", "kanshiramnagar": "kasganj",
    "panchsheelnagar": "hapur", "maunathbhanjan": "mau", "orai": "jalaun", "noida": "gautambuddhanagar",
    "sultanpurdistrict": "sultanpur",
}

_KEY_RE = re.compile(r"[^a-z0-9]")


def district_key(name: Optional[str]) -> Optional[str]:
    """Canonical comparison key for any source spelling; None when empty."""
    if not name:
        return None
    text = re.sub(r"\(.*?\)", "", str(name)).strip().lower()
    key = _KEY_RE.sub("", text)
    if not key:
        return None
    return _ALIASES.get(key, key)


_KEY_TO_ENGLISH = {district_key(en): en for en, _ in _DISTRICTS}
_HINDI_TO_KEY = {hi: district_key(en) for en, hi in _DISTRICTS}
# UI shortcut chips use the short form
_HINDI_TO_KEY.update({"कानपुर": "kanpurnagar", "लखीमपुर": "kheri", "झांसी": "jhansi", "अलीगढ": "aligarh"})
_HINDI_KEYS_LONGEST_FIRST = sorted(_HINDI_TO_KEY, key=len, reverse=True)


def district_options() -> list[dict[str, str]]:
    """The verified UP district list for UI/API consumers."""
    return [{"english_name": english, "name": hindi} for english, hindi in _DISTRICTS]


def key_from_text(value: Optional[str]) -> Optional[str]:
    """Key from a Hindi or English district name as typed by a farmer or stored in a profile."""
    if not value:
        return None
    text = str(value).strip()
    if text in _HINDI_TO_KEY:
        return _HINDI_TO_KEY[text]
    key = district_key(text)
    return key if key in _KEY_TO_ENGLISH else None


def find_district_in_text(text: str) -> Optional[str]:
    """First (longest-match) known district mentioned in free text; returns canonical key."""
    if not text:
        return None
    for hindi in _HINDI_KEYS_LONGEST_FIRST:
        if hindi in text:
            return _HINDI_TO_KEY[hindi]
    lowered = text.lower()
    for key, english in sorted(_KEY_TO_ENGLISH.items(), key=lambda kv: -len(kv[1])):
        if english.lower() in lowered:
            return key
    return None


def find_districts_in_text(text: str) -> list:
    """All distinct known districts in free text (canonical keys, in order of appearance)."""
    if not text:
        return []
    found = []
    masked = text
    for hindi in _HINDI_KEYS_LONGEST_FIRST:  # longest first so "कानपुर देहात" hides "कानपुर"
        pos = masked.find(hindi)
        while pos >= 0:
            found.append((pos, _HINDI_TO_KEY[hindi]))
            masked = masked[:pos] + " " * len(hindi) + masked[pos + len(hindi):]
            pos = masked.find(hindi)
    ordered = []
    for _, key in sorted(found):
        if key not in ordered:
            ordered.append(key)
    return ordered


def english_name(key: Optional[str]) -> Optional[str]:
    return _KEY_TO_ENGLISH.get(key) if key else None


def hindi_name(key: Optional[str]) -> Optional[str]:
    if not key:
        return None
    for en, hi in _DISTRICTS:
        if district_key(en) == key:
            return hi
    return None
