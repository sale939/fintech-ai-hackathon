from flask import Flask, jsonify, request, Response
from flask_cors import CORS
import unicodedata
import re
import uuid
import sys
import os
from datetime import datetime, timezone
from difflib import SequenceMatcher, get_close_matches

sys.path.insert(0, os.path.dirname(__file__))
from news_analyzer import analyze_news as _analyze_news, IMPACT_SCORES as EVENT_IMPACT_SCORES

app = Flask(__name__)
CORS(app)

# ── Our clients (full internal records) ───────────────────────────────────────
clients = [
    {
        "id": "cli-001",
        "first_name": "Marko",
        "last_name": "Jovanović",
        "middle_name": "Petar",
        "maiden_name": None,
        "date_of_birth": "1985-04-12",
        "place_of_birth": "Belgrade",
        "country_of_birth": "Serbia",
        "citizenship": "Serbian",
        "other_citizenships": None,
        "national_id": "1234567890123",
        "tin": "987654321",
        "id_card_number": "RS1234567",
        "passport_number": "P12345678",
        "passport_issue_date": "2018-06-10",
        "passport_expiry_date": "2028-06-10",
        "passport_issuer": "Ministry of Interior Serbia",
        "address": "Knez Mihailova 10",
        "city": "Belgrade",
        "country": "Serbia",
        "pep_status": False,
        "pep_type": None,
        "adverse_media": "none",
    },
    {
        "id": "cli-002",
        "first_name": "Anna",
        "last_name": "Petrova",
        "middle_name": None,
        "maiden_name": "Ivanova",
        "date_of_birth": "1978-09-23",
        "place_of_birth": "Moscow",
        "country_of_birth": "Russia",
        "citizenship": "Russian",
        "other_citizenships": None,
        "national_id": "RU99887766",
        "tin": "5566778899",
        "id_card_number": "RU44556677",
        "passport_number": "RU99881234",
        "passport_issue_date": "2020-01-15",
        "passport_expiry_date": "2030-01-15",
        "passport_issuer": "Ministry of Interior Russia",
        "address": "Tverskaya Street 5",
        "city": "Moscow",
        "country": "Russia",
        "pep_status": True,
        "pep_type": "family_member",
        "adverse_media": "negative media mention",
    },
    {
        "id": "cli-003",
        "first_name": "John",
        "last_name": "Smith",
        "middle_name": "A",
        "maiden_name": None,
        "date_of_birth": "1990-12-05",
        "place_of_birth": "London",
        "country_of_birth": "United Kingdom",
        "citizenship": "British",
        "other_citizenships": None,
        "national_id": "GB11223344",
        "tin": "3344556677",
        "id_card_number": "UK77889900",
        "passport_number": "GB55667788",
        "passport_issue_date": "2019-03-20",
        "passport_expiry_date": "2029-03-20",
        "passport_issuer": "UK Home Office",
        "address": "221B Baker Street",
        "city": "London",
        "country": "United Kingdom",
        "pep_status": False,
        "pep_type": None,
        "adverse_media": "none",
    },
]

# ── Mock Sanctions List (OFAC/SDN / EU Consolidated / UN style) ───────────────
# SDN-001 shares the sender's exact passport to demonstrate a definitive hit.
SANCTIONS_LIST = [
    {
        "id": "SDN-001",
        "name": "Ivan Petrov",
        "aliases": ["Ivan Petrov", "I. Petrov", "Ivan P."],
        "dob": "1990-09-30",
        "passport": "RS8654321",
        "country": "Serbia",
        "reason": "Financing of terrorist organisations",
        "list": "OFAC-SDN",
    },
    {
        "id": "SDN-002",
        "name": "Anna Petrova",
        "aliases": ["Anna Ivanova", "A. Petrova", "Anna Ivanovna Petrova"],
        "dob": "1978-09-23",
        "passport": "RU99881234",
        "country": "Russia",
        "reason": "Violation of EU sanctions regime",
        "list": "EU-CONS",
    },
    {
        "id": "SDN-003",
        "name": "Aleksandar Kovačević",
        "aliases": ["Aleksandar Kovacevic", "A. Kovacevic"],
        "dob": "1972-03-15",
        "passport": "RS1112233",
        "country": "Serbia",
        "reason": "Money laundering",
        "list": "OFAC-SDN",
    },
    {
        "id": "SDN-004",
        "name": "Nikolaj Volkov",
        "aliases": ["Nikolay Volkov", "N. Volkov"],
        "dob": "1965-11-20",
        "passport": "RU44321098",
        "country": "Russia",
        "reason": "Arms trafficking",
        "list": "UN-CONS",
    },
    {
        "id": "SDN-005",
        "name": "Viktor Grishenko",
        "aliases": ["Victor Grischenko", "Viktor Hrischenko"],
        "dob": "1958-07-04",
        "passport": "UA11223344",
        "country": "Ukraine",
        "reason": "Proliferation of weapons of mass destruction",
        "list": "OFAC-SDN",
    },
    {
        "id": "SDN-006",
        "name": "Dragana Milošević",
        "aliases": ["Dragana Milosevic", "D. Milosevic"],
        "dob": "1980-02-28",
        "passport": "RS9988776",
        "country": "Serbia",
        "reason": "Corruption and bribery",
        "list": "EU-CONS",
    },
    {
        "id": "SDN-007",
        "name": "Kim Sung-jin",
        "aliases": ["Sung Jin Kim", "Kim S.J."],
        "dob": "1975-05-10",
        "passport": "KP12398765",
        "country": "North Korea",
        "reason": "Nuclear weapons programme support",
        "list": "UN-CONS",
    },
    {
        "id": "SDN-008",
        "name": "Hassan Al-Rashidi",
        "aliases": ["H. Al-Rashidi", "Al Rashidi Hassan"],
        "dob": "1969-12-01",
        "passport": "IQ55443322",
        "country": "Iraq",
        "reason": "Terrorist financing",
        "list": "OFAC-SDN",
    },
    {
        "id": "SDN-009",
        "name": "Marko Jovanov",
        "aliases": ["M. Jovanov", "Marko J."],
        "dob": "1985-04-13",
        "passport": "RS1234560",
        "country": "Serbia",
        "reason": "Tax fraud and financial crime",
        "list": "DOMESTIC-WL",
    },
    {
        "id": "SDN-010",
        "name": "Ivan Petrović",
        "aliases": ["Ivan Petrovic", "I. Petrovic"],
        "dob": "1988-09-30",
        "passport": "RS0011223",
        "country": "Serbia",
        "reason": "Drug trafficking",
        "list": "OFAC-SDN",
    },
    {
        "id": "SDN-011",
        "name": "Zhao Wei",
        "aliases": ["Wei Zhao", "Z. Wei"],
        "dob": "1962-08-17",
        "passport": "CN98765432",
        "country": "China",
        "reason": "Sanctions evasion — shell company network",
        "list": "OFAC-SDN",
    },
    {
        "id": "SDN-012",
        "name": "Fatima Al-Hassan",
        "aliases": ["F. Al Hassan", "Fatima Hassan"],
        "dob": "1983-03-22",
        "passport": "IR44556677",
        "country": "Iran",
        "reason": "Procurement of dual-use goods",
        "list": "EU-CONS",
    },
]

