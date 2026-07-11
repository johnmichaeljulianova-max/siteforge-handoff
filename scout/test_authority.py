#!/usr/bin/env python
"""
Does the authority overlay actually change the verdict -- in BOTH directions?

Uses SYNTHETIC domains on purpose. I will not write invented DR numbers about real
companies into a file that somebody later reads as if it were true. The rule is the
rule even in a test fixture.

    python scout/test_authority.py
"""
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from serp import assess, BEATABLE, CONTESTED, BLOCKED

STRONG = {"rank": 420, "referringDomains": 2100}   # a real, established company
MEDIUM = {"rank": 150, "referringDomains": 220}    # a going concern
WEAK   = {"rank": 12,  "referringDomains": 4}      # a Wix site and a Facebook page

SERP = {"keyword": "test", "results": [
    {"url": "https://example-strong.com/wi/service-areas/waukesha/windows"},  # thin page, big domain
    {"url": "https://example-weak.com/wi/service-areas/waukesha/windows"},    # thin page, junk domain
    {"url": "https://example-localbiz.com/"},                                 # real biz, weak links
    {"url": "https://example-established.com/"},                              # real biz, real links
]}

CASES = [
    ("no authority data (what we had)", {}, [BEATABLE, BEATABLE, CONTESTED, CONTESTED]),
    ("authority data (what we have now)", {
        "example-strong.com": STRONG,
        "example-weak.com": WEAK,
        "example-localbiz.com": WEAK,
        "example-established.com": MEDIUM,
    }, [BLOCKED, BEATABLE, BEATABLE, CONTESTED]),
]

fails = 0
for label, auth, expect in CASES:
    v = assess(SERP, "windows", auth)
    got = [r[1] for r in v["rows"]]
    ok = got == expect
    fails += not ok
    print(f"\n  {'OK  ' if ok else 'FAIL'}  {label}   P(rank) {v['pRank']:.0%}  [{v['grade']}]")
    for r, exp in zip(v["rows"], expect):
        i, cls, why = r[0], r[1], r[2]
        mark = " " if cls == exp else f"  <-- expected {exp}"
        print(f"          {i}. {cls:9s} {why}{mark}")

print("\n" + "=" * 78)
print("""  WHAT CHANGED

    #1  thin page, STRONG domain   BEATABLE -> BLOCKED
        We were calling this a free win. It is not. This is the Infinity Exteriors
        slot -- a templated city page backed by a real link profile. Shape said
        "lazy page"; authority says "you have zero links and they have thousands."

    #3  real business, WEAK domain  CONTESTED -> BEATABLE
        And this is the one that MAKES us money. We were pricing every unknown local
        business at half a slot out of caution. Most of them are one guy with a Wix
        site and four backlinks. That is a slot we take.

  Both errors were invisible before, and they pointed in OPPOSITE directions --
  which is why the old scores were not merely imprecise, they were unreliable.""")
print("=" * 78)
sys.exit(1 if fails else 0)
