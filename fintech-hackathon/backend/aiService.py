"""
aiService.py — AI-powered OSINT risk analysis for persons.

Primary  : Perplexity Sonar API (web search + LLM).
Fallback : Conservative rule-based analysis of SerpAPI snippets.

Key design principle: the fallback defaults to LOW risk.
A score rises ONLY when a snippet explicitly links THIS person's name
to criminal conviction, arrest, or an official sanctions list.
Appearing in a news article about crime as a witness, lawyer, or
journalist is NOT enough to raise the score.
"""
import json
import re
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


_MODEL     = 'sonar'

# ── Keyword tiers (ordered by severity) ───────────────────────────────────────
# Tier 1 — definitive criminal action directly about the subject
# Includes English + Serbian/BCS equivalents
_TIER1 = [
    # English
    'was convicted', 'has been convicted', 'convicted of', 'found guilty',
    'pleaded guilty', 'sentenced to', 'prison sentence', 'imprisoned',
    'was arrested', 'has been arrested', 'arrested for',
    'indicted for', 'charged with', 'faces charges',
    'on the sanctions list', 'designated by ofac', 'listed on sdn',
    'money laundering conviction', 'fraud conviction',
    # Serbian/BCS — conviction & sentencing
    'osuđen na', 'osuđen je', 'osuđen samo', 'osuđen za',
    'osuđena na', 'osuđena je', 'osuđen',
    'proglašen krivim', 'proglašena krivom',
    'odslužio zatvor', 'odslužio kaznu', 'izašao iz zatvora', 'izlazak iz zatvora',
    'kazna zatvora', 'zatvorska kazna', 'robija',
    'godina zatvora', 'meseci zatvora',
    # Serbian/BCS — arrest & indictment
    'uhapšen zbog', 'uhapšen je', 'uhapšena je', 'priveden',
    'optužen za', 'optužnica', 'podignuta optužnica',
    'pritvorjen', 'određen pritvor', 'zadržan u pritvoru',
]
# Tier 2 — strong indicators but need corroboration
_TIER2 = [
    # English
    'criminal conviction', 'criminal record', 'criminal charges',
    'under investigation for', 'suspected of', 'accused of',
    'linked to organised crime', 'associated with criminal',
    'money laundering', 'bribery', 'corruption charges',
    'drug trafficking', 'arms trafficking', 'tax evasion',
    'extortion', 'racketeering',
    # Serbian/BCS — financial crime
    'pranje novca', 'pranje para',
    'iznuda', 'iznuđivanje', 'reketiranje', 'reket',
    'podmićivanje', 'mito', 'korupcija',
    'krijumčarenje', 'švercovanje',
    'utaja poreza', 'poreska utaja',
    # Serbian/BCS — organised crime
    'kriminalne grupe', 'kriminalna organizacija', 'kriminalna banda',
    'organizovani kriminal', 'organizovanje kriminalne',
    'kriminalac', 'kriminalci',
    # Serbian/BCS — investigation & detention
    'istraga', 'pod istragom', 'krivična prijava', 'krivična istraga',
    'pritvor', 'istražni zatvor',
]
# Tier 3 — weaker signals, only meaningful in combination
_TIER3 = [
    # English
    'fraud', 'embezzlement', 'financial crime', 'illegal',
    'court case', 'legal proceedings', 'lawsuit', 'trial',
    'sanction', 'watchlist', 'blacklist',
    # Serbian/BCS
    'prevara', 'pronevera',
    'sud', 'suđenje', 'sudski postupak', 'tužba', 'tužilaštvo',
    'sankcija', 'crna lista',
    'osumnjičen', 'osumnjičena',
]


def _name_in_text(name: str, text: str) -> bool:
    """Return True if at least one significant part of the name appears in text."""
    parts = [p.lower() for p in name.split() if len(p) >= 3]
    return any(p in text for p in parts)