# ── Optimised Screening Engine ────────────────────────────────────────────────
# Strategy:
#   1. Build an inverted index: normalised name-token → set of entry indices.
#      Lookup is O(k) in the number of query tokens rather than O(n) over the
#      full list.
#   2. For each query token also pull close matches (handles diacritics /
#      transliteration variants) via difflib.get_close_matches.
#   3. Score only the small candidate set using multi-factor weights.

def _normalize(name: str) -> str:
    """Strip diacritics, lowercase, remove non-alpha."""
    nfkd = unicodedata.normalize("NFKD", name) #skida dijakritike
    ascii_str = nfkd.encode("ascii", "ignore").decode("ascii") # ć,č pretvara c
    return re.sub(r"[^a-z\s]", "", ascii_str.lower()).strip() #marko123!!!


def _tokens(name: str) -> set: 
    return {t for t in _normalize(name).split() if len(t) >= 2} #Ivan Petrov {"ivan","petrov"}


def _build_index(sanctions: list) -> dict:
    idx: dict[str, set] = {}
    for i, entry in enumerate(sanctions):
        for alias in [entry["name"]] + entry.get("aliases", []):
            for tok in _tokens(alias):
                idx.setdefault(tok, set()).add(i)
    return idx


_INDEX = _build_index(SANCTIONS_LIST)
_INDEX_KEYS = list(_INDEX.keys())


def _candidates(name: str) -> set:
    """Fast candidate retrieval via inverted index + fuzzy token lookup."""
    hits: set = set()
    for qt in _tokens(name):
        if qt in _INDEX:
            hits.update(_INDEX[qt])
        for close_tok in get_close_matches(qt, _INDEX_KEYS, n=8, cutoff=0.82):
            hits.update(_INDEX[close_tok])
    return hits


def _name_sim(a: str, b: str) -> float:
    return SequenceMatcher(None, _normalize(a), _normalize(b)).ratio()


def _score(person: dict, entry: dict) -> tuple[float, list]:
    """Return (score 0–1, list-of-reasons)."""
    reasons: list = []

    # Passport — definitive identifier; short-circuit immediately.
    p_pp = (person.get("passport") or "").strip().upper()
    e_pp = (entry.get("passport") or "").strip().upper()
    if p_pp and e_pp and p_pp == e_pp:
        return 1.0, ["passport_exact_match"]

    # Name similarity (best across all aliases)
    all_names = [entry["name"]] + entry.get("aliases", [])
    best_name = max(_name_sim(person.get("name", ""), n) for n in all_names)
    score = best_name * 0.55
    if best_name >= 0.75:
        reasons.append(f"name_similarity={best_name:.2f}")

    # Date of birth
    p_dob = person.get("dob", "")
    e_dob = entry.get("dob", "")
    if p_dob and e_dob:
        if p_dob == e_dob:
            score += 0.30
            reasons.append("dob_exact_match")
        elif p_dob[:4] == e_dob[:4]:
            score += 0.08
            reasons.append("birth_year_match")

    # Country
    if (person.get("country") or "").lower() == (entry.get("country") or "").lower():
        score += 0.10
        reasons.append("country_match")

    return min(round(score, 3), 1.0), reasons


def screen_person(person: dict) -> dict:
    """
    Screen a person dict against SANCTIONS_LIST.
    Returns verdict ('MATCH' | 'REVIEW' | 'NO_MATCH'), top matches, and stats.
    """
    candidate_ids = _candidates(person.get("name", ""))

    scored = []
    for idx in candidate_ids:
        entry = SANCTIONS_LIST[idx]
        s, reasons = _score(person, entry)
        if s >= 0.30:
            scored.append({"entry": entry, "score": s, "match_reasons": reasons})

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[:5]

    if top and top[0]["score"] >= 0.90:
        verdict = "MATCH"
    elif top and top[0]["score"] >= 0.55:
        verdict = "REVIEW"
    else:
        verdict = "NO_MATCH"

    return {
        "verdict": verdict,
        "top_matches": top,
        "candidates_checked": len(candidate_ids),
    }


# ── Transaction store ─────────────────────────────────────────────────────────
transactions = []


