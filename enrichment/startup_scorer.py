import logging
from typing import Dict, List, Tuple

from config import config

logger = logging.getLogger(__name__)

STAGE_SCORES: Dict[str, float] = {
    "pre-seed": 2.0,
    "seed": 2.0,
    "series a": 3.0,
    "series b": 2.0,
    "series c": 1.0,
    "angel": 2.0,
    "grant": 1.0,
    "pre-ipo": 1.0,
}


def score_startup(startup: Dict) -> Tuple[float, List[str]]:
    """Return (total_score, list_of_matched_keywords)."""
    score = 0.0
    matched: List[str] = []

    combined = " ".join([
        startup.get("name", ""),
        startup.get("description", ""),
        startup.get("funding_stage", ""),
    ]).lower()

    for keyword in config.keywords:
        if keyword.lower() in combined:
            score += 1.0
            matched.append(keyword)

    stage = startup.get("funding_stage", "").lower()
    for stage_key, bonus in STAGE_SCORES.items():
        if stage_key in stage:
            score += bonus
            break

    return score, matched


def score_startups(startups: List[Dict]) -> List[Dict]:
    """Return startups with score and matched_keywords added, sorted by score desc."""
    results = []
    for startup in startups:
        s, matched = score_startup(startup)
        results.append({
            **startup,
            "score": s,
            "matched_keywords": ",".join(matched),
        })
    results.sort(key=lambda x: x["score"], reverse=True)
    return results
