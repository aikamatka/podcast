#!/usr/bin/env python3
"""Upload an episode's mp3, or the show cover, to Cloudflare R2 for our own RSS feed.

    python3 scripts/upload_episode.py <N> <episode-folder>             # upload, verify, write audio_url
    python3 scripts/upload_episode.py <N> <episode-folder> --dry-run   # show what would happen
    python3 scripts/upload_episode.py <N> --verify                     # only check the recorded URL
    python3 scripts/upload_episode.py cover [--dry-run]                # assets/kansikuva-3000.jpg
    python3 scripts/upload_episode.py ennakko <folder> [--dry-run]     # the trailer, or --verify

The trailer (ennakko.yaml → traileri) is ``aikamatka-ennakko.mp3`` in ``<folder>``; its
size must equal ``traileri.media.audio.koko_tavua``. It goes to
``jaksot/ennakko/aikamatka-ennakko.mp3`` and its URL to ``traileri.julkaisu.audio_url``.

The mp3 is ``ai-kamatka-NN.mp3`` in ``<episode-folder>`` (the Video-editori delivery that
scripts/import_episode.py read). Its size must equal ``media.audio.koko_tavua`` in
``episodes/NNN/episode.yaml``: the feed's enclosure length comes from there, so a file
re-rendered after the import fails here until the episode is imported again. It goes to
the bucket ``klippimedia.r2_bucket`` as ``jaksot/NNN/aikamatka-NNN.mp3`` (audio/mpeg), and
``julkaisu.audio_url`` becomes ``syote.media_osoite`` + key. The cover goes to
``kansi/kansikuva-<hash>.jpg``, a new name for every new image so apps refetch it, and its
URL is written to ``syote.kansikuva_url``. An object already in the bucket with the same
content (ETag = MD5) is not uploaded again.

Every URL is then checked the way Apple fetches it: HTTPS, HEAD 200 with the right type
and size, no redirect, and a byte-range request answered with 206. The URL being in this
public repo makes the file downloadable before its publish time; the feed itself waits
(scripts/build_feed.py). Exit 0 = all good, 1 = a check failed, 2 = usage or missing
credentials.

The episode folder is private: pass it as an argument, never write it into the repo.
Credentials as in scripts/r2.py.
"""

from __future__ import annotations

import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

import sources
from build_feed import COVER, TRAILER, audio_key, cover_key
from r2 import OPENER, credentials, md5, remote_etag, upload

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "aikamatka-upload-episode/1"


def check_url(url: str, ctype: str, size: int) -> list[str]:
    if not url.startswith("https://"):
        return ["not https"]
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
        with OPENER.open(req, timeout=60) as r:
            status, got_type, got = r.status, r.headers.get("Content-Type", ""), int(r.headers.get("Content-Length", -1))
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Range": "bytes=0-1"})
        with OPENER.open(req, timeout=60) as r:
            ranged = r.status
    except urllib.error.HTTPError as e:
        where = e.headers.get("Location")
        return [f"HTTP {e.code}" + (f" redirects to {where}" if where else "")]
    except urllib.error.URLError as e:
        return [f"unreachable: {e.reason}"]
    bad = []
    if status != 200:
        bad.append(f"HTTP {status}")
    if got_type.split(";")[0].strip() != ctype:
        bad.append(f"Content-Type {got_type!r}, not {ctype}")
    if got != size:
        bad.append(f"size {got}, expected {size}")
    if ranged != 206:
        bad.append(f"byte-range request gave HTTP {ranged}, not 206")
    return bad


def put(creds, bucket: str, key: str, src: Path, ctype: str) -> None:
    size = src.stat().st_size
    # content, not size: a CBR mp3 re-encoded at another gain has the very same size
    if remote_etag(creds, bucket, key) == md5(src):
        print(f"same  {key} already in the bucket")
    else:
        upload(creds, bucket, key, src, ctype)
        print(f"up    {key}  {size / 1e6:.1f} MB")