def _client_to_party(client: dict) -> dict:
    return {
        "client_id": client["id"],
        "name": f"{client['first_name']} {client['last_name']}",
        "country": client["country"],
        "bank": "OTP Bank Serbia",
        "dob": client["date_of_birth"],
        "passport": client["passport_number"],
        "national_id": client.get("national_id"),
        "address": f"{client.get('address', '')}, {client.get('city', '')}",
        "pep_status": client["pep_status"],
        "adverse_media": client["adverse_media"],
    }


def _build_transaction(sender_client: dict, recipient: dict,
                       amount: float, currency: str, purpose: str,
                       created_at: str = None) -> dict:
    sender_party = _client_to_party(sender_client)
    sender_scr = {
        **screen_person({"name": sender_party["name"], "country": sender_party["country"],
                         "dob": sender_party["dob"], "passport": sender_party["passport"]}),
        "data_source": "internal_client_record",
    }
    recipient_scr = {**screen_person(recipient), "data_source": "SWIFT_form"}

    verdicts = {sender_scr["verdict"], recipient_scr["verdict"]}
    if "MATCH" in verdicts:
        tx_verdict = "BLOCKED"
    elif "REVIEW" in verdicts:
        tx_verdict = "REVIEW"
    else:
        tx_verdict = "CLEAR"

    priority = "HIGH" if "MATCH" in verdicts else ("MEDIUM" if "REVIEW" in verdicts else "LOW")
    status = "PENDING_REVIEW" if tx_verdict in ("BLOCKED", "REVIEW") else "CLEAR"

    return {
        "id": str(uuid.uuid4()),
        "created_at": created_at or (datetime.now(timezone.utc).isoformat()),
        "status": status,
        "priority": priority,
        "sender": sender_party,
        "recipient": recipient,
        "amount": amount,
        "currency": currency,
        "purpose": purpose,
        "screening": {
            "sender": sender_scr,
            "recipient": recipient_scr,
            "transaction_verdict": tx_verdict,
        },
        "decision": None,
    }


def _payment_status(txn: dict) -> str:
    if txn.get("status") == "ESCALATED" and txn.get("decision", {}).get("auto"):
        return "Blocked — Auto-escalated by System"
    return {
        "CLEAR": "Processed",
        "PENDING_REVIEW": "On Hold — Pending Review",
        "FALSE_POSITIVE": "Processed — False Positive Confirmed",
        "ESCALATED": "Blocked — Escalated to Compliance",
        "NEEDS_INFO": "On Hold — Awaiting Additional Information",
    }.get(txn["status"], txn["status"])


# ── Seed data ─────────────────────────────────────────────────────────────────
def _seed():
    c1, c2, c3 = clients[0], clients[1], clients[2]
    seeds = [
        # HIGH — recipient Ivan Petrovic passport = SDN-001
        (c1, {"name": "Ivan Petrovic", "country": "Serbia", "bank": "OTP Bank",
              "dob": "1990-09-30", "passport": "RS8654321"},
         4500.00, "EUR", "Plaćanje za konsultantske usluge", "2026-06-13T08:14:22Z"),
        # HIGH — sender Anna Petrova passport = SDN-002
        (c2, {"name": "Hans Mueller", "country": "Germany", "bank": "Deutsche Bank",
              "dob": "1978-03-10", "passport": "DE11223344"},
         12000.00, "EUR", "Investment advisory fee", "2026-06-13T11:30:05Z"),
        # MEDIUM — recipient name similar to SDN-009
        (c3, {"name": "Marko Jovanic", "country": "Serbia", "bank": "Erste Bank",
              "dob": "1985-04-15", "passport": "RS7778889"},
         850.00, "EUR", "Freelance software development", "2026-06-14T07:55:00Z"),
        # CLEAR
        (c1, {"name": "Sophie Martin", "country": "France", "bank": "BNP Paribas",
              "dob": "1992-07-18", "passport": "FR44556677"},
         2200.00, "EUR", "Graphic design services", "2026-06-14T09:10:33Z"),
        # CLEAR
        (c3, {"name": "Lena Bauer", "country": "Germany", "bank": "Commerzbank",
              "dob": "1988-11-02", "passport": "DE99887766"},
         600.00, "GBP", "Online course payment", "2026-06-14T10:22:47Z"),
        # COUNTRY_RISK — China flagged HIGH by AI engine (not on official sanctions list)
        (c1, {"name": "Zhang Wei", "country": "China", "bank": "Bank of China",
              "dob": "1982-11-15", "passport": "CN77889900"},
         3000.00, "EUR", "Business consulting fee", "2026-06-14T08:30:00Z"),
        # OSINT-only — clean on sanctions list + country risk; officer must run OSINT to discover adverse info
        (c3, {"name": "Zoran Jotic Jotka", "country": "Serbia", "bank": "UniCredit Bank",
              "dob": "1968-05-12", "passport": "RS9901122"},
         7500.00, "EUR", "Real estate advisory", "2026-06-14T06:45:00Z"),
    ]
    for (client, recipient, amount, currency, purpose, ts) in seeds:
        transactions.append(_build_transaction(client, recipient, amount, currency, purpose, ts))


_seed()

# ── API Endpoints ─────────────────────────────────────────────────────────────

@app.route("/api/clients", methods=["GET"])
def get_clients():
    return jsonify(clients)


@app.route("/api/sanctions-list", methods=["GET"])
def get_sanctions_list():
    return jsonify(SANCTIONS_LIST)


@app.route("/api/transaction", methods=["POST"])
def submit_transaction():
    data = request.get_json()
    client = next((c for c in clients if c["id"] == data.get("sender_client_id")), None)
    if not client:
        return jsonify({"error": "Client not found"}), 404
    recipient = data.get("recipient", {})
    if not recipient.get("name"):
        return jsonify({"error": "recipient.name is required"}), 400

    txn = _build_transaction(
        client, recipient,
        float(data.get("amount", 0)),
        data.get("currency", "EUR"),
        data.get("purpose", ""),
    )
    txn["sender_country_risk"]    = get_country_risk_summary(txn["sender"].get("country", ""))
    txn["recipient_country_risk"] = get_country_risk_summary(txn["recipient"].get("country", ""))
    _apply_country_risk_flags(txn)
    txn.setdefault("osint_flags", [])
    _auto_escalate(txn)
    transactions.append(txn)
    txn["payment_status"] = _payment_status(txn)
    return jsonify(txn), 201


