#!/usr/bin/env python3
"""Fail if anything private is about to go public. Run before every push; CI runs it too.

    python3 scripts/leak_scan.py            # files git would commit + full commit history

Looks for: local paths (home folders, Windows user folders, cloud-sync folders, work
folders), e-mail addresses other than the allow-listed ones, token- and key-shaped
strings, internal notes files, media files, and metadata in images. Also checks every
commit's author/committer e-mail and message. Exit 1 on any finding.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()

PATTERNS = {
    "local path": re.compile(r"/home/[a-z]|/Users/[A-Za-z]|[A-Z]:\\\\?Users|~/(work|Dropbox|code)\b"),
    "cloud folder": re.compile(r"\bDropbox\b|\bOneDrive\b|Google Drive|\bPolitiikka\b", re.I),
    "internal notes": re.compile(r"_huomiot\b"),
    "token": re.compile(
        r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}"
        r"|xox[abpr]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|ya29\.[A-Za-z0-9_-]{20,}"
        r"|1//0[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}"
    ),
    "secret assignment": re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?[A-Za-z0-9/_+=-]{16,}"),
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_OK = re.compile(r"@(example\.(org|com)|users\.noreply\.github\.com|anthropic\.com)$")
MEDIA = {".mp4", ".mp3", ".wav", ".mov", ".mkv", ".m4a"}


def files() -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT,
                         check=True, capture_output=True, text=True).stdout
    return [ROOT / p for p in out.split("\0") if p]


def scan_text(label: str, text: str) -> list[str]:
    found = []
    for name, rx in PATTERNS.items():
        for m in rx.finditer(text):
            found.append(f"{label}: {name}: {m.group(0)[:40]!r}")
    for m in EMAIL.finditer(text):
        if not EMAIL_OK.search(m.group(0)):
            found.append(f"{label}: e-mail: {m.group(0)!r}")
    return found


def scan_image(p: Path) -> list[str]:
    from PIL import Image

    with Image.open(p) as im:
        exif = im.getexif()
        extra = {k: v for k, v in im.info.items() if k not in ("jfif", "jfif_version", "jfif_unit", "jfif_density", "dpi", "gamma", "progressive", "progression", "adobe", "adobe_transform")}
    out = []
    if len(exif):
        out.append(f"{p.relative_to(ROOT)}: EXIF metadata ({len(exif)} tags), re-save without it")
    if extra:
        out.append(f"{p.relative_to(ROOT)}: image metadata {sorted(extra)}")
    return out


def main() -> int:
    findings = []
    for p in files():
        rel = p.relative_to(ROOT)
        if not p.is_file():
            continue
        if p.suffix.lower() in MEDIA:
            findings.append(f"{rel}: media file in git (host it elsewhere)")
            continue
        if p.suffix.lower() in (".png", ".jpg", ".jpeg"):
            findings += scan_image(p)
            continue
        if p.resolve() == SELF:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            findings.append(f"{rel}: binary file, check by hand")
            continue
        findings += scan_text(str(rel), text)
    log = subprocess.run(["git", "log", "--all", "--format=%H%x00%ae%x00%ce%x00%B%x1e"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    for entry in filter(str.strip, log.split("\x1e")):
        sha, ae, ce, msg = entry.strip().split("\x00", 3)
        for e in {ae, ce}:
            if not EMAIL_OK.search(e):
                findings.append(f"commit {sha[:8]}: author/committer e-mail {e!r}")
        findings += scan_text(f"commit {sha[:8]} message", msg)
    for f in findings:
        print("FAIL", f)
    print(f"leak scan: {len(findings)} findings")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
