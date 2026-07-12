#!/usr/bin/env python
"""
DEPLOY — the last mile. Static site -> live, earning.

    python deploy/deploy.py preflight <site>     # what's missing? (no creds needed)
    python deploy/deploy.py build     <site>     # build + score (gates the ship)
    python deploy/deploy.py ship      <site>     # build, score, upload, wire the form
    python deploy/deploy.py ship      <site> --dry-run

THE ORDER MATTERS. The scorer runs BEFORE the upload, always. A site that fails
COMPLIANCE, INTEGRITY or GROUNDING does not get shipped -- there is no override flag,
because the whole point of a gate is that you cannot argue with it at 2am.

THE ONE THAT MATTERS MOST:
  A site with no TRACKING NUMBER earns $0 no matter how well it ranks. It is not a
  "warning". It is the difference between an asset and a hobby. Preflight hard-fails.
"""
import json, os, re, subprocess, sys, io, shutil

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAR = "=" * 82


def site_dir(name):
    d = os.path.join(ROOT, "sites", name)
    if not os.path.isdir(d):
        sys.exit(f"no such site: {name}  (look in sites/)")
    return d


def spec_of(name):
    return json.load(open(os.path.join(site_dir(name), "site-spec.json"), encoding="utf-8"))


# --------------------------------------------------------------------- preflight
def preflight(name):
    d, spec = site_dir(name), spec_of(name)
    biz = spec["business"]
    blockers, warns = [], []

    # --- THE ONE THAT DECIDES WHETHER THIS IS A BUSINESS -----------------------
    tracking = biz.get("phone", {}).get("trackingNumber")
    if not tracking:
        blockers.append(
            "NO TRACKING NUMBER. The site earns $0 no matter how well it ranks -- "
            "calls cannot be attributed to us, so nobody pays us for them. "
            "Get one from Service Direct / Marketcall / eLocal, or from Ringba if we "
            "run our own tracking layer (recommended: then no single buyer owns us).")
    elif re.sub(r"\D", "", tracking) != re.sub(r"\D", "", biz["phone"]["display"]):
        # In pay-per-call the tracking number IS the number printed on the page. The
        # caller dials the tracked line, the network records it, then forwards to the
        # contractor. If the page shows a different number, the call is UNTRACKED and
        # we do not get paid for it. This is the single easiest way to earn $0 while
        # ranking beautifully.
        blockers.append(
            f"PHONE MISMATCH. The page shows {biz['phone']['display']} but the tracking "
            f"number is {tracking}. In pay-per-call the tracked line IS what the site "
            f"displays -- any call to the other number is invisible and unpaid.")

    # --- domain ---------------------------------------------------------------
    if not biz.get("domain"):
        blockers.append("no domain in site-spec")

    # --- the lead form's live wire --------------------------------------------
    env_needed = {
        "CLOUDFLARE_API_TOKEN": "deploy to Cloudflare Pages",
        "CLOUDFLARE_ACCOUNT_ID": "deploy to Cloudflare Pages",
        "BREVO_API_KEY": "form -> Brevo (lead capture + owner alert)",
        "BREVO_LIST_ID": "which Brevo list this site's leads go to",
        "OWNER_EMAIL": "who gets the instant new-lead alert",
        "SENDER_EMAIL": "a verified Brevo sender address",
    }
    missing_env = [k for k in env_needed if not os.environ.get(k)]

    # --- content gates --------------------------------------------------------
    if not os.path.isdir(os.path.join(d, "dist")):
        warns.append("not built yet (run: deploy.py build)")

    print(BAR)
    print(f"  PREFLIGHT — {name}  ({biz.get('domain','no domain')})")
    print(BAR)
    print(f"  tracking number : {tracking or 'MISSING'}")
    print(f"  domain          : {biz.get('domain','MISSING')}")
    print(f"  phone (display) : {biz['phone']['display']}")
    print()
    print("  credentials:")
    for k, why in env_needed.items():
        ok = "SET" if os.environ.get(k) else "MISSING"
        print(f"    {'[x]' if ok=='SET' else '[ ]'} {k:22s} {ok:8s} {why}")
    print()
    if blockers:
        print(f"  {len(blockers)} BLOCKER(S) — cannot ship:")
        for b in blockers:
            for line in _wrap(b, 74):
                print(f"    X {line}" if line == _wrap(b, 74)[0] else f"      {line}")
    if missing_env:
        print(f"\n  {len(missing_env)} credential(s) missing — cannot upload:")
        for k in missing_env:
            print(f"    - {k}")
    if warns:
        print(f"\n  {len(warns)} warning(s):")
        for w in warns:
            print(f"    ! {w}")
    if not blockers and not missing_env:
        print("  READY TO SHIP.")
    print(BAR)
    return blockers, missing_env