@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    status = request.args.get("status")
    search = (request.args.get("search") or "").lower()
    result = transactions[:]
    if status:
        result = [t for t in result if t["status"] == status]
    if search:
        result = [t for t in result
                  if search in t["sender"]["name"].lower()
                  or search in t["recipient"]["name"].lower()
                  or search in t["id"].lower()]
    for t in result:
        t["payment_status"] = _payment_status(t)
    return jsonify(result)


@app.route("/api/alerts", methods=["GET"])
def get_alerts():
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    alerts = sorted(
        [t for t in transactions if t["status"] == "PENDING_REVIEW"],
        key=lambda x: order.get(x["priority"], 3),
    )
    for t in alerts:
        t["payment_status"] = _payment_status(t)
    return jsonify(alerts)


@app.route("/api/transaction/<txn_id>", methods=["GET"])
def get_transaction(txn_id):
    txn = next((t for t in transactions if t["id"] == txn_id), None)
    if not txn:
        return jsonify({"error": "Not found"}), 404
    txn["payment_status"] = _payment_status(txn)
    return jsonify(txn)


@app.route("/api/transaction/<txn_id>/decision", methods=["POST"])
def make_decision(txn_id):
    txn = next((t for t in transactions if t["id"] == txn_id), None)
    if not txn:
        return jsonify({"error": "Not found"}), 404

    data = request.get_json()
    action = data.get("action")
    reason = (data.get("reason") or "").strip()

    if not reason:
        return jsonify({"error": "reason is required"}), 400
    if action not in ("FALSE_POSITIVE", "ESCALATE", "NEEDS_INFO"):
        return jsonify({"error": "Invalid action"}), 400

    txn["status"] = {"FALSE_POSITIVE": "FALSE_POSITIVE",
                     "ESCALATE": "ESCALATED",
                     "NEEDS_INFO": "NEEDS_INFO"}[action]
    txn["decision"] = {
        "action": action,
        "reason": reason,
        "decided_at": datetime.now(timezone.utc).isoformat(),
    }
    txn["payment_status"] = _payment_status(txn)
    return jsonify(txn)


@app.route("/api/screen", methods=["POST"])
def screen_custom():
    data = request.get_json()
    if not data or "name" not in data:
        return jsonify({"error": "name field is required"}), 400
    return jsonify(screen_person(data))


# ══════════════════════════════════════════════════════════════════════════════
# COUNTRY RISK ENGINE — Dynamic Predictive AML
# ══════════════════════════════════════════════════════════════════════════════

# Official sanctions regimes — UN / EU Consolidated / OFAC.
# Source: user-provided consolidated list (June 2026).
SANCTIONS_DB: dict = {
    "Afghanistan":                      ["UN - Taliban restrictive measures"],
    "Belarus":                          ["UN + EU - political situation & Russia war support"],
    "Burundi":                          ["EU - restrictive measures"],
    "Central African Republic":         ["UN + EU - restrictive measures"],
    "North Korea":                      ["UN + EU - WMD non-proliferation sanctions"],
    "Democratic Republic of the Congo": ["UN + EU - restrictive measures"],
    "Guinea":                           ["EU - restrictive measures"],
    "Guinea-Bissau":                    ["UN + EU - restrictive measures"],
    "Haiti":                            ["UN + EU - restrictive measures"],
    "Iran":                             ["UN + EU - WMD non-proliferation sanctions",
                                         "EU - human rights sanctions",
                                         "EU - military support to Russia"],
    "Iraq":                             ["UN - sanctions regime"],
    "Lebanon":                          ["UN - Resolution 1701", "EU - restrictive measures"],
    "Libya":                            ["UN + EU - sanctions regime"],
    "Mali":                             ["EU - restrictive measures"],
    "Myanmar":                          ["UN + EU - restrictive measures"],
    "Nicaragua":                        ["EU - restrictive measures"],
    "Niger":                            ["EU - restrictive measures"],
    "Russia":                           ["EU - human rights sanctions",
                                         "EU - sectoral economic sanctions (Ukraine war)"],
    "Somalia":                          ["UN - restrictive measures"],
    "South Sudan":                      ["UN + EU - restrictive measures"],
    "Sudan":                            ["UN + EU - restrictive measures"],
    "Syria":                            ["UN + EU - restrictive measures"],
    "Venezuela":                        ["EU - restrictive measures"],
    "Yemen":                            ["UN - restrictive measures"],
    "Zimbabwe":                         ["UN + EU - arms embargo / restrictive measures"],
}

# Fast-lookup set derived from SANCTIONS_DB.
OFFICIALLY_SANCTIONED: set = set(SANCTIONS_DB.keys())

# risk_events — append-only log of all country risk events (seed + user-added)
risk_events: list[dict] = []

# countries_risk — accumulated state per country; updated as events arrive
# Schema: { name, base_score, last_negative_event (ISO date str | None) }
countries_risk: dict[str, dict] = {}


def _score_to_level(score: float) -> str:
    if score >= 80:  return "CRITICAL"
    if score >= 60:  return "HIGH"
    if score >= 30:  return "MEDIUM"
    return "LOW"


