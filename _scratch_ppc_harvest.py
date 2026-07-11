import json, time, urllib.parse, urllib.request, threading, queue, sys, os

BASE = "https://arctic-shift.photon-reddit.com/api"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_scratch_ppc_hits.jsonl")

SUBS = ["affiliatemarketing","juststart","bigseo","SEO","Entrepreneur","PPC","leadgeneration",
        "HVAC","hvacadvice","Plumbing","Contractor","smallbusiness","Roofing","Electricians",
        "digital_marketing","SEO_Digital_Marketing","Affiliatemarketing","marketing"]

TERMS = ["pay per call","marketcall","aragon advertising","palo media","astoria company",
         "service direct","elocal","ringpartner","digital market media","doppcall",
         "excel impact","inbound prospect","centerfield","rank and rent",
         "call scrubbing","per call","cost per lead","lead gen site","shaving leads"]

jobs = queue.Queue()
for s in SUBS:
    for t in TERMS:
        jobs.put(("posts", s, t))
        jobs.put(("comments", s, t))

lock = threading.Lock()
fh = open(OUT, "w", encoding="utf-8")
seen = set()

def fetch(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"research/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8","replace"))
        except Exception as e:
            time.sleep(2 + 3*i)
    return None

def worker():
    while True:
        try:
            kind, sub, term = jobs.get_nowait()
        except queue.Empty:
            return
        q = urllib.parse.quote(term)
        if kind == "posts":
            url = f"{BASE}/posts/search?subreddit={sub}&query={q}&limit=40"
        else:
            url = f"{BASE}/comments/search?subreddit={sub}&body={q}&limit=40"
        d = fetch(url)
        if d and d.get("data"):
            for item in d["data"]:
                key = (kind, item.get("id"))
                text = item.get("selftext") if kind=="posts" else item.get("body")
                rec = {
                    "kind": kind, "sub": sub, "term": term,
                    "id": item.get("id"),
                    "title": item.get("title",""),
                    "author": item.get("author"),
                    "date": time.strftime("%Y-%m-%d", time.gmtime(item.get("created_utc",0))),
                    "score": item.get("score"),
                    "permalink": "https://www.reddit.com" + (item.get("permalink") or ""),
                    "link_id": item.get("link_id",""),
                    "text": (text or "")[:4000],
                }
                with lock:
                    if key in seen: continue
                    seen.add(key)
                    fh.write(json.dumps(rec)+"\n")
        jobs.task_done()
        time.sleep(0.3)

ths = [threading.Thread(target=worker) for _ in range(6)]
[t.start() for t in ths]
[t.join() for t in ths]
fh.close()
print("hits:", len(seen))