def _rule_based(name: str, country: str, results: list) -> dict:
    """
    Conservative fallback. Defaults to LOW (score 1).
    Score rises only when multiple snippets explicitly link THIS person's
    name to criminal or sanctions-related content.
    """
    t1_hits, t2_hits, t3_hits = [], [], []

    for r in results:
        text = (r.get('snippet', '') + ' ' + r.get('title', '')).lower()

        # Only consider results that actually mention the person
        if not _name_in_text(name, text):
            continue

        found_t1 = [kw for kw in _TIER1 if kw in text]
        found_t2 = [kw for kw in _TIER2 if kw in text]
        found_t3 = [kw for kw in _TIER3 if kw in text]

        if found_t1:
            t1_hits.append({'result': r, 'keywords': found_t1})
        elif found_t2:
            t2_hits.append({'result': r, 'keywords': found_t2})
        elif found_t3:
            t3_hits.append({'result': r, 'keywords': found_t3})

    # Conservative scoring table
    # Only tier-1 evidence (direct conviction/arrest language) drives a real score
    if len(t1_hits) >= 3:
        score, level = 9, 'CRITICAL'
    elif len(t1_hits) == 2:
        score, level = 8, 'HIGH'
    elif len(t1_hits) == 1 and len(t2_hits) >= 1:
        score, level = 7, 'HIGH'
    elif len(t1_hits) == 1:
        score, level = 5, 'MEDIUM'
    elif len(t2_hits) >= 3:
        score, level = 5, 'MEDIUM'
    elif len(t2_hits) >= 1:
        score, level = 3, 'MEDIUM'
    elif len(t3_hits) >= 2:
        score, level = 2, 'LOW'
    else:
        score, level = 1, 'LOW'

    confidence = 'HIGH' if len(t1_hits) >= 2 else ('MEDIUM' if (t1_hits or t2_hits) else 'LOW')

    all_flagged = t1_hits + t2_hits
    signals = []
    if t1_hits:
        for h in t1_hits[:3]:
            signals.append(
                f'{h["result"]["title"]} — keywords: {", ".join(h["keywords"][:3])}'
            )
    if t2_hits and len(signals) < 4:
        for h in t2_hits[:2]:
            signals.append(
                f'{h["result"]["title"]} — keywords: {", ".join(h["keywords"][:2])}'
            )

    if level == 'LOW' and not signals:
        summary = (
            f'No definitive adverse information found for {name} ({country}) in {len(results)} '
            f'web sources. The person does not appear to be linked to any known criminal activity, '
            f'sanctions list, or formal legal proceedings based on available open-source data.'
        )
    else:
        summary = (
            f'OSINT scan for {name} ({country}) found {len(t1_hits)} direct criminal indicator(s) '
            f'and {len(t2_hits)} secondary indicator(s) across {len(results)} web sources. '
            f'See findings below for details.'
        )

    def build_findings(hits, label):
        return [
            f'{h["result"]["title"]}: {h["result"]["snippet"][:120]}… '
            f'[matched: {", ".join(h["keywords"][:2])}]'
            for h in hits[:4]
        ] or [f'Checked — no {label} indicators found for this individual']

    sources = [
        {
            'index':      h['result']['index'],
            'url':        h['result']['url'],
            'title':      h['result']['title'],
            'relevance':  f'Contains: {", ".join(h["keywords"][:3])}',
        }
        for h in (all_flagged + t3_hits)[:7]
    ]
    if not sources:
        sources = [
            {
                'index':   r['index'],
                'url':     r['url'],
                'title':   r['title'],
                'relevance': 'Returned by Google — no adverse keywords matched',
            }
            for r in results[:5]
        ]

    return {
        'risk_score': score,
        'risk_level': level,
        'confidence': confidence,
        'summary':    summary,
        'scope': {
            'negative_news':          'FLAG'             if t1_hits or t2_hits else 'CLEAR',
            'sanctions_or_pep':       'FLAG'             if any('sanction' in k or 'ofac' in k or 'sdn' in k
                                                               for h in t1_hits + t2_hits
                                                               for k in h['keywords'])
                                      else 'INSUFFICIENT_DATA',
            'business_ownership':     'INSUFFICIENT_DATA',
            'legal_issues':           'FLAG'             if t1_hits else ('INSUFFICIENT_DATA' if not t2_hits else 'FLAG'),
            'lifestyle_social_media': 'INSUFFICIENT_DATA',
            'identity_consistency':   'CLEAR'            if results else 'INSUFFICIENT_DATA',
        },
        'findings': {
            'negative_news':          build_findings(t1_hits + t2_hits, 'crime'),
            'sanctions_or_pep':       ['Checked — keyword scan, no structured list match'],
            'business_ownership':     ['Checked — not analysed in keyword fallback'],
            'legal_issues':           build_findings(t1_hits, 'conviction/arrest'),
            'lifestyle_social_media': ['Checked — not analysed in keyword fallback'],
            'identity_consistency':   [f'Subject identified as {name} from {country}'] if results else [],
        },
        'suspicious_signals':  signals,
        'recommended_action': (
            'Escalate for enhanced due diligence' if level in ('CRITICAL', 'HIGH') else
            'Enhanced monitoring recommended'     if level == 'MEDIUM' else
            'No action required — no adverse findings'
        ),
        'sources':             sources,
        '_analysis_method':    'rule_based_fallback',
    }


