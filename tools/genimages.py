#!/usr/bin/env python
"""
IMAGE PIPELINE — photorealistic, generated via Codex (ChatGPT image_generation), compliant.

    python tools/genimages.py <site>            # generate the whole manifest for a site
    python tools/genimages.py <site> --one hero # just one
    python tools/genimages.py <site> --wire     # place REVIEWED _review photos (hero + figures)
    python tools/genimages.py <site> --no-variation   # generate without per-site styling

PER-SITE, NOT PER-TRADE OUTPUT. The manifest (prompts) is shared per trade, but every site
regenerates its OWN photos with deterministic per-site variation (see variation()). Identical
photos across our domains are a network footprint and Google Images dedupes them to one
canonical file -- so reuse earns ~0 image-search value per site. Generation is cheap (Codex /
the user's ChatGPT), so each site gets a visually distinct set.

WHY CODEX IS OK HERE (and scripting the web UI was not)
------------------------------------------------------
Codex is logged in with the user's own ChatGPT account and exposes image_generation as a
STABLE, built-in tool. That is the supported, first-party path -- the user's subscription,
used through OpenAI's own tool. It is not screen-scraping a consumer endpoint, and it
carries none of the ban risk that automating the web UI does.

THE COMPLIANCE LINE, ENFORCED IN THE PROMPT (not hoped for afterward)
--------------------------------------------------------------------
Generated photos must illustrate the service honestly, regardless of operating model. So:

    ALLOWED   generic EQUIPMENT in a real setting -- a condenser beside a house, a
              thermostat on a wall, a clogged filter. These illustrate the TOPIC and
              make no claim about us.
    FORBIDDEN a person presented as our staff. A branded van. Anything captioned or
              framed as "our work". A licensed OR generated photo of a technician on our
              page is a FABRICATED CREDENTIAL (FTC 16 CFR 465, up to $53,088/violation,
              liability reaching the builder). The realism makes it WORSE, not safer.

Every prompt below hard-codes: no people, no logos, no brand names, no text.

THE REVIEW GATE IS NOT OPTIONAL
-------------------------------
Image models are unreliable on technical equipment -- impossible fin geometry, invented
parts, garbled text. The person most likely to notice is a qualified trade professional. So every generated image is written to _review/ and NOTHING is wired into a site
until a human (or this agent) has actually looked at it and moved it to public/img/.

These images are per-TRADE, not per-site: one HVAC set serves every HVAC site we build.
"""
import json, os, re, subprocess, sys, io, shutil, glob, hashlib
from collections import defaultdict

# Editable prompt overrides (Pipeline UI). Fail-safe: fall back to the in-code defaults.
try:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import prompt_store
    import factory_policy
except Exception:
    prompt_store = None
    factory_policy = None

def _prompt(key, default):
    return prompt_store.get(key, default) if prompt_store else default

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The forbidden clause, appended to EVERY prompt. Non-negotiable.
GUARD = ("No people, no human figures, no hands. No company logos, no brand names, no "
         "readable text, no license plates. Photorealistic, natural daylight, shot on a "
         "DSLR, shallow depth of field. Just the equipment in a real, ordinary setting.")

# ILLUSTRATIONS are a separate track with a SEPARATE rule. A person IS allowed here,
# because a flat cartoon reads as decoration, not as a photo of a real employee — which
# is the whole distinction. The forbidden things are what would turn decoration into a
# CREDENTIAL: a company uniform/patch, a logo, a fake "licensed" badge, any text.
ILLO_GUARD = ("Clean modern FLAT VECTOR illustration, NOT photorealistic, no 3D, no "
              "photograph. Simple friendly corporate-mascot style. Navy blue #0b4f6c and "
              "warm orange #e07a3f palette on a plain light or transparent background. "
              "No company logo, no uniform patch or badge, no text, no readable labels, "
              "no certificate or license props. Just a friendly generic character.")

