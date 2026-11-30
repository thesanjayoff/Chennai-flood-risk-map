"""Turn MCI feature contributions into plain-language "top reasons" text,
in English and Tamil, for ward cards and cell info panels.
"""

from __future__ import annotations

import numpy as np

REASON_TEXT = {
    "inv_rel_elev": {
        "en": "sits low relative to its surroundings",
        "ta": "சுற்றியுள்ள இடங்களை விட தாழ்வாக உள்ளது",
    },
    "inv_hand": {
        "en": "is close in height to the nearest drainage channel (low HAND)",
        "ta": "அருகிலுள்ள வடிகால் அளவுக்கு உயரத்தில் நெருக்கமாக உள்ளது",
    },
    "twi": {
        "en": "has a high topographic wetness index (water tends to collect here)",
        "ta": "உயர் நிலத்தோற்ற ஈரப்பதன் குறியீட்டைக் கொண்டுள்ளது (நீர் தங்கும் வாய்ப்பு)",
    },
    "flow_acc": {
        "en": "receives runoff draining from a large upslope area",
        "ta": "பெரிய மேல்பகுதி நீர்வடி பகுதியிலிருந்து ஓட்டத்தைப் பெறுகிறது",
    },
    "inv_dist_water": {
        "en": "is close to a river, canal, lake, or the coast",
        "ta": "ஆறு, கால்வாய், ஏரி அல்லது கடற்கரைக்கு அருகில் உள்ளது",
    },
    "imperviousness": {
        "en": "has a lot of built-up, paved surface that sheds rainfall quickly",
        "ta": "மழைநீரை விரைவாக வெளியேற்றும் கட்டப்பட்ட, திட மேற்பரப்பு அதிகம் உள்ளது",
    },
    "rainfall": {
        "en": "has historically received intense rainfall",
        "ta": "வரலாற்று ரீதியாக அதிக மழைப்பொழிவைப் பெற்றுள்ளது",
    },
    "soil_infiltration_inv": {
        "en": "has soil with limited capacity to absorb water (coarse estimate)",
        "ta": "நீரை உறிஞ்சும் திறன் குறைந்த மண்ணைக் கொண்டுள்ளது (தோராயமான மதிப்பீடு)",
    },
}


def top_reasons_for_ward(mean_normalized_by_feature: dict[str, float], weights: dict[str, float], top_n: int = 3) -> list[dict]:
    contributions = {
        k: mean_normalized_by_feature.get(k, 0.0) * w
        for k, w in weights.items()
        if k in mean_normalized_by_feature
    }
    ranked = sorted(contributions.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    out = []
    for key, contribution in ranked:
        text = REASON_TEXT.get(key, {"en": key, "ta": key})
        out.append({
            "feature": key,
            "contribution": round(float(contribution), 4),
            "text_en": text["en"],
            "text_ta": text["ta"],
        })
    return out
