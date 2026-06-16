"""
news_analyzer.py — AI simulation: keyword-based news event classifier.

Receives a free-text news snippet and returns:
  { event_type, impact_score, confidence }

Real implementation would call an LLM or fine-tuned NER model.
Here we use weighted keyword matching as a stand-in.
"""

KEYWORDS: dict[str, list[str]] = {
    "WAR": [
        "war", "invasion", "attack", "bombing", "military assault",
        "armed conflict", "ground offensive", "military strike", "declared war",
        "troops cross border", "combat operations",
    ],
    "MILITARY_ESCALATION": [
        "military escalation", "troop buildup", "troops deployed",
        "missile test", "naval exercise", "mobilization",
        "military buildup", "armed forces alert", "military drill", "artillery fire",
    ],
    "EU_SANCTIONS_DISCUSSION": [
        "eu sanctions", "european union sanctions", "eu leaders discuss",
        "brussels sanctions", "european commission sanctions",
        "eu foreign ministers", "eu council sanctions", "eu restrictive measures",
        "european parliament sanctions",
    ],
    "US_SANCTIONS_DISCUSSION": [
        "us sanctions", "american sanctions", "washington sanctions",
        "treasury sanctions", "ofac", "state department sanctions",
        "us treasury", "white house sanctions", "congress sanctions",
        "executive order sanctions",
    ],
    "UN_EMERGENCY_MEETING": [
        "un emergency", "security council emergency", "un convenes",
        "un security council", "united nations meeting", "un session",
        "veto", "un resolution", "general assembly emergency", "un urgently",
    ],
    "ASSET_FREEZE": [
        "asset freeze", "frozen assets", "accounts frozen", "assets seized",
        "financial freeze", "bank accounts blocked", "wealth frozen", "funds frozen",
    ],
    "OLIGARCH_SANCTIONS": [
        "oligarch", "billionaire sanctioned", "tycoon", "luxury seizure",
        "superyacht seized", "private jet seized", "elite sanctioned",
        "high-net-worth individual sanctioned",
    ],
    "EXPORT_RESTRICTIONS": [
        "export ban", "export restriction", "trade embargo", "export controls",
        "technology ban", "arms embargo", "chip ban", "semiconductor ban",
        "goods restricted", "dual-use ban",
    ],
    "DIPLOMATIC_CRISIS": [
        "diplomatic crisis", "ambassador expelled", "embassy closed",
        "diplomatic incident", "consul expelled", "persona non grata",
        "diplomatic relations severed", "ambassador recalled", "relations deteriorate",
    ],
    "PEACE_AGREEMENT": [
        "peace agreement", "peace deal", "peace treaty", "peace accord",
        "signed peace", "peace framework", "end of conflict", "peace talks concluded",
    ],
    "CEASEFIRE": [
        "ceasefire", "cease-fire", "truce", "armistice",
        "halt in fighting", "suspension of hostilities", "humanitarian pause",
    ],
    "SANCTIONS_RELIEF": [
        "sanctions lifted", "sanctions removed", "sanctions relief",
        "sanctions eased", "sanctions waived", "restrictions lifted", "embargo lifted",
    ],
    "DIPLOMATIC_NORMALIZATION": [
        "diplomatic normalization", "restored relations", "normalized relations",
        "reopened embassy", "resumed talks", "diplomatic breakthrough", "restored diplomatic",
    ],
    "TRADE_RESTORATION": [
        "trade restored", "trade resumption", "trade deal signed",
        "economic cooperation", "trade agreement", "market reopened", "goods flowing",
    ],
}

IMPACT_SCORES: dict[str, int] = {
    "WAR": 20,
    "MILITARY_ESCALATION": 15,
    "EU_SANCTIONS_DISCUSSION": 15,
    "US_SANCTIONS_DISCUSSION": 15,
    "UN_EMERGENCY_MEETING": 10,
    "ASSET_FREEZE": 10,
    "OLIGARCH_SANCTIONS": 10,
    "EXPORT_RESTRICTIONS": 8,
    "DIPLOMATIC_CRISIS": 8,
    "PEACE_AGREEMENT": -20,
    "CEASEFIRE": -15,
    "SANCTIONS_RELIEF": -15,
    "DIPLOMATIC_NORMALIZATION": -10,
    "TRADE_RESTORATION": -10,
}


def analyze_news(text: str) -> dict:
    """
    Classify a news snippet into the most likely event type.

    Returns the event type with the most keyword hits plus its impact score.
    Confidence is 'high' if 2+ keywords matched, else 'medium', else 'low'.
    """
    text_lower = text.lower()
    votes: dict[str, int] = {}
    for event_type, keywords in KEYWORDS.items():
        count = sum(1 for kw in keywords if kw in text_lower)
        if count:
            votes[event_type] = count

    if not votes:
        return {
            "event_type": "DIPLOMATIC_CRISIS",
            "impact_score": IMPACT_SCORES["DIPLOMATIC_CRISIS"],
            "confidence": "low",
            "note": "No strong keyword match — defaulting to DIPLOMATIC_CRISIS",
        }

    best = max(votes, key=lambda k: votes[k])
    confidence = "high" if votes[best] >= 2 else "medium"
    return {
        "event_type": best,
        "impact_score": IMPACT_SCORES[best],
        "confidence": confidence,
        "matched_keywords": votes[best],
    }