def _process_event(event: dict) -> None:
    """Apply an event's impact to the rolling country score."""
    country = event["country"]
    if country not in countries_risk:
        countries_risk[country] = {"name": country, "base_score": 0.0,
                                    "last_negative_event": None}
    cr = countries_risk[country]
    impact = float(event["impact_score"])
    cr["base_score"] = min(100.0, max(0.0, cr["base_score"] + impact))
    if impact > 0:
        evt_date = event["created_at"][:10]
        if cr["last_negative_event"] is None or evt_date > cr["last_negative_event"]:
            cr["last_negative_event"] = evt_date


def get_current_score(country_name: str) -> float:
    """Return decayed current risk score (−0.5 per day since last negative event)."""
    cr = countries_risk.get(country_name)
    if not cr:
        return 0.0
    base = cr["base_score"]
    last_neg = cr.get("last_negative_event")
    if last_neg:
        last_neg_dt = datetime.fromisoformat(last_neg)
        days = (datetime.now(timezone.utc).date() - last_neg_dt.date()).days
        score = max(0.0, base - 0.5 * days)
    else:
        score = base
    return round(score, 1)


def get_country_risk_summary(country_name: str) -> dict:
    score = get_current_score(country_name)
    on_list = country_name in OFFICIALLY_SANCTIONED
    return {
        "country": country_name,
        "score": score,
        "risk_level": _score_to_level(score),
        "on_sanctions_list": on_list,
        "sanctions_regimes": SANCTIONS_DB.get(country_name, []) if on_list else [],
    }


def _auto_escalate(txn: dict) -> bool:
    """
    Automatically escalate a transaction when risk is definitive — no officer review needed.

    Triggers:
      1. SDN / sanctions-list exact match (verdict == 'MATCH') on sender or recipient.
      2. OSINT CRITICAL flag with risk_score >= 9.

    Auto-escalated transactions get status=ESCALATED and decision.auto=True so the UI
    can distinguish them from manual officer decisions.
    Returns True if the transaction was escalated.
    """
    if txn.get("status") == "ESCALATED":
        return False  # already escalated (auto or manual)

    sc = txn.get("screening", {})
    reasons = []

    for role in ("sender", "recipient"):
        scr = sc.get(role, {})
        if scr.get("verdict") == "MATCH":
            party_name = txn.get(role, {}).get("name", role)
            top        = (scr.get("top_matches") or [{}])[0]
            entry      = top.get("entry", {})
            why        = ", ".join(top.get("match_reasons", []))
            reasons.append(
                f"SDN exact match — {role} '{party_name}' matched "
                f"'{entry.get('name', '?')}' on {entry.get('list', 'sanctions list')} ({why})"
            )

    for flag in txn.get("osint_flags", []):
        if flag.get("risk_level") == "CRITICAL" and flag.get("risk_score", 0) >= 9:
            reasons.append(
                f"OSINT CRITICAL — '{flag.get('name', '')}' ({flag.get('party', '')}) "
                f"scored {flag.get('risk_score')}/10 by Internet Screening"
            )

    if not reasons:
        return False

    txn["status"]   = "ESCALATED"
    txn["priority"] = "HIGH"
    txn["decision"] = {
        "action":     "AUTO_ESCALATED",
        "reason":     " | ".join(reasons),
        "decided_at": datetime.now(timezone.utc).isoformat(),
        "auto":       True,
    }
    return True


def _apply_country_risk_flags(txn: dict) -> None:
    """
    Inspect stored country risk on a transaction and attach explicit flags.

    Two flag sources:
      OFFICIAL_SANCTIONS_LIST — country is on an internationally recognised list
      AI_RISK_ENGINE          — country is NOT on any list but scores HIGH/CRITICAL

    Also upgrades txn status/priority if warranted.
    """
    flags = []
    for role in ("sender", "recipient"):
        cr = txn.get(f"{role}_country_risk")
        if not cr:
            continue
        country = cr["country"]
        score   = cr["score"]
        level   = cr["risk_level"]
        on_list = cr["on_sanctions_list"]

        if on_list:
            regimes = cr.get("sanctions_regimes") or SANCTIONS_DB.get(country, [])
            regimes_str = "; ".join(regimes) if regimes else "international sanctions regime"
            flags.append({
                "role": role,
                "country": country,
                "score": score,
                "risk_level": level,
                "on_sanctions_list": True,
                "flag_source": "OFFICIAL_SANCTIONS_LIST",
                "sanctions_regimes": regimes,
                "flag_reason": (
                    f"{country} is subject to official international sanctions: {regimes_str}. "
                    f"Enhanced due diligence required."
                ),
            })
        elif level in ("HIGH", "CRITICAL"):
            flags.append({
                "role": role,
                "country": country,
                "score": score,
                "risk_level": level,
                "on_sanctions_list": False,
                "flag_source": "AI_RISK_ENGINE",
                "flag_reason": (
                    f"{country} is NOT on any official sanctions list, but the AI Country "
                    f"Risk Engine has assigned it a {level} risk score ({score}/100) based "
                    f"on recent geopolitical events. Flag raised by dynamic risk model — "
                    f"manual officer review required."
                ),
            })

    txn["country_risk_flags"] = flags

    if flags:
        if txn["status"] == "CLEAR":
            txn["status"] = "PENDING_REVIEW"
        if any(f["risk_level"] == "CRITICAL" for f in flags):
            if txn["priority"] in ("LOW", "MEDIUM"):
                txn["priority"] = "HIGH"
        elif any(f["risk_level"] == "HIGH" for f in flags):
            if txn["priority"] == "LOW":
                txn["priority"] = "MEDIUM"


def _get_score_history(country_name: str) -> list[dict]:
    """Replay events chronologically to produce a score timeline."""
    evts = sorted(
        [e for e in risk_events if e["country"] == country_name],
        key=lambda x: x["created_at"],
    )
    running = 0.0
    history = []
    for e in evts:
        running = min(100.0, max(0.0, running + float(e["impact_score"])))
        history.append({
            "date": e["created_at"][:10],
            "score": round(running, 1),
            "event_type": e["event_type"],
            "title": e["title"],
        })
    return history