def set_cover_url(url: str) -> None:
    """Rewrite only the kansikuva_url line, so podcast.yaml keeps its comments."""
    path = ROOT / "podcast.yaml"
    text = path.read_text(encoding="utf-8")
    new, count = re.subn(r"(?m)^(  kansikuva_url: )\S+", lambda m: f'{m.group(1)}"{url}"', text)
    if count != 1:
        raise SystemExit("podcast.yaml: expected exactly one `  kansikuva_url:` line under syote")
    path.write_text(new, encoding="utf-8")


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    dry, verify_only = "--dry-run" in argv, "--verify" in argv
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    bucket, base = show["klippimedia"]["r2_bucket"], show["syote"]["media_osoite"].rstrip("/")

    if args[:1] == ["cover"]:
        key = cover_key()
        url, size = f"{base}/{key}", COVER.stat().st_size
        if dry:
            print(f"would upload {COVER.relative_to(ROOT)}  {size / 1e3:.0f} kB -> {url}\n"
                  "would set podcast.yaml syote.kansikuva_url\ndry run: nothing uploaded")
            return 0
        creds = credentials()
        if not creds:
            print("needs R2_ACCOUNT_ID, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY (env or .env)")
            return 2
        put(creds, bucket, key, COVER, "image/jpeg")
        set_cover_url(url)
        problems = check_url(url, "image/jpeg", size)
        print(f"{'ok  ' if not problems else 'FAIL'} cover  {url}  {'; '.join(problems)}")
        return 1 if problems else 0

    trailer = args[:1] == [TRAILER]
    if not args or not (args[0].isdigit() or trailer) or (len(args) < 2 and not verify_only):
        print(__doc__)
        return 2
    if trailer:
        promo = sources.load(TRAILER)
        n, ep, where = TRAILER, promo.doc.get("traileri"), "ennakko.yaml traileri"
        if not ep:
            print("FAIL ennakko.yaml has no traileri block")
            return 1
        name, fix = f"aikamatka-{TRAILER}.mp3", "record the new file's size (and kesto_s) there first"
    else:
        n = int(args[0])
        path = ROOT / "episodes" / f"{n:03d}" / "episode.yaml"
        ep, where = yaml.safe_load(path.read_text(encoding="utf-8")), f"episodes/{n:03d}/episode.yaml"
        name, fix = f"ai-kamatka-{n:02d}.mp3", "run scripts/import_episode.py again first"
    expected = int(((ep.get("media") or {}).get("audio") or {}).get("koko_tavua") or 0)
    key = audio_key(n)

    if not verify_only:
        src = Path(args[1]).expanduser() / name
        if not src.is_file():
            print(f"FAIL {src.name} not found in the folder")
            return 1
        size = src.stat().st_size
        if size != expected:
            print(f"FAIL {src.name} is {size} bytes but {where} media.audio.koko_tavua is {expected}: {fix}")
            return 1
        url = f"{base}/{key}"
        if dry:
            print(f"would upload {src.name}  {size / 1e6:.1f} MB -> {url}\n"
                  f"would set {where} julkaisu.audio_url\ndry run: nothing uploaded")
            return 0
        creds = credentials()
        if not creds:
            print("needs R2_ACCOUNT_ID, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY (env or .env)")
            return 2
        put(creds, bucket, key, src, "audio/mpeg")
        ep["julkaisu"] = ep.get("julkaisu") or {}
        ep["julkaisu"]["audio_url"] = url
        if trailer:
            promo.save()
        else:
            path.write_text(yaml.safe_dump(ep, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")

    url = (ep.get("julkaisu") or {}).get("audio_url") or ""
    problems = check_url(url, "audio/mpeg", expected)
    print(f"{'ok  ' if not problems else 'FAIL'} {'trailer' if trailer else f'episode {n}'}  {url or '(no audio_url)'}  {'; '.join(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
