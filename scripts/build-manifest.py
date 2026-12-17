#!/usr/bin/env python3
"""Builds downloads/latest.json from the APK files in downloads/.

Drop each release in downloads/ with the version in the name, for example:
    Kingfisher-1.2.apk
The site shows the highest version as the latest and lists older ones.
The release date is the day the APK was last committed (US Central time), so nothing is typed by hand.

Optional file in downloads/:
    notes-1.2.txt   one release note per line, shown under the download button
"""
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DL = ROOT / "downloads"
VERSION = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?(?:-(?:alpha|beta|rc)[0-9.]*)?")

try:
    from zoneinfo import ZoneInfo
    CENTRAL = ZoneInfo("America/Chicago")  # CST in winter, CDT in summer
except Exception:
    CENTRAL = datetime.timezone(datetime.timedelta(hours=-6))  # CST


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def commit_date(p):
    """The release date as a calendar day in US Central time, from the file's last commit."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cI", "--", str(p)], cwd=ROOT,
                             capture_output=True, text=True).stdout.strip()
        if out:
            return datetime.datetime.fromisoformat(out).astimezone(CENTRAL).date().isoformat()
    except Exception:
        pass
    return datetime.datetime.fromtimestamp(p.stat().st_mtime, CENTRAL).date().isoformat()


def main():
    DL.mkdir(exist_ok=True)
    releases = {}
    for p in sorted(DL.rglob("*.apk")):
        if not p.is_file():
            continue
        m = VERSION.search(p.name)
        if not m:
            print(f"skipped (no version like 1.2 or 1.2.1 in the name): {p.name}", file=sys.stderr)
            continue
        ver = m.group(0)
        key = tuple(int(x or 0) for x in m.groups())
        if ver in releases:
            print(f"warning: more than one APK for {ver}, using {p.name}", file=sys.stderr)
        releases[ver] = {
            "key": key,
            "date": commit_date(p),
            "file": {
                "name": p.name,
                "url": quote(p.relative_to(ROOT).as_posix()),
                "size": p.stat().st_size,
                "sha256": sha256(p),
            },
        }

    out = []
    for ver, r in sorted(releases.items(), key=lambda kv: kv[1]["key"], reverse=True):
        notes = []
        for nf in DL.rglob(f"notes-{ver}.txt"):
            notes = [l.strip() for l in nf.read_text().splitlines() if l.strip()]
        out.append({"version": ver, "date": r["date"], "notes": notes, "file": r["file"]})

    (DL / "latest.json").write_text(json.dumps({"releases": out}, indent=2) + "\n")
    print(f"wrote downloads/latest.json with {len(out)} release(s)")


if __name__ == "__main__":
    main()
