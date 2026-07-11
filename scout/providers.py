#!/usr/bin/env python
"""
SCOUT — DATA PROVIDERS.  Everything the scout currently guesses at.

Three things it needs and cannot get for free:

  serp(keyword, location)  -> page-one results + SERP features
  volume(keyword, loc)     -> monthly searches + CPC
  authority(domain)        -> HOW STRONG is this competitor, really?

That last one is the important one. Right now classify() calls
"infinityroofing.com/wi/service-areas/waukesha/windows" BEATABLE purely from the URL
SHAPE -- but Infinity Exteriors is a real, established company. A thin PAGE on a
STRONG DOMAIN is nothing like a thin page on sturtevant-wi.peoplesplumbinghouston.com.
The model has been conflating the two, and it is guessing on exactly the slots that
decide whether a market is winnable.

DESIGN
------
* PLUGGABLE. DataForSEO today; SerpAPI or anything else tomorrow. No lock-in --
  we just watched what a single-vendor dependency costs.
* CACHED, aggressively. A SERP costs real money. Fetch once, keep forever, and
  never pay twice for the same question.
* WORKS WITHOUT A KEY. The `fixture` provider reads scout/fixtures/, so everything
  downstream is testable today and swaps to live data by changing one env var.

    SCOUT_PROVIDER=dataforseo   DATAFORSEO_LOGIN=... DATAFORSEO_PASSWORD=...
    SCOUT_PROVIDER=fixture      (default -- no key needed)
"""
import base64, hashlib, json, os, sys, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")