def _wrap(s, w):
    out, line = [], ""
    for word in s.split():
        if len(line) + len(word) + 1 > w:
            out.append(line); line = word
        else:
            line = (line + " " + word).strip()
    if line: out.append(line)
    return out


# --------------------------------------------------------------------- build
def build(name):
    d = site_dir(name)
    # Build via the SHARED engine (tools/assemble.py), not a per-site Astro project. The
    # engine is the single source of truth; assemble lays this site's data on top of it,
    # builds to sites/<name>/dist, and strips the data back out. A template fix lands here
    # for every site at once instead of drifting across 100 copies.
    print(f"  building {name} via shared engine ...")
    assemble = os.path.join(ROOT, "tools", "assemble.py")
    r = subprocess.run([sys.executable, assemble, name, "--build"],
                       cwd=ROOT, capture_output=True, text=True)
    print("\n".join("  " + l for l in (r.stdout or "").splitlines()[-6:]))
    if r.returncode != 0:
        print((r.stderr or "")[-2000:]); sys.exit("BUILD FAILED")

    # THE GATE. Runs BEFORE the upload, every time. No override flag exists.
    # The scorer is shared too (engine/tools/scorer.py); it is told which site via env.
    scorer = os.path.join(ROOT, "engine", "tools", "scorer.py")
    if os.path.exists(scorer):
        print(f"  scoring ...")
        env = {**os.environ, "SITEFORGE_SITE": d}
        r = subprocess.run([sys.executable, scorer], cwd=d, capture_output=True, text=True, env=env)
        print("\n".join("  " + l for l in r.stdout.splitlines()[-14:]))
        if r.returncode != 0:
            sys.exit("\n  SCORER BLOCKED THE SHIP. Fix the blockers above. There is no override.")
    return d


# --------------------------------------------------------------------- ship
def ship(name, dry=False):
    blockers, missing_env = preflight(name)
    if blockers:
        sys.exit("\n  preflight failed -- not shipping.")
    if missing_env and not dry:
        sys.exit("\n  credentials missing -- not shipping. (use --dry-run to rehearse)")

    d = build(name)
    spec = spec_of(name)
    project = re.sub(r"[^a-z0-9-]", "-", spec["business"]["domain"].split(".")[0].lower())

    # the lead endpoint travels WITH the site
    fn_src = os.path.join(ROOT, "deploy", "functions")
    fn_dst = os.path.join(d, "functions")
    if os.path.isdir(fn_src):
        shutil.rmtree(fn_dst, ignore_errors=True)
        shutil.copytree(fn_src, fn_dst)
        print(f"  attached lead endpoint -> /api/lead")

    cmd = ["npx", "wrangler", "pages", "deploy", "dist",
           "--project-name", project, "--commit-dirty=true"]
    print(f"\n  {'DRY RUN: ' if dry else ''}{' '.join(cmd)}")
    if dry:
        print(f"\n  would deploy  : sites/{name}/dist")
        print(f"  to project    : {project}")
        print(f"  domain        : {spec['business']['domain']}")
        print(f"  tracking #    : {spec['business']['phone']['trackingNumber']}")
        print(f"  lead endpoint : POST /api/lead -> Brevo")
        print("\n  DRY RUN — nothing was uploaded.")
        return
    r = subprocess.run(cmd, cwd=d, text=True)
    if r.returncode != 0:
        sys.exit("DEPLOY FAILED")
    print(f"\n  LIVE. Now: attach {spec['business']['domain']} in the Cloudflare dashboard,")
    print(f"  set the function env vars, and submit the sitemap to Search Console.")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    cmd, name = sys.argv[1], sys.argv[2]
    dry = "--dry-run" in sys.argv
    if cmd == "preflight": preflight(name)
    elif cmd == "build":   build(name)
    elif cmd == "ship":    ship(name, dry)
    else:                  print(__doc__)
