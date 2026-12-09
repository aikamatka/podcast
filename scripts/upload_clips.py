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
the environment (GitHub Secrets in CI) or ``.env`` in the repo root (git-ignored). The
S3-compatible upload is signed here with the standard library (AWS SigV4), no SDK.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 1_000_000_000  # Buffer's video limit
USER_AGENT = "aikamatka-upload-clips/1"
CREDS = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # a redirect becomes an HTTPError (3xx)
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def credentials() -> dict[str, str] | None:
    vals = {k: os.environ.get(k, "") for k in CREDS}
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() in vals and not vals[k.strip()]:
                vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals if all(vals.values()) else None


def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()


def s3_request(creds: dict, method: str, bucket: str, key: str, body=None, length: int = 0,
               content_type: str | None = None) -> urllib.request.Request:
    """A SigV4-signed request to R2's S3 API (region ``auto``, unsigned payload)."""
    host = f"{creds['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com"
    path = "/" + urllib.parse.quote(f"{bucket}/{key}", safe="/-_.~")
    now = datetime.now(timezone.utc)
    amz_date, day = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d")
    headers = {"host": host, "x-amz-content-sha256": "UNSIGNED-PAYLOAD", "x-amz-date": amz_date}
    if content_type:
        headers["content-type"] = content_type
    names = sorted(headers)
    canonical = "\n".join([method, path, "", *(f"{h}:{headers[h]}" for h in names), "",
                           ";".join(names), "UNSIGNED-PAYLOAD"])
    scope = f"{day}/auto/s3/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()])
    k = _sign(("AWS4" + creds["R2_SECRET_ACCESS_KEY"]).encode(), day)
    for part in ("auto", "s3", "aws4_request"):
        k = _sign(k, part)
    sig = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    headers["authorization"] = (f"AWS4-HMAC-SHA256 Credential={creds['R2_ACCESS_KEY_ID']}/{scope}, "
                                f"SignedHeaders={';'.join(names)}, Signature={sig}")
    if body is not None:
        headers["content-length"] = str(length)
    return urllib.request.Request(f"https://{host}{path}", data=body, method=method, headers=headers)


def remote_size(creds: dict, bucket: str, key: str) -> int | None:
    try:
        with OPENER.open(s3_request(creds, "HEAD", bucket, key), timeout=60) as r:
            return int(r.headers.get("Content-Length", -1))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def upload(creds: dict, bucket: str, key: str, src: Path) -> None:
    size = src.stat().st_size
    with src.open("rb") as f:
        req = s3_request(creds, "PUT", bucket, key, body=f, length=size, content_type="video/mp4")
        with OPENER.open(req, timeout=600) as r:
            if r.status != 200:
                raise RuntimeError(f"upload of {key} returned {r.status}")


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
                upload(creds, bucket, key, src)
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