ILLUSTRATIONS = {
    "mascot-wrench": ("a friendly cartoon repair person, standing, holding a large wrench "
                      "and giving a welcoming thumbs-up. Cheerful, approachable, simple."),
    "mascot-phone":  ("a friendly cartoon person wearing a headset, gesturing toward a "
                      "large phone or speech bubble — the idea of CONNECTING a caller to "
                      "help, not doing repair work themselves."),
}

# Per-trade manifest. filename -> (aspect, intent, prompt).
MANIFESTS = {
    "hvac": {
        "condenser-hero": ("16:9", "homepage / service hero",
            "A residential outdoor air-conditioning condenser unit on a concrete pad "
            "beside an ordinary single-family home in a region-appropriate residential yard. "
            "Natural seasonal landscaping and weather for the site location. The AC unit is "
            "clean and correctly installed with a copper line "
            "set entering the wall."),
        "thermostat": ("4:3", "the 'check the thermostat first' section",
            "A modern digital wall thermostat mounted on a clean interior wall, its screen "
            "showing COOL mode and a set temperature. Soft indoor light. Simple, uncluttered."),
        "air-filter": ("4:3", "the 'check the filter' section",
            "Two pleated residential HVAC air filters side by side on a plain surface: one "
            "clean and white, one visibly dirty and clogged grey with dust. Even studio "
            "light, plain background, clear comparison."),
        "condenser-coil": ("4:3", "the 'what usually fails' section",
            "Close-up of the aluminium condenser fin coil on the side of a residential "
            "outdoor AC unit, showing the fine vertical metal fins in sharp detail, "
            "sunlight raking across them. A realistic, slightly weathered unit."),
    },
    # Rich entries: {aspect, slot, page, alt, prompt, heading?}. `slot` + `page` let --wire
    # place each image automatically (hero -> spec.heroImages[page]; content -> a figure on
    # that page). Legacy (aspect,intent,prompt) tuples still work for generation (hvac above).
    "plumbing": {
        "hero-home": {"aspect": "16:9", "slot": "hero", "page": "index",
            "alt": "A modern kitchen faucet running clear water into a stainless-steel sink.",
            "prompt": "A modern kitchen faucet with clear water running into a clean stainless-steel "
            "sink, in a bright airy contemporary kitchen, natural window light, shallow depth of field, crisp detail."},
        "hero-drain": {"aspect": "16:9", "slot": "hero", "page": "drain-cleaning",
            "alt": "A drain auger being fed into a kitchen sink drain.",
            "prompt": "A drain-cleaning auger cable (rooter) being fed into an open stainless-steel "
            "kitchen sink drain, close-up in a clean ordinary home kitchen, natural light, shallow depth of field."},
        "hero-emergency": {"aspect": "16:9", "slot": "hero", "page": "emergency-plumber",
            "alt": "A leaking copper water pipe dripping onto a wet floor in a home.",
            "prompt": "A leaking residential copper water pipe joint dripping and spraying water onto "
            "a wet tiled floor in a home, dramatic raking side light, urgent mood, shallow depth of field, sharp detail."},
        "water-heater-hero": {"aspect": "16:9", "slot": "hero", "page": "water-heater-repair",
            "alt": "A residential water heater with copper and PEX supply lines in a home garage.",
            "prompt": "A modern residential tank water heater installed in a clean home garage utility "
            "corner, with neatly run copper and PEX water lines, a temperature-and-pressure relief valve "
            "and a shutoff valve. Tidy, correctly installed, in an ordinary region-appropriate residential setting."},
        "pipe-scale": {"aspect": "4:3", "slot": "content", "page": "water-heater-repair",
            "heading": "What hard water leaves behind",
            "alt": "A cutaway copper pipe showing thick white calcium scale buildup on the inside wall from hard water.",
            "prompt": "Macro close-up of a cutaway section of copper water pipe, revealing thick chalky "
            "white calcium-scale mineral buildup coating the inside wall from very hard water. Clean neutral background, sharp product-style detail."},
        "sink-drain": {"aspect": "4:3", "slot": "content", "page": "drain-cleaning",
            "heading": "Where a clog usually starts",
            "alt": "A stainless kitchen sink drain and the white PVC P-trap and shutoff valves under the sink.",
            "prompt": "Close-up of a stainless-steel kitchen sink drain basket and, in the cabinet below "
            "the sink, the white PVC P-trap and angle shutoff valves. A clean ordinary home, soft even indoor light."},
        "shutoff-valve": {"aspect": "4:3", "slot": "content", "page": "emergency-plumber",
            "heading": "Know your main shutoff",
            "alt": "A residential main water shutoff valve on a copper line beside the water meter.",
            "prompt": "Close-up of a residential main water shutoff ball valve on a copper pipe mounted "
            "on an interior wall beside the water meter. Warm indoor light, shallow depth of field, sharp detail."},
    },
}