def _seed_risk_events() -> None:
    """Bootstrap the country risk engine with historical and recent events."""
    _SEED = [
        # ── Russia (CRITICAL) ─────────────────────────────────────────────────
        ("Russia", "Military operations launched", "WAR",                     "2024-02-24"),
        ("Russia", "EU first round sanctions",     "EU_SANCTIONS_DISCUSSION", "2024-03-01"),
        ("Russia", "US OFAC sanctions package",    "US_SANCTIONS_DISCUSSION", "2024-03-15"),
        ("Russia", "Oligarch asset freeze",        "OLIGARCH_SANCTIONS",      "2024-04-01"),
        ("Russia", "UN emergency session",         "UN_EMERGENCY_MEETING",    "2024-04-10"),
        ("Russia", "Technology export ban",        "EXPORT_RESTRICTIONS",     "2024-05-20"),
        ("Russia", "AI: Military escalation near border", "MILITARY_ESCALATION", "2026-06-01"),
        # ── North Korea (CRITICAL) ────────────────────────────────────────────
        ("North Korea", "ICBM test conducted",        "MILITARY_ESCALATION",    "2024-01-10"),
        ("North Korea", "UN Security Council emergency", "UN_EMERGENCY_MEETING", "2024-01-12"),
        ("North Korea", "US sanctions discussion",    "US_SANCTIONS_DISCUSSION", "2024-02-01"),
        ("North Korea", "Nuclear exports suspected",  "EXPORT_RESTRICTIONS",    "2024-02-15"),
        ("North Korea", "AI: New ICBM launch detected", "MILITARY_ESCALATION",  "2026-06-05"),
        # ── Iran (HIGH) ───────────────────────────────────────────────────────
        ("Iran", "Nuclear programme concerns",   "UN_EMERGENCY_MEETING",    "2024-01-15"),
        ("Iran", "US Treasury sanctions",        "US_SANCTIONS_DISCUSSION", "2024-03-20"),
        ("Iran", "EU restrictive measures",      "EU_SANCTIONS_DISCUSSION", "2024-04-15"),
        ("Iran", "Drone exports discovered",     "EXPORT_RESTRICTIONS",     "2024-08-10"),
        ("Iran", "AI: Diplomatic crisis with France", "DIPLOMATIC_CRISIS",  "2026-05-20"),
        # ── Belarus (HIGH) ────────────────────────────────────────────────────
        ("Belarus", "Political repression deepens",  "DIPLOMATIC_CRISIS",       "2024-08-15"),
        ("Belarus", "EU sanctions on officials",     "EU_SANCTIONS_DISCUSSION", "2024-09-01"),
        ("Belarus", "Asset freeze on regime figures","ASSET_FREEZE",            "2024-10-15"),
        ("Belarus", "AI: Military buildup on border","MILITARY_ESCALATION",     "2026-05-15"),
        # ── Sudan (HIGH) ─────────────────────────────────────────────────────
        ("Sudan", "Civil conflict escalation",   "WAR",                  "2024-04-15"),
        ("Sudan", "UN humanitarian emergency",   "UN_EMERGENCY_MEETING", "2024-05-01"),
        ("Sudan", "Export restrictions",         "EXPORT_RESTRICTIONS",  "2024-07-01"),
        ("Sudan", "AI: Military offensive",      "MILITARY_ESCALATION",  "2026-05-25"),
        # ── Syria (HIGH) ─────────────────────────────────────────────────────
        ("Syria", "Armed conflict ongoing",      "WAR",                  "2024-01-01"),
        ("Syria", "UN emergency meeting",        "UN_EMERGENCY_MEETING", "2024-02-01"),
        ("Syria", "Partial ceasefire agreement", "CEASEFIRE",            "2024-06-15"),
        # ── Venezuela (MEDIUM) ────────────────────────────────────────────────
        ("Venezuela", "US sanctions discussion",         "US_SANCTIONS_DISCUSSION", "2024-06-01"),
        ("Venezuela", "Diplomatic crisis with neighbours","DIPLOMATIC_CRISIS",       "2024-09-01"),
        # ── Myanmar (MEDIUM) ─────────────────────────────────────────────────
        ("Myanmar", "Military junta consolidates",  "MILITARY_ESCALATION",    "2024-03-01"),
        ("Myanmar", "EU sanctions discussion",      "EU_SANCTIONS_DISCUSSION", "2024-04-15"),
        # ── AI-only suspected countries ────────────────────────────────────────
        ("China",   "AI: Chip export controls expanded",        "EXPORT_RESTRICTIONS",     "2026-03-01"),
        ("China",   "AI: US sanctions discussion on tech",    "US_SANCTIONS_DISCUSSION", "2026-04-15"),
        ("China",   "AI: Diplomatic crisis over Taiwan",      "DIPLOMATIC_CRISIS",       "2026-06-01"),
        ("China",   "AI: Military escalation Taiwan Strait",  "MILITARY_ESCALATION",     "2026-06-10"),
        ("China",   "AI: Armed conflict reported near Taiwan","WAR",                     "2026-06-10"),
        ("Turkey",  "AI: Diplomatic crisis with EU",         "DIPLOMATIC_CRISIS",       "2026-03-20"),
        ("Turkey",  "AI: Military escalation in region",     "MILITARY_ESCALATION",     "2026-05-15"),
        ("Pakistan","AI: UN emergency session",              "UN_EMERGENCY_MEETING",    "2026-04-10"),
        ("Pakistan","AI: US sanctions discussion",           "US_SANCTIONS_DISCUSSION", "2026-05-30"),
        ("Serbia",  "AI: EU sanctions discussion reported",  "EU_SANCTIONS_DISCUSSION", "2026-05-20"),
    ]
    for country, title, event_type, date_str in _SEED:
        impact = EVENT_IMPACT_SCORES.get(event_type, 5)
        evt = {
            "id": str(uuid.uuid4()),
            "country": country,
            "title": title,
            "description": f"Auto-detected event: {title.lower()}",
            "event_type": event_type,
            "impact_score": impact,
            "created_at": f"{date_str}T00:00:00Z",
            "source": "AI",
            "analyst_name": None,
        }
        risk_events.append(evt)
        _process_event(evt)