def _build_prompt(name: str, country: str, results: list) -> str:
    context = '\n\n'.join(
        f'[Source {r["index"]}] ({r["query_type"].upper()}) {r["title"]}\n'
        f'URL: {r["url"]}\n{r["snippet"]}'
        for r in results
    )
    return f"""You are a senior AML/KYC compliance analyst. Assess the OSINT findings below.
Sources may be in English, Serbian, Bosnian, or Croatian — read and evaluate them all equally.
Key Serbian terms: osuđen/osuđena = convicted/sentenced, uhapšen = arrested, pranje novca = money laundering,
kriminalna grupa = criminal group, iznuda = extortion, mito/korupcija = bribery/corruption, zatvora = prison.

Subject: {name} | Location: {country}

IMPORTANT SCORING RULES:
- Default score is 1 (LOW). Do NOT raise it without clear evidence.
- Score 1-2: Person appears only in professional, business, or neutral contexts.
- Score 3-4: Unconfirmed allegations, minor legal disputes, or ambiguous references.
- Score 5-6: Multiple credible sources suggest involvement in financial crime or legal issues.
- Score 7-8: Direct evidence of criminal charges, arrest, or formal investigation.
- Score 9-10: Confirmed conviction, prison sentence, or official sanctions list entry.
- A person appearing in a news article as a witness, lawyer, journalist, or official is NOT a flag.
- Only raise the score if the source text directly links THIS person to criminal activity.

Web search results:
{context}

Return ONLY this JSON (no markdown, no explanation):
{{
  "risk_score": <1-10>,
  "risk_level": "<LOW|MEDIUM|HIGH|CRITICAL>",
  "confidence": "<LOW|MEDIUM|HIGH>",
  "summary": "<2-3 factual sentences. If no adverse info: state that clearly.>",
  "scope": {{
    "negative_news":          "<FLAG|CLEAR|INSUFFICIENT_DATA>",
    "sanctions_or_pep":       "<FLAG|CLEAR|INSUFFICIENT_DATA>",
    "business_ownership":     "<FLAG|CLEAR|INSUFFICIENT_DATA>",
    "legal_issues":           "<FLAG|CLEAR|INSUFFICIENT_DATA>",
    "lifestyle_social_media": "<FLAG|CLEAR|INSUFFICIENT_DATA>",
    "identity_consistency":   "<FLAG|CLEAR|INSUFFICIENT_DATA>"
  }},
  "findings": {{
    "negative_news":          ["<specific finding with [Source N] — or 'Nothing found'>"],
    "sanctions_or_pep":       ["<specific finding — or 'Checked, nothing found'>"],
    "business_ownership":     ["<finding — or 'Checked, nothing found'>"],
    "legal_issues":           ["<finding with [Source N] — or 'Nothing found'>"],
    "lifestyle_social_media": ["<finding — or 'Checked, nothing found'>"],
    "identity_consistency":   ["<finding with [Source N]>"]
  }},
  "suspicious_signals": ["<only list if genuinely suspicious — leave empty array [] if nothing found>"],
  "recommended_action": "<No action required|Standard monitoring|Enhanced monitoring|Escalate for enhanced due diligence>",
  "sources": [{{"index": <N>, "url": "<url>", "title": "<title>", "relevance": "<one sentence>"}}]
}}"""


def analyze_person_risk(name: str, country: str, search_results: list) -> dict:
    """Try Perplexity Sonar; fall back to conservative keyword analysis."""
    if not search_results:
        return {
            'risk_score': 1, 'risk_level': 'LOW', 'confidence': 'LOW',
            'summary': f'No web search results found for {name} ({country}).',
            'scope': {k: 'INSUFFICIENT_DATA' for k in [
                'negative_news', 'sanctions_or_pep', 'business_ownership',
                'legal_issues', 'lifestyle_social_media', 'identity_consistency']},
            'findings': {}, 'suspicious_signals': [],
            'recommended_action': 'No action required — no data found',
            'sources': [], '_analysis_method': 'no_results',
        }

    try:
        prompt = _build_prompt(name, country, search_results)
        resp = requests.post(
            _AI_URL,
            headers={'Authorization': f'Bearer {AI_API_KEY}', 'Content-Type': 'application/json'},
            json={'model': _MODEL, 'messages': [{'role': 'user', 'content': prompt}],
                  'temperature': 0.1, 'max_tokens': 2000},
            timeout=35,
            verify=False,
        )
        resp.raise_for_status()
        content = resp.json()['choices'][0]['message']['content'].strip()
        content = re.sub(r'^```[a-z]*\n?', '', content)
        content = re.sub(r'\n?```$', '', content).strip()
        result  = json.loads(content)
        result['_analysis_method'] = 'ai'
        return result

    except Exception:
        return _rule_based(name, country, search_results)
