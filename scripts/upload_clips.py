#!/usr/bin/env python3
"""Upload an episode's vertical clips to Cloudflare R2 and record their public URLs.

    python3 scripts/upload_clips.py <N> <clip-folder>             # upload, verify, write video_url
    python3 scripts/upload_clips.py <N> <clip-folder> --dry-run   # show what would happen
    python3 scripts/upload_clips.py <N> --verify                  # only HEAD-check recorded URLs

For each ``episodes/NNN/episode.yaml`` → ``klipit[].tiedosto`` the file is looked up in
``<clip-folder>`` (or its ``someklipit/`` subfolder), uploaded to the bucket in
``podcast.yaml`` → ``klippimedia`` as ``klipit/NNN/<tiedosto>`` with type video/mp4, and
``klipit[].video_url`` is set. A clip already in the bucket with the same size is not
uploaded again. Every URL is then checked the way Buffer will fetch it: HEAD must return
200, ``video/mp4``, no redirect, and a size under 1 GB. Exit 0 = all good, 1 = a check
failed, 2 = usage or missing credentials.

The clip folder is private: pass it as an argument, never write it into the repo.
Credentials ``R2_ACCOUNT_ID``, ``R2_ACCESS_KEY_ID`` and ``R2_SECRET_ACCESS_KEY`` come from
the environment (GitHub Secrets in CI) or ``.env`` in the repo root (git-ignored); the
S3 calls are in scripts/r2.py.
"""

from __future__ import annotations

import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

from r2 import OPENER, credentials, remote_size, upload

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 1_000_000_000  # Buffer's video limit
USER_AGENT = "aikamatka-upload-clips/1"


def check_url(url: str) -> list[str]:
    """What Buffer needs from a media URL; empty list = fine."""
    if not url.startswith("https://"):
        return ["not https"]
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with OPENER.open(req, timeout=60) as r:
            status, ctype, size = r.status, r.headers.get("Content-Type", ""), int(r.headers.get("Content-Length", -1))
    except urllib.error.HTTPError as e:
        where = e.headers.get("Location")
        return [f"HTTP {e.code}" + (f" redirects to {where}" if where else "")]
    except urllib.error.URLError as e:
        return [f"unreachable: {e.reason}"]
    bad = []
    if status != 200:
        bad.append(f"HTTP {status}")
    if ctype.split(";")[0].strip() != "video/mp4":
        bad.append(f"Content-Type {ctype!r}, not video/mp4")
    if not 0 < size < MAX_BYTES:
        bad.append(f"size {size} not under 1 GB")
    return bad


def find_clip(folder: Path, name: str) -> Path | None:
    for p in (folder / name, folder / "someklipit" / name):
        if p.is_file():
            return p
    return None


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    dry, verify_only = "--dry-run" in argv, "--verify" in argv
    if not args or not args[0].isdigit() or (len(args) < 2 and not verify_only):
        print(__doc__)
        return 2
    n = int(args[0])
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    conf = show["klippimedia"]
    bucket, base = conf["r2_bucket"], conf["julkinen_osoite"].rstrip("/")
    path = ROOT / "episodes" / f"{n:03d}" / "episode.yaml"
    ep = yaml.safe_load(path.read_text(encoding="utf-8"))
    clips = ep.get("klipit") or []

    if not verify_only:
        folder = Path(args[1]).expanduser()
        creds = None if dry else credentials()
        if not dry and not creds:
            print("needs R2_ACCOUNT_ID, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY (env or .env)")
            return 2
        for i, clip in enumerate(clips, 1):
            src = find_clip(folder, clip["tiedosto"])
            if not src:
                print(f"FAIL clip {i}: {clip['tiedosto']} not found in the clip folder")
                return 1
            size = src.stat().st_size
            if size >= MAX_BYTES:
                print(f"FAIL clip {i}: {size} bytes, Buffer takes under 1 GB")
                return 1
            key = f"klipit/{n:03d}/{clip['tiedosto']}"
            url = f"{base}/{urllib.parse.quote(key)}"
            if dry:
                print(f"would upload clip {i}  {size / 1e6:6.1f} MB  -> {url}")
                continue
            if remote_size(creds, bucket, key) == size:
                print(f"same  clip {i}  already in the bucket")
            else:
                upload(creds, bucket, key, src, "video/mp4")
                print(f"up    clip {i}  {size / 1e6:6.1f} MB")
            clip["video_url"] = url
        if dry:
            print("dry run: nothing uploaded, episode.yaml unchanged")
            return 0
        path.write_text(yaml.safe_dump(ep, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")

    bad = 0
    for i, clip in enumerate(clips, 1):
        problems = check_url(clip.get("video_url") or "")
        bad += bool(problems)
        print(f"{'ok  ' if not problems else 'FAIL'} clip {i}  {clip.get('video_url')}  {'; '.join(problems)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
