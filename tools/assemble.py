#!/usr/bin/env python
"""
ASSEMBLE — build any site from the ONE shared engine + that site's data.

    python tools/assemble.py <site>           # assemble only (into sites/<site>/.build)
    python tools/assemble.py <site> --build   # assemble + astro build -> sites/<site>/dist

WHY THIS EXISTS
---------------
The engine (src/*.astro, src/lib, tools/*.py) was COPIED into every site directory. After
exactly two sites, 5 of 6 engine files had already DIVERGED — the vegas fix for the broken
lead form never reached racine. At 100 sites, every fix would have to be applied 100 times
and every new bug would propagate 100 times. That is not a factory; it is 100 forks.

So there is now ONE canonical engine/ and each site holds ONLY its own data:

    engine/                     the shared code — the single source of truth
      src/{components,layouts,lib,pages,styles}
      tools/{generate,ledger,scorer,images,...}.py
      astro.config.mjs · package.json · tsconfig.json

    sites/<name>/               DATA ONLY — nothing the engine defines
      site-spec.json            the parametric knobs for this site
      content/pages/*.json      the generated, oracle-checked page copy
      facts/                    the fact ledger for this site
      public/                   per-site assets (images, robots, favicon)

A build temporarily lays one site's data over the shared engine, builds to that site's
dist directory, and removes the transient data. A cross-process lock serializes this short
assembly/build phase so parallel generation jobs can never mix two sites' specs or assets.
Fix a component once in engine/ and every site gets it on its next build.
"""
import contextlib, json, os, shutil, subprocess, sys, io, time

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")


def _mirror(src, dst):
    """Copy a tree, replacing dst. (Symlinks are fragile on Windows; copying 12 small
    Astro files per build is cheap and bulletproof.)"""
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


# The transient data we lay INTO engine/ for a build, then remove to restore it clean.
_TRANSIENT = [
    os.path.join(ENGINE, "src", "content"),
    os.path.join(ENGINE, "site-spec.json"),
    os.path.join(ENGINE, "public"),
]


def _clean_engine():
    for p in _TRANSIENT:
        if os.path.islink(p) or os.path.isfile(p):
            os.remove(p)
        elif os.path.isdir(p):
            shutil.rmtree(p)


def _build_site_unlocked(site):
    """
    Build IN engine/ (which has the real node_modules — symlinking node_modules breaks
    Vite resolution on Windows). Lay the site's data on top of the shared engine, build to
    the SITE's dist/, then strip the data back out so engine/ stays a clean source tree.
    Serial by construction: only ever one site's data in engine/ at a time. Builds are
    ~1.5s, so 100 sites serial is a couple of minutes — and generation (the expensive
    part) parallelizes separately, upstream of this.
    """
    sdir = os.path.join(ROOT, "sites", site)
    if not os.path.isdir(sdir):
        sys.exit(f"no such site: {site}")
    content_src = os.path.join(sdir, "content", "pages")
    if not os.path.isdir(content_src):
        sys.exit(f"{site}: no content/pages/ — has this site been generated yet?")

    _clean_engine()
    try:
        # site content -> engine/src/content/pages (where [slug].astro's glob resolves it)
        content_dst = os.path.join(ENGINE, "src", "content", "pages")
        os.makedirs(content_dst, exist_ok=True)
        n = 0
        for f in os.listdir(content_src):
            if f.endswith(".json"):
                shutil.copyfile(os.path.join(content_src, f), os.path.join(content_dst, f))
                n += 1
        # Ledger-fed headline stats (engine/tools/stats.py) live beside content/pages. Lay it
        # one level up (src/content/stats.json) where lib/stats.ts globs it. Absent = no strip.
        stats_src = os.path.join(sdir, "content", "stats.json")
        if os.path.isfile(stats_src):
            shutil.copyfile(stats_src, os.path.join(ENGINE, "src", "content", "stats.json"))
        # spec (src/lib/site.ts imports ../../site-spec.json)
        shutil.copyfile(os.path.join(sdir, "site-spec.json"),
                        os.path.join(ENGINE, "site-spec.json"))
        # public assets = shared brand (mascots, favicon) laid down for EVERY site, with the
        # site's own public overlaid on top so a site can override any brand file. The engine
        # hardcodes /img/mascot-*.webp and /favicon.svg on every page; keeping those as ONE
        # shared copy (engine/brand/) instead of duplicating them into all 100 sites is the
        # same single-source-of-truth reason the engine itself is shared.
        pub_dst = os.path.join(ENGINE, "public")
        brand = os.path.join(ENGINE, "brand")
        pub_src = os.path.join(sdir, "public")
        if os.path.isdir(brand):
            _mirror(brand, pub_dst)                                    # shared brand first
            if os.path.isdir(pub_src):
                shutil.copytree(pub_src, pub_dst, dirs_exist_ok=True)  # site overrides on top
        elif os.path.isdir(pub_src):
            _mirror(pub_src, pub_dst)

        print(f"  assembled {site}: shared engine + {n} pages")
        if "--build" not in sys.argv and "--build-only" not in sys.argv:
            return n

        dist = os.path.join(sdir, "dist")
        r = subprocess.run(["npx", "astro", "build", "--outDir", dist],
                           cwd=ENGINE, shell=True, capture_output=True, text=True)
        if r.returncode != 0:
            print("\n".join((r.stdout or "").splitlines()[-6:]))
            print((r.stderr or "")[-1500:]); sys.exit("BUILD FAILED")
        pages = len([1 for _, _, fs in os.walk(dist) for f in fs if f == "index.html"])
        print(f"  built {pages} pages -> sites/{site}/dist")
        return n
    finally:
        _clean_engine()          # always restore engine to a clean source tree


@contextlib.contextmanager
def _assembly_lock():
    """Cross-process queue for the engine paths shared by every site build."""
    path = os.path.join(ROOT, ".siteforge-assemble.lock")
    timeout = float(os.environ.get("SITEFORGE_ASSEMBLE_LOCK_TIMEOUT", "900"))
    deadline = time.monotonic() + timeout
    fh = open(path, "a+b")
    acquired = False
    try:
        if os.path.getsize(path) == 0:
            fh.write(b"0"); fh.flush()
        fh.seek(0)
        if os.name == "nt":
            import msvcrt
            while not acquired:
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    acquired = True
                except OSError:
                    if time.monotonic() >= deadline:
                        raise TimeoutError(f"timed out waiting {timeout:g}s for the SiteForge assembly lock")
                    time.sleep(0.2)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            acquired = True
        yield
    finally:
        if acquired:
            fh.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        fh.close()


def build_site(site):
    with _assembly_lock():
        return _build_site_unlocked(site)


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    build_site(sys.argv[1])


if __name__ == "__main__":
    main()
