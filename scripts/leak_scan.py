#!/usr/bin/env python3
"""Fail if anything private is about to go public. Run before every push; CI runs it too.

    python3 scripts/leak_scan.py            # files git would commit + full commit history

Looks for: local paths (home folders, Windows user folders, cloud-sync folders, work
folders), e-mail addresses other than the allow-listed ones, token- and key-shaped
strings and secret assignments, credentials files (.env, keys, OAuth json), internal notes
files, media files, and metadata in images (parsed and raw bytes). Also checks every
commit's author/committer e-mail and message, and every line ever added in any commit.
Exit 1 on any finding. GitHub secret scanning with push protection is on as a second net.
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
    # also BUFFER_API_KEY=..., R2_SECRET_ACCESS_KEY=... (no word boundary after "_")
    "secret assignment": re.compile(
        r"(?i)(?<![A-Za-z0-9])[A-Za-z0-9_]*(api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?[A-Za-z0-9/_+=-]{16,}"
    ),
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# noreply@github.com is the committer of every merge or edit made in GitHub's web UI;
# support@github.com is in the Signed-off-by line of every Dependabot commit;
# aikamatka-podcast@proton.me is the podcast's shared address, public in the feed by design
EMAIL_OK = re.compile(r"@(example\.(org|com)|users\.noreply\.github\.com|anthropic\.com)$"
                      r"|^(noreply|support)@github\.com$|^aikamatka-podcast@proton\.me$")
MEDIA = {".mp4", ".mp3", ".wav", ".mov", ".mkv", ".m4a", ".m4v", ".webm", ".flac", ".ogg", ".aac"}
# files that hold credentials by their nature, whatever is in them
SECRET_FILE = re.compile(r"(^|/)(\.env(\..*)?|.*\.pem|.*\.key|client_secret.*\.json|token.*\.json|credentials.*\.json)$")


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

    rel = p.relative_to(ROOT)
    try:
        with Image.open(p) as im:
            exif = im.getexif()
            extra = {k: v for k, v in im.info.items() if k not in ("jfif", "jfif_version", "jfif_unit", "jfif_density", "dpi", "gamma", "progressive", "progression", "adobe", "adobe_transform")}
    except Exception as e:  # noqa: BLE001 - an unreadable image is checked by hand
        return [f"{rel}: cannot read image ({e}), check by hand"]
    # metadata segments Pillow does not surface still hold plain text: scan the raw bytes too
    out = [f for f in scan_text(f"{rel} (bytes)", p.read_bytes().decode("latin-1"))
           if ": token:" in f or ": local path:" in f or ": internal notes:" in f or ": e-mail:" in f]
    if len(exif):
        out.append(f"{p.relative_to(ROOT)}: EXIF metadata ({len(exif)} tags), re-save without it")
    if extra:
        out.append(f"{p.relative_to(ROOT)}: image metadata {sorted(extra)}")
    return out


def scan_history() -> list[str]:
    """Every line ever added in any commit, so a secret committed and then deleted is still
    found (it stays public in the history until the history is rewritten)."""
    log = subprocess.run(
        ["git", "log", "--all", "-p", "--no-ext-diff", "--no-color", "--format=\x01%H",
         "--", ".", f":!{SELF.relative_to(ROOT)}"],
        cwd=ROOT, capture_output=True, text=True, errors="replace",
    ).stdout
    found, sha, fname = [], "", ""
    for line in log.splitlines():
        if line.startswith("\x01"):
            sha = line[1:9]
        elif line.startswith("+++ "):
            fname = line[6:] if line.startswith("+++ b/") else line[4:]
            if SECRET_FILE.search(fname):
                found.append(f"commit {sha}: credentials file {fname} in history")
        elif line.startswith("+"):
            found += scan_text(f"commit {sha} {fname}", line[1:])
    return sorted(set(found))


def main() -> int:
    findings = []
    for p in files():
        rel = p.relative_to(ROOT)
        if not p.is_file():
            continue
        if SECRET_FILE.search(str(rel)):
            findings.append(f"{rel}: credentials file, never commit it")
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
    findings += scan_history()
    for f in findings:
        print("FAIL", f)
    print(f"leak scan: {len(findings)} findings")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