# The IMAGE DIRECTOR meta-prompt: a prompt that WRITES the image manifest for a niche, so a
# new trade doesn't need a hand-authored MANIFESTS entry. Editable in the Pipeline UI
# (imageplan:rules). The dynamic business/services context is appended by planbrief(); the
# generated manifest is honesty-gated by accept_manifest() -- planner proposes, gate disposes.
IMAGEPLAN_RULES = """
=================== IMAGE DIRECTOR — DESIGN THE PHOTO SET ===================
You are the image director for a local-service website. Design the set of photographs the
site needs and WRITE THE PROMPTS an image model will use. You do not generate images; you
output a JSON manifest.

Photos illustrate the TRADE and the customer's PROBLEM. Generated people, branded vehicles,
staff, and "our work" scenes would fabricate business evidence even for a licensed operator,
so they are excluded. Real client-supplied project/staff photos use a separate provenance path.

ABSOLUTE HONESTY RULES (an automated gate REJECTS the whole manifest on any violation):
- EQUIPMENT AND SCENES ONLY. Never a person, worker, technician, crew, customer, or hands.
  Never a branded truck/van, uniform, logo, signage, or readable text. Never a "before/after"
  or anything framed as a completed job of ours.
- Every "prompt" MUST contain the literal phrase "no people".
- Photorealistic, ordinary residential settings, natural light. Describe REAL, correct
  equipment -- a wrong part is the first thing the contractor buying the lead will notice.

WHAT TO PRODUCE, keyed to the SERVICES listed below:
- ONE homepage hero: id "hero-home", aspect "16:9", slot "hero", page "index" -- a broad,
  inviting scene representing the whole trade.
- ONE hero PER SERVICE: id "hero-<service-slug>", aspect "16:9", slot "hero", page the
  service slug -- a scene that UNMISTAKABLY shows that service (swap the service and it must
  be wrong).
- ONE supporting detail per service: slot "content", aspect "4:3", page the service slug, a
  short "heading" -- a close-up of that service's key equipment or problem.
- Do NOT invent city-specific photos; city pages reuse the trade heroes.

OUTPUT: STRICT JSON only (no prose, no code fences) -- a list of objects:
[{"id":"hero-home","aspect":"16:9","slot":"hero","page":"index",
  "alt":"honest accessibility description","prompt":"photorealistic ... no people, no logos, no text."},
 {"id":"...","aspect":"4:3","slot":"content","page":"<service-slug>","heading":"Short title",
  "alt":"...","prompt":"... no people ..."}]
============================================================================
"""


def norm(entry):
    """A manifest entry is either a rich dict or a legacy (aspect, intent, prompt) tuple."""
    if isinstance(entry, dict):
        return entry
    return {"aspect": entry[0], "intent": entry[1], "prompt": entry[2]}


def _site_spec(site):
    return json.load(open(os.path.join(ROOT, "sites", site, "site-spec.json"), encoding="utf-8"))


def trade_of(spec):
    return spec["niche"]["plural"].split()[0].lower()


def manifest_path(trade):
    return os.path.join(ROOT, "prompts", "manifests", trade + ".json")


