"""
serpService.py — OSINT web search via SerpAPI (Google).

Two separate queries per person:
  1. Neutral biographical search — who is this person?
  2. Adversity search — is there any criminal / sanctions record?

Keeping them separate prevents query bias (including crime terms in the
main query guarantees crime terms appear in snippets, inflating every score).
"""
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)




def _google(query: str, num: int = 8) -> list[dict]:
    params = {
        'engine':  'google',
        'q':       query,
        'api_key': SERP_API_KEY,
        'num':     num,
        'hl':      'en',
        'safe':    'off',
    }
    resp = requests.get(_BASE_URL, params=params, timeout=15, verify=False)
    resp.raise_for_status()
    return resp.json().get('organic_results', [])


def search_person(name: str, country: str, max_results: int = 10) -> list[dict]:
    """
    Return up to max_results results, deduplicated by URL.

    Runs two queries:
      - neutral:    "{name}" {country}
      - adversity:  "{name}" convicted OR arrested OR fraud OR sanctioned

    Each result carries a 'query_type' field ('neutral' | 'adversity').
    """
    neutral_raw   = _google(f'"{name}" {country}',                                    num=6)
    adversity_raw = _google(f'"{name}" convicted OR arrested OR fraud OR sanctioned', num=6)

    seen_urls = set()
    results   = []
    index     = 1

    for query_type, raw_list in [('neutral', neutral_raw), ('adversity', adversity_raw)]:
        for item in raw_list:
            url = item.get('link', '')
            if url in seen_urls:
                continue
            seen_urls.add(url)
            results.append({
                'index':      index,
                'title':      item.get('title', ''),
                'url':        url,
                'snippet':    item.get('snippet', ''),
                'source':     item.get('source', ''),
                'date':       item.get('date', ''),
                'query_type': query_type,
            })
            index += 1
            if len(results) >= max_results:
                return results

    return results
