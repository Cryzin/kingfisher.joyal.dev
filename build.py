#!/usr/bin/env python3
"""Render src/ into dist/ with plain string templating. Standard library only.

Usage:  python3 build.py [--config site.json] [--strict] [--downloads downloads]

Installers go in downloads/ with the version in the file name, for example
Kingfisher-1.0.apk. The build writes dist/downloads/latest.json from that folder and the
download section of the page reads it, so a new APK needs no page edit.
Optional: downloads/notes-1.0.txt, one release note per line.

--strict (used in CI) fails the build when a required setting is empty or a
template token is left unresolved.
"""
import argparse, datetime, hashlib, html, json, pathlib, re, shutil, subprocess, sys
from urllib.parse import quote

ROOT = pathlib.Path(__file__).parent
SRC, DIST = ROOT / "src", ROOT / "dist"
TEXT = {".html", ".xml", ".txt", ".css", ".js", ".svg"}
REQUIRED = ["domain"]


def render(text, ctx, partials):
    # partials first, repeatedly, so partials may use tokens and blocks
    for _ in range(4):
        text = re.sub(r"\{\{>\s*([\w-]+)\s*\}\}", lambda m: partials[m.group(1)], text)
    # conditional blocks: {{#name}}...{{/name}} shown when set, {{^name}}...{{/name}} when empty
    def block(sign, keep_when_set):
        pat = re.compile(r"\{\{" + sign + r"([\w]+)\}\}(.*?)\{\{/\1\}\}", re.S)
        while True:
            m = pat.search(text_box[0])
            if not m:
                break
            on = bool(ctx.get(m.group(1)))
            body = m.group(2) if on == keep_when_set else ""
            text_box[0] = text_box[0][: m.start()] + body + text_box[0][m.end():]
    text_box = [text]
    block("#", True)
    block(r"\^", False)
    text = text_box[0]
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(ctx[m.group(1)]) if m.group(1) in ctx else m.group(0), text)


VERSION = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?(?:-(?:alpha|beta|rc)[0-9.]*)?")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def commit_date(p):
    """Release day (UTC) from the file's last commit, else its modified time."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cI", "--", str(p)], cwd=ROOT,
                             capture_output=True, text=True).stdout.strip()
        if out:
            return datetime.datetime.fromisoformat(out).astimezone(datetime.timezone.utc).date().isoformat()
    except Exception:
        pass
    return datetime.datetime.fromtimestamp(p.stat().st_mtime, datetime.timezone.utc).date().isoformat()


def build_manifest(src_dir, out_dir):
    """Copy the APKs into out_dir and write latest.json next to them."""
    out_dir.mkdir(parents=True, exist_ok=True)
    releases = {}
    for p in sorted(src_dir.glob("*.apk")):
        m = VERSION.search(p.name)
        if not m:
            print(f"skipped (no version like 1.0 or 1.0.1 in the name): {p.name}", file=sys.stderr)
            continue
        ver = m.group(0)
        if ver in releases:
            print(f"warning: more than one APK for {ver}, using {p.name}", file=sys.stderr)
        shutil.copy2(p, out_dir / p.name)
        releases[ver] = {
            "key": tuple(int(x or 0) for x in m.groups()),
            "file": {"name": p.name, "url": "downloads/" + quote(p.name), "size": p.stat().st_size, "sha256": sha256(p)},
            "date": commit_date(p),
        }
    out = []
    for ver, r in sorted(releases.items(), key=lambda kv: kv[1]["key"], reverse=True):
        notes = []
        nf = src_dir / f"notes-{ver}.txt"
        if nf.exists():
            notes = [l.strip() for l in nf.read_text(encoding="utf-8").splitlines() if l.strip()]
        out.append({"version": ver, "date": r["date"], "notes": notes, "file": r["file"]})
    (out_dir / "latest.json").write_text(json.dumps({"releases": out}, indent=2) + "\n")
    return len(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "site.json"))
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--downloads", default=str(ROOT / "downloads"))
    a = ap.parse_args()

    cfg = json.loads(pathlib.Path(a.config).read_text())
    cfg = {k: (v.strip() if isinstance(v, str) else v) for k, v in cfg.items()}
    if cfg.get("app_repo"):
        cfg["app_repo"] = cfg["app_repo"].rstrip("/")
    missing = [k for k in REQUIRED if not cfg.get(k)]
    if missing:
        msg = "site.json needs a value for: " + ", ".join(missing)
        if a.strict:
            sys.exit("error: " + msg)
        print("warning: " + msg, file=sys.stderr)
    for k in ("app_repo",):
        if cfg.get(k) and not cfg[k].startswith("https://"):
            sys.exit(f"error: {k} must start with https://")
    if cfg.get("contact_email") and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", cfg["contact_email"]):
        sys.exit("error: contact_email does not look like an email address")

    today = datetime.date.today()
    ctx = dict(cfg)
    ctx.update(year=today.year, date_iso=today.isoformat(), date=today.strftime("%B %d, %Y").replace(" 0", " "))
    ctx["licenses_text"] = html.escape((SRC / "licenses.txt").read_text(encoding="utf-8"))

    partials = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "partials").glob("*.html")}

    if DIST.exists():
        shutil.rmtree(DIST)
    left = []
    for f in sorted(SRC.rglob("*")):
        if f.is_dir() or "partials" in f.relative_to(SRC).parts:
            continue
        out = DIST / f.relative_to(SRC)
        out.parent.mkdir(parents=True, exist_ok=True)
        if f.suffix in TEXT and f.name != "licenses.txt":
            t = render(f.read_text(encoding="utf-8"), ctx, partials)
            left += [(str(f.relative_to(SRC)), m) for m in re.findall(r"\{\{[^}]*\}\}", t)]
            out.write_text(t, encoding="utf-8")
        else:
            shutil.copy2(f, out)
    if left:
        msg = "unresolved template tokens: " + ", ".join(sorted({f"{n}:{t}" for n, t in left}))
        if a.strict:
            sys.exit("error: " + msg)
        print("warning: " + msg, file=sys.stderr)
    n = build_manifest(pathlib.Path(a.downloads), DIST / "downloads")
    print(f"found {n} release(s) in {a.downloads}")
    print(f"built {sum(1 for p in DIST.rglob('*') if p.is_file())} files into {DIST}")


if __name__ == "__main__":
    main()
