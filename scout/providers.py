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
    """Returns the WRAPPER, matching _cache_get, so callers can uniformly do ["data"].
    (It used to return the bare value while every caller indexed ["data"] -- so a fresh
    fetch raised KeyError AFTER the API had already been billed. We paid for two SERPs
    and threw them on the floor. The file was written, at least, so the retry is free.)"""
    d = os.path.join(CACHE, kind)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, hashlib.sha1(key.encode()).hexdigest() + ".json")
    rec = {"key": key, "at": int(time.time()), "data": val}
    json.dump(rec, open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return rec


# --------------------------------------------------------------------- spend guard
class BudgetExceeded(RuntimeError):
    pass


class Budget:
    """
    A HARD CEILING ON REAL MONEY.

    The scout is DESIGNED to fan out over hundreds of markets, and every SERP is a
    charge against a real balance. A bug in a loop is not an inconvenience here -- it is
    an empty account. So the spend cap is not advisory: past the cap, calls RAISE.

    Actual rate card pulled from the live account (2026-07-11):
        SERP live/advanced   $0.002   per request
        SERP task_post       $0.0006  per request  (queued; task_get is free)
        backlinks summary    $0.024   per request  <- 1,500 domains = $36. Use OPR (free).
        search_volume        $0.09    per request  (batched, many keywords at once)
    """
    def __init__(self, cap=None):
        policy_cap = 0.50
        try:
            sys.path.insert(0, os.path.dirname(HERE))
            import factory_policy
            policy_cap = factory_policy.load_policy()["capitalization"]["scoutSpendCapUsd"]
        except Exception:
            pass
        self.cap = float(os.environ.get("SCOUT_SPEND_CAP", cap if cap is not None else policy_cap))
        self.spent = 0.0
        self.calls = 0

    def charge(self, cost, what):
        if self.spent + cost > self.cap:
            raise BudgetExceeded(
                f"SPEND CAP HIT. ${self.spent:.4f} spent, '{what}' would add ${cost:.4f}, "
                f"cap is ${self.cap:.2f}. Nothing was charged. Raise SCOUT_SPEND_CAP "
                f"deliberately if this is really what you want to spend.")
        self.spent += cost
        self.calls += 1
        return cost


BUDGET = Budget()


# --------------------------------------------------------------------- DataForSEO
class DataForSEO:
    BASE = "https://api.dataforseo.com/v3"
    COST = {"serp_live": 0.002, "backlinks_summary": 0.024, "search_volume": 0.09}

    def __init__(self, budget=None):
        u, p = os.environ.get("DATAFORSEO_LOGIN"), os.environ.get("DATAFORSEO_PASSWORD")
        if not u or not p:
            raise RuntimeError("DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD not set")
        self.auth = base64.b64encode(f"{u}:{p}".encode()).decode()
        self.budget = budget or BUDGET

    def _post(self, path, payload, cost=0.0, what=""):
        self.budget.charge(cost, what or path)      # raises BEFORE we spend anything
        req = urllib.request.Request(
            self.BASE + path, method="POST",
            data=json.dumps([payload]).encode(),
            headers={"Authorization": "Basic " + self.auth,
                     "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                body = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            detail = e.read().decode()[:200]
            if "40104" in detail or "verify your account" in detail:
                raise RuntimeError(
                    "DataForSEO: ACCOUNT NOT VERIFIED. Credentials and balance are fine -- "
                    "the account just needs verifying at https://app.dataforseo.com/") from None
            raise RuntimeError(f"DataForSEO HTTP {e.code}: {detail}") from None
        tasks = body.get("tasks") or []
        if not tasks or tasks[0].get("status_code") != 20000:
            raise RuntimeError(f"DataForSEO error: {body.get('status_message')} / "
                               f"{tasks[0].get('status_message') if tasks else '-'}")
        return (tasks[0].get("result") or [{}])[0]

    def _post_all(self, path, payload, cost=0.0, what=""):
        """Same call, but returns the WHOLE result list. Some endpoints (search_volume)
        put their records directly in `result` with no `items` wrapper."""
        self.budget.charge(cost, what or path)
        req = urllib.request.Request(
            self.BASE + path, method="POST",
            data=json.dumps([payload]).encode(),
            headers={"Authorization": "Basic " + self.auth,
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=90) as r:
            body = json.loads(r.read().decode())
        tasks = body.get("tasks") or []
        if not tasks or tasks[0].get("status_code") != 20000:
            # The TASK carries the real reason. The envelope almost always says "Ok."
            # even when the task failed -- reporting the envelope hid an
            # "Invalid Field: location_name" behind a cheerful "Ok." for three calls.
            t = tasks[0] if tasks else {}
            raise RuntimeError(f"DataForSEO [{t.get('status_code')}]: "
                               f"{t.get('status_message') or body.get('status_message')}")
        return tasks[0].get("result") or []

    # ---- page-one organic + the SERP furniture that eats our clicks ----
    def serp(self, keyword, location):
        ck = f"serp:{keyword}:{location}"
        hit = _cache_get("serp", ck)
        if hit:
            return hit["data"]
        res = self._post("/serp/google/organic/live/advanced",
                         {"keyword": keyword, "location_name": location,
                          "language_code": "en", "depth": 20, "device": "desktop"},
                         cost=self.COST["serp_live"], what=f"serp:{keyword}")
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
        # search_volume returns the keyword records DIRECTLY in `result` -- there is no
        # `items` wrapper (unlike SERP). Reading result[0]["items"] silently produced
        # ZERO for every keyword, which reads exactly like "this market has no demand"
        # rather than like a parsing bug. A silent zero is the most dangerous possible
        # failure here: it does not crash, it just quietly kills real markets.
        res = self._post_all("/keywords_data/google_ads/search_volume/live",
                             {"keywords": keywords, "location_name": location,
                              "language_code": "en"},
                             cost=self.COST["search_volume"], what=f"volume:{len(keywords)}kw")
        out = {}
        for it in res:
            if not isinstance(it, dict) or not it.get("keyword"):
                continue
            out[it["keyword"]] = {
                "volume": it.get("search_volume") or 0,
                "cpc": it.get("cpc") or 0.0,
                "lowBid": it.get("low_top_of_page_bid"),
                "highBid": it.get("high_top_of_page_bid"),
                "competition": it.get("competition"),
                "monthly": it.get("monthly_searches") or [],
            }
        if not out:
            raise RuntimeError("search_volume returned no keyword records -- refusing to "
                               "cache an empty result that would read as zero demand.")
        return _cache_put("volume", ck, out)["data"]

    # ---- what people ACTUALLY type, instead of what we guessed they type ----
    # Seeding a hunt with hand-written keywords measures our imagination, not the market:
    # pick the wrong phrasing and every market reads as dead. This asks Google Ads for the
    # real related-keyword set (with volumes) so the keyword list is discovered, not
    # invented. Same $0.09/call as search_volume, and it returns hundreds of keywords.
    def ideas(self, seeds, location, limit=700):
        ck = f"ideas:{','.join(sorted(seeds))}:{location}"
        hit = _cache_get("volume", ck)
        if hit:
            return hit["data"]
        res = self._post_all("/keywords_data/google_ads/keywords_for_keywords/live",
                             {"keywords": seeds, "location_name": location,
                              "language_code": "en", "sort_by": "search_volume",
                              "limit": limit},
                             cost=self.COST["search_volume"],
                             what=f"ideas:{len(seeds)}seeds")
        out = []
        for it in res:
            if isinstance(it, dict) and it.get("keyword"):
                out.append({"keyword": it["keyword"],
                            "volume": it.get("search_volume") or 0,
                            "cpc": it.get("cpc") or 0.0,
                            "competition": it.get("competition")})
        if not out:
            raise RuntimeError("keywords_for_keywords returned nothing -- refusing to cache "
                               "an empty idea set that would read as 'no demand'.")
        out.sort(key=lambda k: k["volume"], reverse=True)
        return _cache_put("volume", ck, out)["data"]

    # ---- authority: WORKS, BUT DO NOT USE IT ----
    # $0.024 PER REQUEST. A 500-market hunt touches ~1,500 unique domains = ~$36.
    # OpenPageRank returns the same signal (domain rank + referring domains) for FREE,
    # 30k domains/month. This exists for completeness; Split() routes authority to OPR.
    def authority(self, domain):
        ck = f"auth:{domain}"
        hit = _cache_get("authority", ck)
        if hit:
            return hit["data"]
        res = self._post("/backlinks/summary/live",
                         {"target": domain, "internal_list_limit": 1,
                          "include_subdomains": True},
                         cost=self.COST["backlinks_summary"], what=f"backlinks:{domain}")
        a = {"domain": domain,
             "rank": res.get("rank") or 0,                       # 0-1000, DataForSEO's DR
             "referringDomains": res.get("referring_domains") or 0,
             "backlinks": res.get("backlinks") or 0,
             "firstSeen": res.get("first_seen")}
        return _cache_put("authority", ck, a)["data"]


# --------------------------------------------------------------------- OpenPageRank
class OpenPageRank:
    """
    AUTHORITY, FOR FREE.  https://openpagerank.com  (Common Crawl web graph, DomCop)

    The authority lookup is the ONLY thing that fixes our broken classifier -- and it
    turns out it does not need to cost anything. Free tier: 30,000 domains/month, 100
    per request. A 500-market hunt needs ~1,500 unique domains: 5% of the free tier, in
    15 requests.

    It also returns referring_domains, which is exactly the field the classifier keys on.

    SCALE (0-10, log) -- these bands are THEIRS, not mine. I am not inventing thresholds
    for the number that decides which markets we build:
        8-10  major platforms and global brands
        5-8   well-established sites with strong link profiles
        2-5   typical active websites
        0-2   new or lightly-linked domains
    https://openpagerank.keywordseverywhere.com/methodology

    THE TRAP, AND IT IS THE ONE THAT WOULD HURT US:
    their docs say "a site that blocks crawlers, or is very new, may be thinly
    represented". So a REAL, STRONG company that blocks Common Crawl comes back thin --
    and if we read thin as WEAK, we call it BEATABLE and walk into a fight we cannot win.
    That is a FAIL-OPEN bug, the exact class we spent today removing.
    So: found=false -> UNKNOWN, never WEAK. Absence of evidence is not evidence of
    absence. An unmeasured slot stays unmeasured and gets priced as one.
    """
    URL = "https://openpagerank.keywordseverywhere.com/v1/domains/bulk"

    def __init__(self):
        self.key = os.environ.get("OPENPAGERANK_KEY")
        if not self.key:
            raise RuntimeError("OPENPAGERANK_KEY not set (free key: openpagerank.com)")

    def authority(self, domain):
        return self.authority_bulk([domain]).get(domain)

    def authority_bulk(self, domains):
        """100 per request. Cached individually so a repeat hunt costs nothing."""
        out, todo = {}, []
        for d in domains:
            hit = _cache_get("authority", f"opr:{d}")
            if hit:
                out[d] = hit["data"]
            else:
                todo.append(d)

        for i in range(0, len(todo), 100):
            batch = todo[i:i + 100]
            req = urllib.request.Request(
                self.URL, method="POST",
                data=json.dumps({"domains": batch}).encode(),
                headers={"Authorization": f"Bearer {self.key}",
                         "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = json.loads(r.read().decode())
            got = {x["domain"]: x for x in (body.get("results") or [])}
            for d in batch:
                x = got.get(d) or {}
                a = {"domain": d,
                     "provider": "openpagerank",
                     "found": bool(x.get("found")),
                     "opr": x.get("open_page_rank"),          # 0-10, None if not found
                     "referringDomains": x.get("referring_domains"),
                     "asOf": body.get("as_of")}
                out[d] = _cache_put("authority", f"opr:{d}", a)["data"]
        return out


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


class Split:
    """
    SERP and AUTHORITY are different products from different vendors at wildly different
    prices, so stop treating them as one dependency:

        AUTHORITY  OpenPageRank   FREE   (30k domains/mo -- more than we will ever use)
        SERP       DataForSEO     ~$0.0006-0.002/query  (a 500-market hunt is under $1)

    This is the recommended default. Authority was the thing actually blocking the
    classifier, and it turns out to cost nothing.
    """
    def __init__(self):
        self.auth_p = OpenPageRank() if os.environ.get("OPENPAGERANK_KEY") else Fixture()
        self.serp_p = DataForSEO() if os.environ.get("DATAFORSEO_LOGIN") else Fixture()

    def authority(self, domain):     return self.auth_p.authority(domain)
    def authority_bulk(self, ds):
        if hasattr(self.auth_p, "authority_bulk"):
            return self.auth_p.authority_bulk(ds)
        return {d: self.auth_p.authority(d) for d in ds}
    def serp(self, kw, loc):         return self.serp_p.serp(kw, loc)
    def volume(self, kws, loc):      return self.serp_p.volume(kws, loc)
    def ideas(self, seeds, loc, limit=700):
        return self.serp_p.ideas(seeds, loc, limit)


def provider():
    name = os.environ.get("SCOUT_PROVIDER", "").lower()
    if name == "dataforseo":
        return DataForSEO()
    if name == "openpagerank":
        return OpenPageRank()
    if name == "fixture":
        return Fixture()
    # Default: use whatever keys actually exist, per-capability. Free where free works.
    return Split()


# --------------------------------------------------------------------- authority tiers
# The fix for the thin-page/strong-domain conflation.
#   A templated city page on a domain with 800 referring domains is NOT beatable by a
#   brand-new site with zero. A templated city page on a junk subdomain IS.
#   Same page shape. Completely different fight.
def authority_tier(a):
    if not a:
        return "UNKNOWN"

    # --- Open PageRank (0-10, log) --------------------------------------------------
    # These cutoffs are OPR's OWN published bands. I am deliberately not inventing
    # thresholds for the number that decides which markets we build.
    #   8-10 global brands | 5-8 well-established, strong links | 2-5 typical active
    #   0-2 new or lightly-linked
    if a.get("provider") == "openpagerank":
        # NOT FOUND -> UNKNOWN, never WEAK. OPR warns that a site which blocks crawlers
        # or is very new is "thinly represented" -- so a real, strong competitor can come
        # back empty. Reading empty as weak would call it BEATABLE and march us into a
        # fight we cannot win. Fail closed.
        if not a.get("found") or a.get("opr") is None:
            return "UNKNOWN"
        opr, rd = a["opr"], a.get("referringDomains") or 0
        if opr >= 5.0 or rd >= 1000: return "STRONG"   # established; zero links won't take it
        if opr >= 2.0 or rd >= 150:  return "MEDIUM"   # a real fight
        return "WEAK"                                   # lightly-linked -- this is who we beat

    # --- DataForSEO (rank 0-1000) ----------------------------------------------------
    if a.get("rank") is None:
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