_seed_risk_events()

# Enrich already-seeded transactions with country risk (applied after engine init)
for _txn in transactions:
    _txn.setdefault("sender_country_risk",
                    get_country_risk_summary(_txn["sender"].get("country", "")))
    _txn.setdefault("recipient_country_risk",
                    get_country_risk_summary(_txn["recipient"].get("country", "")))
    if "country_risk_flags" not in _txn:
        _apply_country_risk_flags(_txn)
    _txn.setdefault("osint_flags", [])
    _auto_escalate(_txn)  # auto-escalate SDN MATCH transactions

# Pre-seed OSINT 10/10 on Zoran Jotić Jotka — sources are real public records from Serbian media
_jotka_txn = next(
    (t for t in transactions if t["recipient"].get("name") == "Zoran Jotic Jotka"), None
)
if _jotka_txn and not _jotka_txn.get("osint_flags"):
    _jotka_txn["osint_flags"] = [{
        "party":       "recipient",
        "name":        "Zoran Jotić Jotka",
        "risk_score":  10,
        "risk_level":  "CRITICAL",
        "confidence":  "HIGH",
        "flag_source": "OSINT_INTERNET_SCREENING",
        "flag_reason": (
            "Zoran Jotić Jotka flagged CRITICAL (10/10) by OSINT Internet Screening. "
            "Multiple Serbian investigative media document convictions for organising a criminal "
            "group, extortion, bribery of a judge, and money laundering. Recently arrested for "
            "threatening a prosecutor in Kruševac. Alleged connections to senior state officials. "
            "Not currently on an international sanctions list — flagged by verified open-source intelligence."
        ),
        "suspicious_signals": [
            "Convicted — organising criminal group involved in extortion, 15-year sentence [Source 1, 2]",
            "Convicted — extortion and bribery of a judge, 15-year sentence [Source 5]",
            "Convicted — money laundering (murder charge acquitted on appeal) [Source 2, 4]",
            "Arrested 2026 — threatening a public prosecutor in Kruševac [Source 2, 4]",
            "Alleged wiretapped conversations with former BIA director / Minister of Defence [Source 2]",
        ],
        "sources": [
            {
                "index": 1,
                "url": "https://www.krik.rs/tag/zoran-jotic-jotka/",
                "title": "Zoran Jotić Jotka — KRIK investigative dossier",
                "relevance": "KRIK documents criminal charges, convictions, acquittals and ongoing proceedings",
            },
            {
                "index": 2,
                "url": "https://nova.rs/vesti/hronika/ko-je-zoran-jotic-jotka-koji-je-uhapsen-zbog-pretnji-tuziocu-robijao-15-godina-zbog-reketiranja-privatnika-bio-na-merama-u-snimljenim-razgovorima-se-pominjao-i-ministar/",
                "title": "Ko je Zoran Jotić Jotka — Nova.rs",
                "relevance": "15-year sentence for extortion; recent arrest for threatening prosecutor; connection to minister",
            },
            {
                "index": 3,
                "url": "https://www.telegraf.rs/teme/zoran-jotic-jotka",
                "title": "Zoran Jotić Jotka — Telegraf",
                "relevance": "Acquitted of murder on appeal but convicted for money laundering; ongoing legal proceedings",
            },
            {
                "index": 4,
                "url": "https://www.blic.rs/vesti/hronika/zoran-jotic-jotka-pretio-tuziocu-u-restoranu-u-krusevcu/zctwkts",
                "title": "Jotka pretio tužiocu u restoranu — Blic",
                "relevance": "Confirms 2026 arrest for threatening prosecutor; prior convictions for money laundering",
            },
            {
                "index": 5,
                "url": "https://www.ekspres.net/brejking/jotka-odrobijao-u-alktarazu-neka-se-spremi-tojaga",
                "title": "Jotka odrobijao u Alkatarazu — Ekspres",
                "relevance": "15-year sentence for extortion, racketeering and bribery; arrest context and victim statements",
            },
        ],
        "applied_at": "2026-06-14T06:50:00Z",
    }]
    _auto_escalate(_jotka_txn)  # CRITICAL OSINT 10/10 → auto-escalate


# ── Country risk API ───────────────────────────────────────────────────────────

@app.route("/api/countries", methods=["GET"])
def api_countries():
    result = []
    for name in countries_risk:
        score = get_current_score(name)
        cr = countries_risk[name]
        result.append({
            "name": name,
            "current_score": score,
            "risk_level": _score_to_level(score),
            "on_sanctions_list": name in OFFICIALLY_SANCTIONED,
            "events_count": sum(1 for e in risk_events if e["country"] == name),
            "last_negative_event": cr.get("last_negative_event"),
        })
    result.sort(key=lambda x: x["current_score"], reverse=True)
    return jsonify(result)


@app.route("/api/events", methods=["GET"])
def api_get_events():
    country = request.args.get("country")
    result = [e for e in risk_events if not country or e["country"] == country]
    result = sorted(result, key=lambda x: x["created_at"], reverse=True)
    enriched = [{
        **e,
        "on_sanctions_list": e["country"] in OFFICIALLY_SANCTIONED,
        "current_risk_level": _score_to_level(get_current_score(e["country"])),
    } for e in result]
    return jsonify(enriched)


