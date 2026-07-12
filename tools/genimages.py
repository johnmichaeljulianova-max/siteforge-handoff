#!/usr/bin/env python
"""
IMAGE PIPELINE — photorealistic, generated via Codex (ChatGPT image_generation), compliant.

    python tools/genimages.py <site>            # generate the whole manifest for a site
    python tools/genimages.py <site> --one hero # just one

WHY CODEX IS OK HERE (and scripting the web UI was not)
------------------------------------------------------
Codex is logged in with the user's own ChatGPT account and exposes image_generation as a
STABLE, built-in tool. That is the supported, first-party path -- the user's subscription,
used through OpenAI's own tool. It is not screen-scraping a consumer endpoint, and it
carries none of the ban risk that automating the web UI does.

THE COMPLIANCE LINE, ENFORCED IN THE PROMPT (not hoped for afterward)
--------------------------------------------------------------------
We are a referral service. We have no technicians, no trucks, no completed jobs. So:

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
parts, garbled text. The person most likely to notice is the contractor who buys our
lead. So every generated image is written to _review/ and NOTHING is wired into a site
until a human (or this agent) has actually looked at it and moved it to public/img/.

These images are per-TRADE, not per-site: one HVAC set serves every HVAC site we build.
"""
import json, os, re, subprocess, sys, io, shutil, glob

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
            "beside a single-story stucco house with a tile roof, in a hot sunny desert "
            "suburb (Las Vegas / Southwest). Xeriscape gravel yard, a few desert plants, "
            "blue sky. The AC unit is clean and correctly installed with a copper line "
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
    "plumbing": {
        "hero-home": ("16:9", "homepage hero (general plumbing)",
            "A modern kitchen faucet with clear water running into a clean stainless-steel "
            "sink, in a bright airy contemporary kitchen, natural window light, shallow "
            "depth of field, crisp detail."),
        "hero-drain": ("16:9", "drain-cleaning service hero",
            "A drain-cleaning auger cable (rooter) being fed into an open stainless-steel "
            "kitchen sink drain, close-up in a clean ordinary home kitchen, natural light, "
            "shallow depth of field."),
        "hero-emergency": ("16:9", "emergency-plumber service hero",
            "A leaking residential copper water pipe joint dripping and spraying water onto "
            "a wet tiled floor in a home, dramatic raking side light, urgent mood, shallow "
            "depth of field, sharp detail."),
        "water-heater-hero": ("16:9", "water-heater service hero",
            "A modern residential tank water heater installed in a clean home garage utility "
            "corner, with neatly run copper and PEX water lines, a temperature-and-pressure "
            "relief valve and a shutoff valve, in a hot Southwest desert home (Las Vegas). "
            "Tidy, correctly installed, an ordinary residential setting."),
        "pipe-scale": ("4:3", "the 'why plumbing wears out here' / water-heater section",
            "Macro close-up of a cutaway section of copper water pipe, revealing thick chalky "
            "white calcium-scale mineral buildup coating the inside wall from very hard water. "
            "Clean neutral background, sharp product-style detail."),
        "sink-drain": ("4:3", "the drain-cleaning section",
            "Close-up of a stainless-steel kitchen sink drain basket and, in the cabinet below "
            "the sink, the white PVC P-trap and angle shutoff valves. A clean ordinary home, "
            "soft even indoor light."),
        "shutoff-valve": ("4:3", "the emergency / 'shut off the water first' section",
            "Close-up of a residential main water shutoff ball valve on a copper pipe mounted "
            "on an interior wall beside the water meter. Warm indoor light, shallow depth of "
            "field, sharp detail."),
    },
}

# Honesty lint: the whole risk is a person / branded vehicle / job slipping into a prompt and
# the model rendering it despite GUARD. Refuse to generate if a manifest prompt names one, so
# a careless edit can't produce a fabricated credential. GUARD's own negations are exempt.
_PERSON_BRAND = re.compile(
    r"\b(technician|technicians|worker|workers|contractor|contractors|person|people|man|men|"
    r"woman|women|homeowner|customer|crew|team|staff|employee|uniform|"
    r"truck|trucks|van|vans|logo|logos|branded|signage|before and after)\b", re.I)


def lint_prompt(name, prompt):
    hits = sorted(set(x.lower() for x in _PERSON_BRAND.findall(prompt)))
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


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    site = sys.argv[1]
    one = sys.argv[sys.argv.index("--one") + 1] if "--one" in sys.argv else None
    illos = "--illos" in sys.argv

    spec = json.load(open(os.path.join(ROOT, "sites", site, "site-spec.json"), encoding="utf-8"))
    trade = spec["niche"]["plural"].split()[0].lower()
    manifest = MANIFESTS.get(trade)
    if not manifest:
        sys.exit(f"no image manifest for trade '{trade}' -- add one to MANIFESTS")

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
        problems = [p for name, (_, _, pr) in work for p in [lint_prompt(name, pr)] if p]
        if problems:
            print("  PHOTO MANIFEST REJECTED — equipment/scenes only, no people/jobs/branding:")
            for p in problems:
                print(f"    X {p}")
            sys.exit(1)

    for name, tup in work:
        if one and name != one:
            continue
        aspect, intent, prompt = tup
        png = os.path.join(review, name + ".png")
        print(f"  generating {name}  ({intent}) ...")
        ok, tail = codex(prompt, png, guard=(ILLO_GUARD if illos else GUARD))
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
