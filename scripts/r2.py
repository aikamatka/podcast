"""Cloudflare R2 over its S3 API, signed here with the standard library (AWS SigV4), no SDK.

Shared by scripts/upload_clips.py and scripts/upload_episode.py. Credentials
``R2_ACCOUNT_ID``, ``R2_ACCESS_KEY_ID`` and ``R2_SECRET_ACCESS_KEY`` come from the
environment (GitHub Secrets in CI) or ``.env`` in the repo root (git-ignored).
"""

from __future__ import annotations

import hashlib
import hmac
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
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


def remote_etag(creds: dict, bucket: str, key: str) -> str | None:
    """The object's ETag: the MD5 of the file for a single-part PUT like upload() makes."""
    try:
        with OPENER.open(s3_request(creds, "HEAD", bucket, key), timeout=60) as r:
            return (r.headers.get("ETag") or "").strip('"')
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def upload(creds: dict, bucket: str, key: str, src: Path, content_type: str) -> None:
    size = src.stat().st_size
    with src.open("rb") as f:
        req = s3_request(creds, "PUT", bucket, key, body=f, length=size, content_type=content_type)
        with OPENER.open(req, timeout=1800) as r:
            if r.status != 200:
                raise RuntimeError(f"upload of {key} returned {r.status}")