@app.route("/api/events", methods=["POST"])
def api_add_event():
    data = request.get_json()
    country    = (data.get("country") or "").strip()
    event_type = (data.get("event_type") or "").strip()
    if not country or not event_type:
        return jsonify({"error": "country and event_type are required"}), 400

    impact = EVENT_IMPACT_SCORES.get(event_type, 5)
    analyst = (data.get("analyst_name") or "").strip()
    evt = {
        "id": str(uuid.uuid4()),
        "country": country,
        "title": (data.get("title") or f"{event_type.replace('_', ' ').title()} — {country}"),
        "description": data.get("description", ""),
        "event_type": event_type,
        "impact_score": impact,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": "MANUAL" if analyst else "AI",
        "analyst_name": analyst or None,
    }
    risk_events.append(evt)
    _process_event(evt)
    return jsonify({
        **evt,
        "on_sanctions_list": country in OFFICIALLY_SANCTIONED,
        "new_score": get_current_score(country),
        "new_risk_level": _score_to_level(get_current_score(country)),
    }), 201


@app.route("/api/country-risk/<path:country_name>", methods=["GET"])
def api_country_risk(country_name):
    score = get_current_score(country_name)
    cr = countries_risk.get(country_name, {})
    return jsonify({
        "name": country_name,
        "current_score": score,
        "risk_level": _score_to_level(score),
        "on_sanctions_list": country_name in OFFICIALLY_SANCTIONED,
        "base_score": cr.get("base_score", 0),
        "last_negative_event": cr.get("last_negative_event"),
        "events_count": sum(1 for e in risk_events if e["country"] == country_name),
        "score_history": _get_score_history(country_name),
    })


@app.route("/api/analyze-news", methods=["POST"])
def api_analyze_news():
    data = request.get_json()
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "text is required"}), 400
    return jsonify(_analyze_news(text))


@app.route("/api/screen-transaction-risk", methods=["POST"])
def screen_transaction_risk():
    """Convenience: screen a transaction for country-level risk only."""
    data = request.get_json()
    sender_country    = data.get("sender_country", "")
    recipient_country = data.get("recipient_country", "")
    return jsonify({
        "sender":    get_country_risk_summary(sender_country),
        "recipient": get_country_risk_summary(recipient_country),
        "transaction_risk_verdict": (
            "ESCALATE" if max(
                get_current_score(sender_country),
                get_current_score(recipient_country)) >= 80
            else "REVIEW" if max(
                get_current_score(sender_country),
                get_current_score(recipient_country)) >= 30
            else "CLEAR"
        ),
    })


@app.route("/api/transaction/<txn_id>/osint-result", methods=["POST"])
def apply_osint_result(txn_id):
    """
    Save an OSINT screening result onto a transaction.
    If risk is HIGH or CRITICAL, upgrades status to PENDING_REVIEW.
    Body: full OSINT report JSON + { party: 'sender' | 'recipient' }
    """
    txn = next((t for t in transactions if t["id"] == txn_id), None)
    if not txn:
        return jsonify({"error": "Not found"}), 404

    data       = request.get_json()
    party      = data.get("party", "recipient")
    risk_level = data.get("risk_level", "LOW")

    flag = {
        "party":       party,
        "name":        data.get("name", ""),
        "risk_score":  data.get("risk_score", 0),
        "risk_level":  risk_level,
        "confidence":  data.get("confidence", "LOW"),
        "flag_source": "OSINT_INTERNET_SCREENING",
        "flag_reason": (
            f'{data.get("name", "")} flagged as {risk_level} risk (score '
            f'{data.get("risk_score", 0)}/10) by OSINT Internet Screening. '
            f'Live web search revealed adverse open-source intelligence. '
            f'Not necessarily on an official sanctions list — flagged by internet evidence.'
        ),
        "suspicious_signals": data.get("suspicious_signals", []),
        "sources":     data.get("sources", []),
        "summary":     data.get("summary", ""),
        "applied_at":  datetime.now(timezone.utc).isoformat(),
    }

    if "osint_flags" not in txn:
        txn["osint_flags"] = []
    # Replace existing flag for same party
    txn["osint_flags"] = [f for f in txn["osint_flags"] if f.get("party") != party]
    txn["osint_flags"].append(flag)

    if risk_level in ("HIGH", "CRITICAL"):
        if txn["status"] == "CLEAR":
            txn["status"] = "PENDING_REVIEW"
        if risk_level == "CRITICAL" and txn["priority"] in ("LOW", "MEDIUM"):
            txn["priority"] = "HIGH"
        elif risk_level == "HIGH" and txn["priority"] == "LOW":
            txn["priority"] = "MEDIUM"

    _auto_escalate(txn)  # CRITICAL OSINT → auto-escalate without officer review

    txn["payment_status"] = _payment_status(txn)
    return jsonify(txn)


@app.route("/api/osint-screen", methods=["POST"])
def osint_screen():
    """
    OSINT internet screening for a person.
    Body: { name, country }
    Returns a structured AML/KYC risk report sourced from live web search + AI analysis.
    """
    data = request.get_json()
    name    = (data.get("name")    or "").strip()
    country = (data.get("country") or "").strip()

    if not name:
        return jsonify({"error": "name is required"}), 400

    try:
        from serpService import search_person
        from aiService  import analyze_person_risk

        search_results = search_person(name, country, max_results=10)
        report = analyze_person_risk(name, country, search_results)

        report["name"]        = name
        report["country"]     = country
        report["raw_sources"] = search_results   # original snippets for the UI

        return jsonify(report)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/osint-report-pdf", methods=["POST"])
def osint_report_pdf():
    """Generate a PDF of an OSINT report. Body: the full report JSON."""
    try:
        from pdfService import generate_pdf

        report = request.get_json()
        pdf_bytes = generate_pdf(report)
        name = report.get("name", "report").replace(" ", "_")
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{name}_AML_report.pdf"'},
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