# --------------------------------------------------------------------- cache
def _cache_get(kind, key):
    p = os.path.join(CACHE, kind, hashlib.sha1(key.encode()).hexdigest() + ".json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    return None


def _cache_put(kind, key, val):
    d = os.path.join(CACHE, kind)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, hashlib.sha1(key.encode()).hexdigest() + ".json")
    json.dump({"key": key, "at": int(time.time()), "data": val},
              open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return val


# --------------------------------------------------------------------- DataForSEO
class DataForSEO:
    BASE = "https://api.dataforseo.com/v3"

    def __init__(self):
        u, p = os.environ.get("DATAFORSEO_LOGIN"), os.environ.get("DATAFORSEO_PASSWORD")
        if not u or not p:
            raise RuntimeError("DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD not set")
        self.auth = base64.b64encode(f"{u}:{p}".encode()).decode()

    def _post(self, path, payload):
        req = urllib.request.Request(
            self.BASE + path, method="POST",
            data=json.dumps([payload]).encode(),
            headers={"Authorization": "Basic " + self.auth,
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=90) as r:
            body = json.loads(r.read().decode())
        tasks = body.get("tasks") or []
        if not tasks or tasks[0].get("status_code") != 20000:
            raise RuntimeError(f"DataForSEO error: {body.get('status_message')} / "
                               f"{tasks[0].get('status_message') if tasks else '-'}")
        return (tasks[0].get("result") or [{}])[0]

    # ---- page-one organic + the SERP furniture that eats our clicks ----
    def serp(self, keyword, location):
        ck = f"serp:{keyword}:{location}"
        hit = _cache_get("serp", ck)
        if hit:
            return hit["data"]
        res = self._post("/serp/google/organic/live/advanced",
                         {"keyword": keyword, "location_name": location,
                          "language_code": "en", "depth": 20, "device": "desktop"})
        items = res.get("items") or []
        organic, features = [], {"mapPack": False, "aiOverview": False, "ads": 0}
        for it in items:
            t = it.get("type")
            if t == "organic" and len(organic) < 10:
                organic.append({"url": it.get("url", ""), "title": it.get("title", "")})
            elif t == "local_pack":
                features["mapPack"] = True
            elif t in ("ai_overview", "generative_answers"):
                features["aiOverview"] = True
            elif t in ("paid", "ads"):
                features["ads"] += 1
        return _cache_put("serp", ck, {"keyword": keyword, "results": organic,
                                       "features": features})["data"]

    # ---- monthly searches + CPC (CPC is the value proxy the volume tool can't see) ----
    def volume(self, keywords, location):
        ck = f"vol:{','.join(sorted(keywords))}:{location}"
        hit = _cache_get("volume", ck)
        if hit:
            return hit["data"]
        res = self._post("/keywords_data/google_ads/search_volume/live",
                         {"keywords": keywords, "location_name": location,
                          "language_code": "en"})
        out = {}
        for it in (res.get("items") or []):
            out[it.get("keyword")] = {"volume": it.get("search_volume") or 0,
                                      "cpc": it.get("cpc") or 0.0,
                                      "competition": it.get("competition")}
        return _cache_put("volume", ck, out)["data"]

    # ---- THE ONE THAT MATTERS: how strong is this competitor, really? ----
    def authority(self, domain):
        ck = f"auth:{domain}"
        hit = _cache_get("authority", ck)
        if hit:
            return hit["data"]
        res = self._post("/backlinks/summary/live",
                         {"target": domain, "internal_list_limit": 1,
                          "include_subdomains": True})
        a = {"domain": domain,
             "rank": res.get("rank") or 0,                       # 0-1000, DataForSEO's DR
             "referringDomains": res.get("referring_domains") or 0,
             "backlinks": res.get("backlinks") or 0,
             "firstSeen": res.get("first_seen")}
        return _cache_put("authority", ck, a)["data"]


# --------------------------------------------------------------------- fixtures
class Fixture:
    """No key needed. Reads scout/fixtures/. Everything downstream stays testable."""

    def serp(self, keyword, location):
        for f in os.listdir(os.path.join(HERE, "fixtures")):
            if not f.endswith(".json"):
                continue
            d = json.load(open(os.path.join(HERE, "fixtures", f), encoding="utf-8"))
            s = d.get("serp", d)
            if isinstance(s, dict) and s.get("keyword", "").lower() == keyword.lower():
                return s
        raise RuntimeError(f"no fixture SERP for '{keyword}' "
                           f"(set SCOUT_PROVIDER=dataforseo for live data)")

    def volume(self, keywords, location):
        return {k: {"volume": 0, "cpc": 0.0, "competition": None} for k in keywords}

    def authority(self, domain):
        # Honest: with no data we return UNKNOWN, and unknown FAILS CLOSED downstream
        # (counted as half a slot, never as a free win).
        return {"domain": domain, "rank": None, "referringDomains": None,
                "backlinks": None, "firstSeen": None}


def provider():
    name = os.environ.get("SCOUT_PROVIDER", "fixture").lower()
    if name == "dataforseo":
        return DataForSEO()
    return Fixture()


# --------------------------------------------------------------------- authority tiers
# The fix for the thin-page/strong-domain conflation.
#   A templated city page on a domain with 800 referring domains is NOT beatable by a
#   brand-new site with zero. A templated city page on a junk subdomain IS.
#   Same page shape. Completely different fight.
def authority_tier(a):
    if not a or a.get("rank") is None:
        return "UNKNOWN"                     # fails closed: half a slot, never a free win
    rank, rd = a.get("rank") or 0, a.get("referringDomains") or 0
    if rank >= 300 or rd >= 1000: return "STRONG"    # we do not displace this
    if rank >= 120 or rd >= 150:  return "MEDIUM"    # a real fight
    return "WEAK"                                     # this is who we beat


if __name__ == "__main__":
    p = provider()
    print(f"provider: {type(p).__name__}")
    if len(sys.argv) > 2 and sys.argv[1] == "authority":
        a = p.authority(sys.argv[2])
        print(json.dumps(a, indent=2))
        print("tier:", authority_tier(a))
    elif len(sys.argv) > 2 and sys.argv[1] == "serp":
        print(json.dumps(p.serp(sys.argv[2], "United States"), indent=2)[:800])
    else:
        print(__doc__)
