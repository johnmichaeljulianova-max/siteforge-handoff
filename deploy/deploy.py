#!/usr/bin/env python
"""
DEPLOY — the last mile. Static site -> live, earning.

    python deploy/deploy.py preflight <site>     # what's missing? (no creds needed)
    python deploy/deploy.py build     <site>     # build + score (gates the ship)
    python deploy/deploy.py ship      <site>     # build, score, upload, wire the form
    python deploy/deploy.py ship      <site> --dry-run
    python deploy/deploy.py wire      <site>     # CF API: push function env vars + attach domain
    python deploy/deploy.py wire      <site> --dry-run

THE ORDER MATTERS. The scorer runs BEFORE the upload, always. A site that fails
COMPLIANCE, INTEGRITY or GROUNDING does not get shipped -- there is no override flag,
because the whole point of a gate is that you cannot argue with it at 2am.

THE ROUTING RULE THAT MATTERS MOST:
  An owned operator needs a real direct phone route. A lead-sale site needs an
  attributable tracking route. Preflight hard-fails when the configured model cannot
  receive the call.
"""
import json, os, re, subprocess, sys, io, shutil

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import factory_policy
factory_policy.load_repo_env()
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
    for error in factory_policy.validate_spec(spec):
        blockers.append("BUSINESS PROFILE: " + error)
    operating = factory_policy.operating_model(spec)
    monetization = factory_policy.monetization_model(spec)

    # Contact routing depends on monetization, not on an assumed affiliate model.
    phone = biz.get("phone", {})
    tracking = phone.get("trackingNumber")
    direct = phone.get("tel") or (phone.get("href") if str(phone.get("href", "")).startswith("tel:") else None)
    if monetization == "lead_sale":
        if not tracking:
            blockers.append("Lead-sale site has no tracking number; calls cannot be attributed or routed.")
        elif re.sub(r"\D", "", tracking) != re.sub(r"\D", "", phone.get("display", "")):
            blockers.append("Displayed phone does not match the configured tracking number.")
    else:
        if not direct:
            blockers.append("Licensed operator has no direct tel phone route in site-spec.")
        if monetization == "hybrid" and not tracking:
            warns.append("Hybrid site has no tracking number; direct calls work, but referral attribution is disabled.")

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
    print(f"  operating model : {operating}")
    print(f"  monetization    : {monetization}")
    print(f"  tracking number : {tracking or 'not required'}")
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
    if not dry and os.path.isdir(fn_src):
        shutil.rmtree(fn_dst, ignore_errors=True)
        shutil.copytree(fn_src, fn_dst)
        print(f"  attached lead endpoint -> /api/lead")

    # --branch main forces a PRODUCTION deployment (the project's production branch). Without
    # it, wrangler infers the branch from git and may publish a PREVIEW, leaving the live
    # <project>.pages.dev + custom domain pointing at an older production build.
    cmd = ["npx", "wrangler", "pages", "deploy", "dist",
           "--project-name", project, "--branch", "main", "--commit-dirty=true"]
    print(f"\n  {'DRY RUN: ' if dry else ''}{' '.join(cmd)}")
    if dry:
        print(f"\n  would deploy  : sites/{name}/dist")
        print(f"  to project    : {project}")
        print(f"  domain        : {spec['business']['domain']}")
        model = factory_policy.monetization_model(spec)
        phone = spec["business"]["phone"]
        route = phone.get("trackingNumber") if model == "lead_sale" else (phone.get("tel") or phone.get("href"))
        print(f"  phone route   : {route or 'MISSING'}")
        print(f"  lead endpoint : POST /api/lead -> Brevo")
        print("\n  DRY RUN — nothing was uploaded.")
        return
    # shell=True: on Windows `npx` is npx.cmd and CreateProcess can't find it without the
    # shell (same reason assemble.py shells out for the astro build).
    r = subprocess.run(" ".join(cmd), cwd=d, text=True, shell=True)
    if r.returncode != 0:
        sys.exit("DEPLOY FAILED")
    print(f"\n  LIVE. Now: attach {spec['business']['domain']} in the Cloudflare dashboard,")
    print(f"  set the function env vars, and submit the sitemap to Search Console.")


# --------------------------------------------------------------------- wire
def _cf(method, path, body=None):
    """One Cloudflare API call. Returns (ok, parsed-or-error). Never raises."""
    import urllib.request, urllib.error
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    req = urllib.request.Request(
        "https://api.cloudflare.com/client/v4" + path, method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req) as r:
            return True, json.load(r)
    except urllib.error.HTTPError as e:
        return False, e.read().decode("utf-8", "replace")[:300]
    except Exception as e:
        return False, str(e)


def wire(name, dry=False):
    """Wire the last mile via the Cloudflare API (domain lives in the same account with CF
    Registrar): push the lead function's env vars to the Pages project, then attach the custom
    domain. Isolated from ship() and fully guarded -- a failed call prints the manual dashboard
    step instead of breaking anything. Run AFTER `ship` (the project must exist), then re-ship
    once so the env vars apply to the live function."""
    spec = spec_of(name)
    domain = spec["business"]["domain"]
    project = re.sub(r"[^a-z0-9-]", "-", domain.split(".")[0].lower())
    acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    token = os.environ.get("CLOUDFLARE_API_TOKEN")

    env_vars = {}
    for k in ("BREVO_API_KEY", "BREVO_LIST_ID", "OWNER_EMAIL", "SENDER_EMAIL", "TURNSTILE_SECRET"):
        if os.environ.get(k):
            env_vars[k] = {"type": "secret_text", "value": os.environ[k]}
    env_vars["SITE_NAME"] = {"type": "plain_text", "value": domain}

    print(BAR); print(f"  WIRE — {name}  (Cloudflare Pages project: {project})"); print(BAR)
    print(f"  custom domain : {domain}")
    print(f"  env vars      : {', '.join(sorted(env_vars))}  (secret values hidden)")
    if dry:
        print("\n  DRY RUN — would PATCH the project's production env vars, then POST the custom")
        print("  domain. Nothing was sent.")
        return
    if not (acct and token):
        sys.exit("  need CLOUDFLARE_API_TOKEN + CLOUDFLARE_ACCOUNT_ID (uncomment them in .env)")

    ok, resp = _cf("PATCH", f"/accounts/{acct}/pages/projects/{project}",
                   {"deployment_configs": {"production": {"env_vars": env_vars}}})
    print(f"  env vars      : {'set OK' if ok else 'FAILED -> set them in the Pages dashboard: ' + str(resp)}")

    ok, resp = _cf("POST", f"/accounts/{acct}/pages/projects/{project}/domains", {"name": domain})
    already = (not ok) and "already" in str(resp).lower()
    print(f"  custom domain : {'attached OK' if ok else ('already attached OK' if already else 'FAILED -> add it in the dashboard: ' + str(resp))}")
    print(f"\n  Re-deploy so the env vars reach the live function:  python deploy/deploy.py ship {name}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    cmd, name = sys.argv[1], sys.argv[2]
    dry = "--dry-run" in sys.argv
    if cmd == "preflight":
        blockers, missing_env = preflight(name)
        sys.exit(1 if blockers or missing_env else 0)
    elif cmd == "build":   build(name)
    elif cmd == "ship":    ship(name, dry)
    elif cmd == "wire":    wire(name, dry)
    else:                  print(__doc__); sys.exit(1)