def load_manifest(trade):
    """A GENERATED per-trade manifest (prompts/manifests/<trade>.json) wins over the hand-authored
    MANIFESTS fallback. This is what lets a brand-new niche get photos with no code change."""
    p = manifest_path(trade)
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception as e:
            print(f"  (bad {p}: {e} -- using in-code fallback)")
    return MANIFESTS.get(trade)


def planbrief(site):
    """Build the image-director cage for this site: the editable rules + the business/services
    context. Hand this to a planner subagent; it returns the manifest JSON."""
    spec = _site_spec(site)
    trade = trade_of(spec)
    rules = _prompt("imageplan:rules", IMAGEPLAN_RULES)
    b, n = spec["business"], spec["niche"]
    model = factory_policy.operating_model(spec) if factory_policy else (
        "referral_service" if b.get("isReferralService") else "licensed_operator")
    lines = [rules, "",
             f"BUSINESS: {b['name']} - operating model {model}; {n['noun']} in {n['areaServed']}.",
             f"TRADE (manifest key): {trade}", "",
             "SERVICES on this site (use these EXACT page slugs for per-service images):"]
    for s in spec["services"]:
        lines.append(f"  - {s['name']}   slug: {s['slug']}")
    lines += ["", 'Also produce "hero-home" (page "index"). Return STRICT JSON list only.']
    out = "\n".join(lines)
    path = os.path.join(ROOT, "sites", site, f"imageplan-{trade}.txt")
    open(path, "w", encoding="utf-8").write(out)
    print(f"  IMAGE-PLAN cage for {site} (trade: {trade}) -> {os.path.relpath(path)}")
    print(f"  Hand it to a planner subagent; accept its JSON with:")
    print(f"    python tools/genimages.py accept-manifest {trade} <planner-output.json>")
    return path


def accept_manifest(trade, jsonfile):
    """Gate a planner's manifest and install it to prompts/manifests/<trade>.json. Mirrors the
    content accept(): structural + honesty checks; a violation blocks the whole manifest."""
    try:
        items = json.load(open(jsonfile, encoding="utf-8"))
    except Exception as e:
        sys.exit(f"  X not valid JSON: {e}")
    if not isinstance(items, list) or not items:
        sys.exit("  X manifest must be a non-empty JSON list")
    errs, out = [], {}
    for i, it in enumerate(items):
        tag = it.get("id", f"#{i}")
        for k in ("id", "aspect", "slot", "page", "alt", "prompt"):
            if not it.get(k):
                errs.append(f"{tag}: missing '{k}'")
        if it.get("slot") not in ("hero", "content"):
            errs.append(f"{tag}: slot must be hero|content")
        if it.get("prompt") and "no people" not in it["prompt"].lower():
            errs.append(f"{tag}: prompt must contain 'no people'")
        for fld in ("prompt", "alt"):
            hit = _PERSON_BRAND.findall(_scrub_negations(it.get(fld, "")))
            if hit:
                errs.append(f"{tag}: {fld} names a person/branding term {sorted(set(x.lower() for x in hit))}")
        if it.get("id"):
            out[it["id"]] = {k: it[k] for k in ("aspect", "slot", "page", "alt", "prompt") if it.get(k)}
            if it.get("heading"):
                out[it["id"]]["heading"] = it["heading"]
    if errs:
        print("  MANIFEST REJECTED — image-director honesty/structure gate:")
        for e in errs:
            print(f"    X {e}")
        sys.exit(1)
    os.makedirs(os.path.dirname(manifest_path(trade)), exist_ok=True)
    json.dump(out, open(manifest_path(trade), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"  OK  installed prompts/manifests/{trade}.json ({len(out)} images, honest)")


def dims(aspect):
    return {"16:9": (1600, 900), "4:3": (900, 600), "1:1": (1080, 1080)}.get(aspect, (1200, 800))


# PER-SITE VARIATION. The same manifest prompt must render a VISUALLY DISTINCT image on every
# site -- byte/visual-identical photos across our own domains are a network footprint (and
# Google Images dedupes identical files to one canonical, so reuse earns ~0 image-search value
# per site). Deterministic (hash of site+image), so reruns are stable; no randomness.
_VAR_LIGHT = ["warm morning light", "bright midday light", "soft golden-hour light",
              "cool overcast light", "neutral even indoor light"]
_VAR_ANGLE = ["at eye level", "from a slightly low angle", "from a three-quarter angle",
              "from a natural standing viewpoint", "from a slightly elevated angle"]
_VAR_LENS = ["shot on a 35mm lens", "shot on a 50mm lens", "shot on an 85mm lens",
             "with a shallow depth of field", "with deep, crisp focus"]


def variation(site, name):
    def pick(lst, salt):
        h = int(hashlib.sha256(f"{site}|{name}|{salt}".encode()).hexdigest(), 16)
        return lst[h % len(lst)]
    return f"{pick(_VAR_LIGHT, 'l')}, {pick(_VAR_ANGLE, 'a')}, {pick(_VAR_LENS, 'n')}"

# Honesty lint: the whole risk is a person / branded vehicle / job slipping into a prompt and
# the model rendering it despite GUARD. Refuse to generate if a manifest prompt names one, so
# a careless edit can't produce a fabricated credential. GUARD's own negations are exempt.
_PERSON_BRAND = re.compile(
    r"\b(technician|technicians|worker|workers|contractor|contractors|person|people|man|men|"
    r"woman|women|homeowner|customer|crew|team|staff|employee|uniform|"
    r"truck|trucks|van|vans|logo|logos|branded|signage|before and after)\b", re.I)


def _scrub_negations(text):
    """Strip "no people, no logos, ..." negation clauses before the person/branding scan --
    a prompt SAYING "no people" is exactly what we want, not a violation. (Same class of fix
    the scorer needed for "licensed & insured" in a debunk.) Match "no ..." to the next
    comma/period so multi-word negations ("no branded vans") are removed whole."""
    return re.sub(r"\bno\s+[\w\s/&-]+?(?=[,.]|$)", " ", text or "", flags=re.I)


def lint_prompt(name, prompt):
    hits = sorted(set(x.lower() for x in _PERSON_BRAND.findall(_scrub_negations(prompt))))
    return f"{name}: prompt names a person/branding term (banned): {hits}" if hits else None


def codex(prompt, out_png, guard=None):
    """One generation via Codex. Returns True if a PNG landed."""
    import time
    t0 = time.time()
    lead = "Generate exactly one image." if guard and guard is not GUARD else "Generate exactly one photorealistic image."
    full = (f"{lead} {prompt} {guard or GUARD} "
            f"Save the generated image to this exact path: {out_png}")
    # Resolve the real codex.cmd. On Windows, shell=True + a list arg mangles the long
    # prompt (cmd.exe re-parses it); calling the .cmd directly with a list gives clean
    # CreateProcess quoting and the prompt survives intact.
    exe = shutil.which("codex") or os.path.join(
        os.environ.get("APPDATA", ""), "npm", "codex.cmd")
    # codex exec reads the PROMPT FROM STDIN ("Reading additional input from stdin...").
    # Piping it avoids every Windows argv-quoting problem with a long multi-sentence prompt.
    r = subprocess.run(
        [exe, "exec", "--skip-git-repo-check", "-"],
        input=full, cwd=os.path.dirname(out_png),
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    out = (r.stdout or "") + (r.stderr or "")
    if os.path.exists(out_png):
        return True, out[-400:]
    # Codex writes to ~/.codex/generated_images/<id>/call_*.png. Rather than parse the
    # path out of noisy output, just take the newest PNG in that directory that appeared
    # during this call -- robust to how codex formats the path.
    gen = os.path.join(os.path.expanduser("~"), ".codex", "generated_images")
    pngs = glob.glob(os.path.join(gen, "**", "*.png"), recursive=True)
    if pngs:
        newest = max(pngs, key=os.path.getmtime)
        if os.path.getmtime(newest) >= t0:      # created by THIS call, not a stale one
            shutil.copyfile(newest, out_png)
            return True, out[-200:]
    return False, out[-400:]


def to_webp(png, webp, quality=82):
    """Compress + STRIP METADATA (a generated PNG can carry C2PA/provenance we do not
    want to serve). Needs Pillow. WebP is ~1/5 the bytes -- Core Web Vitals is a ranking
    factor we are trying to win."""
    try:
        from PIL import Image
    except ImportError:
        return None
    im = Image.open(png).convert("RGB")
    # cap the long edge; a 1536px hero is plenty and a 2.9MB PNG is not
    w, h = im.size
    cap = 1600
    if max(w, h) > cap:
        s = cap / max(w, h)
        im = im.resize((int(w * s), int(h * s)), Image.LANCZOS)
    im.save(webp, "WEBP", quality=quality, method=6)   # no exif/icc passed -> stripped
    return os.path.getsize(webp)


def wire(site, spec, manifest):
    """Place REVIEWED photos automatically: move _review webp -> public/img, rebuild
    spec.heroImages from the hero entries, and inject each content photo as a figure on its
    page (re-running the accept oracle so the figure's alt is still validated). Idempotent:
    a figure already present is skipped, so re-wiring is safe. Only images actually sitting in
    _review are wired -- a dud you deleted during review simply isn't placed."""
    site_dir = os.path.join(ROOT, "sites", site)
    review = os.path.join(site_dir, "_review")
    pub = os.path.join(site_dir, "public", "img")
    os.makedirs(pub, exist_ok=True)
    heroes, figures, moved, missing = {}, defaultdict(list), [], []

    for name, entry in manifest.items():
        e = norm(entry)
        if not e.get("slot"):
            continue                                    # generation-only (legacy) entry
        src = os.path.join(review, name + ".webp")
        if not os.path.exists(src):
            missing.append(name); continue
        shutil.copyfile(src, os.path.join(pub, name + ".webp"))
        moved.append(name)
        w, h = dims(e["aspect"])
        img = {"src": f"/img/{name}.webp", "width": w, "height": h, "alt": e["alt"]}
        if e["slot"] == "hero":
            heroes[e["page"]] = img
        else:
            figures[e["page"]].append((e.get("heading", ""), img))

    if heroes:
        hm = dict(heroes)
        hm["_default"] = heroes.get("index") or next(iter(heroes.values()))
        spec["heroImages"] = hm
        spec.pop("heroImage", None)                      # replace the legacy single field
        json.dump(spec, open(os.path.join(site_dir, "site-spec.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)

    for slug, figs in figures.items():
        cpath = os.path.join(site_dir, "content", "pages", slug + ".json")
        if not os.path.exists(cpath):
            continue
        pg = json.load(open(cpath, encoding="utf-8"))
        added = 0
        for heading, img in figs:
            if any(img["src"] in json.dumps(b) for b in pg["blocks"]):
                continue                                 # idempotent
            pg["blocks"].append({"type": "section", "heading": heading,
                "items": [{"type": "figure", "src": img["src"], "width": img["width"],
                           "height": img["height"], "alt": img["alt"]}]})
            added += 1
        if not added:
            continue
        json.dump(pg, open(cpath, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        # re-run the accept oracle so the injected figure's alt is validated + installed cleanly
        env = dict(os.environ, SITEFORGE_SITE=site_dir)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "engine", "tools", "generate.py"),
                            "accept", slug, cpath], capture_output=True, text=True, env=env)
        line = (r.stdout or r.stderr).strip().splitlines()[-1:] or [f"accept {slug}"]
        print(f"    figure -> {slug}: {line[0].strip()}")

    print(f"  WIRED: {len(moved)} photos -> public/img")
    print(f"  heroImages set for pages: {sorted(heroes)}")
    print(f"  content figures on pages: {sorted(figures)}")
    if missing:
        print(f"  NOT in _review (generate + review them first): {missing}")
    print("  Rebuild to see them: python tools/assemble.py {} --build".format(site))


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    # subcommands for the image-director (manifest generation) step
    if sys.argv[1] == "plan":
        planbrief(sys.argv[2]); return
    if sys.argv[1] == "accept-manifest":
        accept_manifest(sys.argv[2], sys.argv[3]); return
    site = sys.argv[1]
    one = sys.argv[sys.argv.index("--one") + 1] if "--one" in sys.argv else None
    illos = "--illos" in sys.argv
    wire_only = "--wire" in sys.argv
    novar = "--no-variation" in sys.argv

    spec = json.load(open(os.path.join(ROOT, "sites", site, "site-spec.json"), encoding="utf-8"))
    trade = trade_of(spec)
    manifest = load_manifest(trade)             # generated manifest wins; MANIFESTS is fallback
    if not manifest:
        sys.exit(f"no manifest for '{trade}'. Generate one: python tools/genimages.py plan {site}")

    # --wire: place reviewed photos (move to public/img, set heroImages, inject figures). This
    # is the second half of the pipeline -- run it AFTER looking at _review and deleting duds.
    if wire_only:
        wire(site, spec, manifest)
        return

    review = os.path.join(ROOT, "sites", site, "_review")
    os.makedirs(review, exist_ok=True)

    print("=" * 78)
    print(f"  IMAGE PIPELINE — {site}  (trade: {trade})")
    print("=" * 78)
    print("  Generic equipment only. No people, no logos. Enforced in every prompt.")
    print("  Everything lands in _review/ — NOTHING is wired in until it is looked at.\n")

    work = ([(n, ("illo", "brand illustration", p)) for n, p in ILLUSTRATIONS.items()]
            if illos else list(manifest.items()))

    # HONESTY GATE — lint every PHOTO prompt before spending a generation. (Illustrations use
    # ILLO_GUARD, where a cartoon person is allowed, so they are exempt.)
    if not illos:
        problems = [p for name, entry in work for p in [lint_prompt(name, norm(entry)["prompt"])] if p]
        if problems:
            print("  PHOTO MANIFEST REJECTED — equipment/scenes only, no people/jobs/branding:")
            for p in problems:
                print(f"    X {p}")
            sys.exit(1)

    for name, entry in work:
        if one and name != one:
            continue
        e = norm(entry)
        intent = e.get("intent") or e.get("slot", "photo")
        # The base prompt is editable in the Pipeline UI (photo:<trade>:<id>); variation is
        # appended AFTER so per-site styling still applies to an edited prompt.
        prompt = _prompt(f"photo:{trade}:{name}", e["prompt"]) if not illos else e["prompt"]
        # Per-site variation so this site's photo differs from every other site's (footprint +
        # image-dedup). Skipped for illustrations (shared brand art) and with --no-variation.
        if not illos and not novar:
            prompt = f"{prompt} Lighting and framing: {variation(site, name)}."
        extra = _prompt("photo:style", _prompt("photo:guard", ""))
        guard = ILLO_GUARD if illos else (extra + " " + GUARD).strip()
        png = os.path.join(review, name + ".png")
        print(f"  generating {name}  ({intent}) ...")
        ok, tail = codex(prompt, png, guard=guard)
        if not ok:
            print(f"    X no image produced. codex tail: {tail}")
            continue
        webp = os.path.join(review, name + ".webp")
        sz = to_webp(png, webp)
        kb = f"{sz/1024:.0f} KB webp" if sz else "PNG only (Pillow missing)"
        print(f"    OK -> _review/{name}.png  ({os.path.getsize(png)/1024/1024:.1f} MB) -> {kb}")

    print()
    print("  REVIEW GATE: look at every file in _review/. Reject anything with wrong")
    print("  fin geometry, invented parts, stray text, or a person. Then move the good")
    print("  .webp files to public/img/ and wire them in. NOTHING ships unlooked-at.")
    print("=" * 78)


if __name__ == "__main__":
    main()
