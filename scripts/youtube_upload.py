#!/usr/bin/env python3
"""Upload a full episode to the YouTube channel @aikamatka as a scheduled video.

    python3 scripts/youtube_upload.py 3 <video.mp4> --dry-run   # print everything it would send
    python3 scripts/youtube_upload.py 3 <video.mp4>             # upload, schedule, write youtube_id
    python3 scripts/youtube_upload.py 3 <video.mp4> --private   # test upload: private, no schedule,
                                                                # no playlist, nothing written back
    python3 scripts/youtube_upload.py 3 <video.mp4> --replace   # new render of an uploaded episode:
                                                                # upload and schedule it, unschedule the old
    python3 scripts/youtube_upload.py update 3 --dry-run        # diff an uploaded video's metadata
    python3 scripts/youtube_upload.py update 3                  # ... and rewrite it from the repo
    python3 scripts/youtube_upload.py playlists                 # list the channel's playlist ids
    python3 scripts/youtube_upload.py auth | gh secret set YOUTUBE_REFRESH_TOKEN --org aikamatka --visibility all

What it sends (YouTube Data API v3):

- title ``AIkamatka #N | <otsikko>``, description = ``scripts/texts.py episode N`` (same function)
- category 28 (Science & Technology), language fi, not made for kids, no altered or
  synthetic content (Studio's "Altered content": no)
- tags = the channel keywords ``podcast.yaml`` → ``johdetut.youtube_avainsanat``
- ``privacyStatus: private`` with ``publishAt`` = ``julkaistu`` + ``some.aikataulu.jakso_klo``
  (Finnish time), so YouTube makes it public at that moment by itself
- resumable upload in 32 MiB chunks, retried on network and 5xx errors, token refreshed as
  needed (a 2.6 GB file can take longer than the 1 h access token lives)
- thumbnail ``episodes/NNN/pikkukuva.jpg``; then the video is added to the playlist
  ``podcast.yaml`` → ``kanavat.youtube.soittolista`` (the one marked as a podcast)

The video id goes into ``julkaisu.youtube_id`` the moment the upload finishes, before the
thumbnail and playlist steps. A re-run of an episode that already has an id never uploads
again; it only redoes the thumbnail and adds the video to the playlist if it is missing.
``--replace`` is for a new render of an episode already uploaded: it uploads and schedules the
new file like a first upload, writes the new id to ``julkaisu.youtube_id`` (the old one goes to
``julkaisu.youtube_korvattu``), and only then makes the old video private with no schedule and
takes it out of the playlist. Nothing is deleted: deleting is irreversible, so both hosts do
it in YouTube Studio (AGENTS.md rule 4). Collaborator invites are per video: send them again.
The video file stays where it is: its path is an argument and is never written down.

Credentials come from the environment (GitHub Secrets in CI) or ``.env`` in the repo root
(git-ignored): ``YOUTUBE_CLIENT_ID``, ``YOUTUBE_CLIENT_SECRET``, ``YOUTUBE_REFRESH_TOKEN``.
Setup: docs/youtube.md. ``auth`` runs the one-time browser consent locally and prints only
the refresh token on stdout, so it can be piped straight into ``gh secret set``.

Exit 0 = ok, 1 = finding or API error, 2 = usage or missing credentials.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import http.server
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from texts import derived, episode_description  # noqa: E402

API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
TOKEN_URL = "https://oauth2.googleapis.com/token"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
# One scope covers upload, thumbnails and playlist items (youtube.upload alone cannot add
# to a playlist).
SCOPE = "https://www.googleapis.com/auth/youtube"
ENV = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
CHUNK = 128 * 256 * 1024  # 32 MiB; resumable chunks must be multiples of 256 KiB
RETRY_STATUS = {500, 502, 503, 504}
TITLE_MAX, DESC_MAX_BYTES, THUMB_MAX = 100, 5000, 2 * 1024 * 1024
# Video tags: 500 characters in all, a tag with a space counts with its quotes and tags are
# joined by commas (YouTube Data API reference, videos resource, snippet.tags).
TAGS_MAX = 500


# ---------------------------------------------------------------- credentials and HTTP

def env(name: str) -> str | None:
    val = os.environ.get(name)
    dotenv = ROOT / ".env"
    if not val and dotenv.exists():
        for line in dotenv.read_text().splitlines():
            if line.startswith(f"{name}="):
                val = line.split("=", 1)[1].strip().strip('"')
    return val or None


class Token:
    """Access token from the refresh token, renewed five minutes before it expires."""

    def __init__(self) -> None:
        self.value, self.expires = "", 0.0

    def __str__(self) -> str:
        if time.time() > self.expires - 300:
            self.refresh()
        return self.value

    def refresh(self) -> None:
        cid, cs, rt = (env(n) for n in ENV)
        body = urllib.parse.urlencode({"client_id": cid, "client_secret": cs, "refresh_token": rt,
                                       "grant_type": "refresh_token"}).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=body), timeout=60) as r:
                res = json.load(r)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"token refresh failed ({e.code}): {e.read().decode()[:300]} "
                               "- an expired token means the consent screen is still in Testing "
                               "(docs/youtube.md)") from None
        self.value, self.expires = res["access_token"], time.time() + res.get("expires_in", 3600)


def call(method: str, url: str, token: Token, body: dict | bytes | None = None,
         ctype: str = "application/json; charset=UTF-8") -> dict:
    data = json.dumps(body).encode() if isinstance(body, dict) else body
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {url.split('?')[0]} -> {e.code}: {e.read().decode()[:500]}") from None
    return json.loads(raw) if raw else {}


def raw_request(method: str, url: str, headers: dict, body: bytes = b"") -> tuple[int, dict, bytes]:
    """Plain http.client: urllib treats YouTube's 308 Resume Incomplete as a redirect."""
    u = urllib.parse.urlsplit(url)
    conn = http.client.HTTPSConnection(u.netloc, timeout=600)
    try:
        conn.request(method, f"{u.path}?{u.query}" if u.query else u.path, body=body, headers=headers)
        r = conn.getresponse()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read()
    finally:
        conn.close()


# ---------------------------------------------------------------- plan

def load(n: int):
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    show["tilit"] = yaml.safe_load((ROOT / "hosts.yml").read_text(encoding="utf-8"))["juontajat"]
    path = ROOT / "episodes" / f"{n:03d}" / "episode.yaml"
    if not path.exists():
        raise SystemExit(f"no {path.relative_to(ROOT)}")
    return show, path, yaml.safe_load(path.read_text(encoding="utf-8"))


def publish_at(show: dict, ep: dict) -> str | None:
    """`julkaistu` (a date) at `some.aikataulu.jakso_klo` Finnish time, as UTC RFC 3339."""
    if not ep.get("julkaistu"):
        return None
    day = date.fromisoformat(str(ep["julkaistu"])[:10])
    hh, mm = (int(x) for x in show["some"]["aikataulu"]["jakso_klo"].split(":"))
    local = datetime(day.year, day.month, day.day, hh, mm, tzinfo=ZoneInfo(show["some"]["aikavyohyke"]))
    return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tags(show: dict) -> list[str]:
    """Video tags = the channel keywords (podcast.yaml johdetut.youtube_avainsanat)."""
    return [t.strip() for t in derived(show)["youtube_avainsanat"].split(",") if t.strip()]


def tags_length(tags: list[str]) -> int:
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0)


def plan(show: dict, ep: dict, video: Path | None, private: bool) -> tuple[dict, list[str], list[str]]:
    """The video resource to send, plus blocking findings and warnings. video None = metadata
    update of a video already on YouTube: no file checks."""
    n = ep["numero"]
    findings, warnings = [], []
    title = f"{show['nimi']} #{n} | {ep['otsikko']}"
    desc = episode_description(show, ep)
    tag_list = tags(show)
    if tags_length(tag_list) > TAGS_MAX:
        findings.append(f"tags {tags_length(tag_list)} chars > {TAGS_MAX}")
    if private:
        title = f"TESTI {title}"[:TITLE_MAX]
    if len(title) > TITLE_MAX:
        findings.append(f"title {len(title)} chars > {TITLE_MAX}")
    if len(desc.encode()) > DESC_MAX_BYTES:
        findings.append(f"description {len(desc.encode())} bytes > {DESC_MAX_BYTES}")
    for text, what in ((title, "title"), (desc, "description")):
        if "<" in text or ">" in text:
            findings.append(f"{what} contains < or >, which YouTube rejects")

    if video is None:
        pass
    elif not video.is_file():
        findings.append(f"video file not found: {video.name}")
    else:
        if video.suffix.lower() != ".mp4":
            warnings.append(f"video is {video.suffix}, not .mp4")
        expected = ((ep.get("media") or {}).get("video") or {}).get("koko_tavua")
        if expected and video.stat().st_size != expected:
            warnings.append(f"file is {video.stat().st_size} bytes, episode.yaml says {expected}: "
                            "is it the delivered file of this episode?")
    thumb = ROOT / "episodes" / f"{n:03d}" / "pikkukuva.jpg"
    if not thumb.is_file():
        findings.append(f"{thumb.relative_to(ROOT)} missing")
    elif thumb.stat().st_size > THUMB_MAX:
        findings.append(f"{thumb.relative_to(ROOT)} is over 2 MB")

    # containsSyntheticMedia answers Studio's "Altered content" question: no realistic
    # AI-generated or altered people, voices or events. Change it if an episode ever has some.
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": False, "embeddable": True, "license": "youtube"}
    if not private:
        if video is not None and (ep.get("julkaisu") or {}).get("youtube_id"):
            warnings.append(f"already uploaded as {ep['julkaisu']['youtube_id']}: "
                            "only the thumbnail and playlist steps run")
        at = publish_at(show, ep)
        if not at:
            findings.append("julkaistu is not set (scripts/schedule_clips.py writes it)")
        elif datetime.fromisoformat(at.replace("Z", "+00:00")) <= datetime.now(timezone.utc):
            findings.append(f"publishAt {at} is in the past; YouTube would reject it")
        else:
            status["publishAt"] = at
        if not show["kanavat"]["youtube"].get("soittolista"):
            findings.append("podcast.yaml kanavat.youtube.soittolista is not set "
                            "(python3 scripts/youtube_upload.py playlists)")

    body = {
        "snippet": {"title": title, "description": desc, "categoryId": "28",  # Science & Technology
                    "tags": tag_list, "defaultLanguage": "fi", "defaultAudioLanguage": "fi"},
        "status": status,
    }
    return {"body": body, "thumb": thumb}, findings, warnings


# ---------------------------------------------------------------- upload steps

def resumable_upload(token: Token, video: Path, body: dict) -> dict:
    size = video.stat().st_size
    status, headers, raw = raw_request(
        "POST", f"{UPLOAD}/videos?uploadType=resumable&part=snippet,status",
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
         "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"},
        json.dumps(body).encode())
    if status != 200 or "location" not in headers:
        raise RuntimeError(f"upload session not created ({status}): {raw.decode()[:500]}")
    session = headers["location"]

    def status_query() -> tuple[int, dict, bytes]:
        return raw_request("PUT", session, {"Authorization": f"Bearer {token}", "Content-Length": "0",
                                            "Content-Range": f"bytes */{size}"})

    offset, failures, started = 0, 0, time.time()
    with video.open("rb") as f:
        while True:
            f.seek(offset)
            chunk = f.read(CHUNK)
            end = offset + len(chunk) - 1
            try:
                st, hd, raw = raw_request("PUT", session, {
                    "Authorization": f"Bearer {token}", "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {offset}-{end}/{size}"}, chunk)
            except (OSError, http.client.HTTPException) as e:
                st, hd, raw = 0, {}, str(e).encode()
            if st in (0, *RETRY_STATUS, 401):
                failures += 1
                if failures > 8:
                    raise RuntimeError(f"upload gave up after {failures - 1} retries: {st} {raw[:200]!r}")
                wait = min(2 ** failures, 120)
                print(f"  retry {failures} in {wait}s ({st or 'network error'})", flush=True)
                time.sleep(wait)
                if st == 401:
                    token.refresh()
                try:
                    st, hd, raw = status_query()
                except (OSError, http.client.HTTPException):
                    continue
            if st in (200, 201):
                print(f"  100 %  {size / 1e6:.0f} MB in {(time.time() - started) / 60:.1f} min", flush=True)
                return json.loads(raw)
            if st == 308:
                rng = hd.get("range")  # "bytes=0-N"; missing = nothing stored yet
                new = int(rng.rsplit("-", 1)[1]) + 1 if rng else 0
                if new > offset:
                    failures = 0
                offset = new
                print(f"  {offset * 100 // size:3d} %  {offset / 1e6:.0f}/{size / 1e6:.0f} MB", flush=True)
                continue
            if st in RETRY_STATUS or st == 0 or st == 401:
                continue
            raise RuntimeError(f"upload failed ({st}): {raw.decode(errors='replace')[:500]}")


def finish(token: Token, show: dict, vid: str, thumb: Path, playlist: str | None) -> None:
    """Thumbnail and playlist: both safe to repeat."""
    call("POST", f"{UPLOAD}/thumbnails/set?videoId={vid}&uploadType=media", token,
         thumb.read_bytes(), "image/jpeg")
    print(f"ok   thumbnail {thumb.relative_to(ROOT)}")
    if not playlist:
        return
    q = urllib.parse.urlencode({"part": "id", "playlistId": playlist, "videoId": vid})
    if call("GET", f"{API}/playlistItems?{q}", token).get("items"):
        print(f"ok   already in playlist {playlist}")
        return
    call("POST", f"{API}/playlistItems?part=snippet", token, {"snippet": {
        "playlistId": playlist, "resourceId": {"kind": "youtube#video", "videoId": vid}}})
    print(f"ok   added to playlist {playlist}")


def read_back(token: Token, vid: str, body: dict) -> bool:
    res = call("GET", f"{API}/videos?part=snippet,status&id={vid}", token).get("items") or []
    if not res:
        print(f"FAIL video {vid} not found on read-back")
        return False
    sn, st = res[0]["snippet"], res[0]["status"]
    ok = sn["title"] == body["snippet"]["title"] and st["privacyStatus"] == "private"
    want = body["status"].get("publishAt")
    if want:
        ok = ok and st.get("publishAt", "").replace(".000", "") == want
    # Tags are reported, not checked: a GET right after a write can lag behind it.
    print(f"{'ok  ' if ok else 'FAIL'} read-back: {st['privacyStatus']}, publishAt {st.get('publishAt')}, "
          f"upload {st.get('uploadStatus')}, {len(sn.get('tags', []))} tags")
    return ok


# ---------------------------------------------------------------- commands

def cmd_upload(n: int, video: Path, dry: bool, private: bool, replace: bool = False) -> int:
    show, path, ep = load(n)
    p, findings, warnings = plan(show, ep, video, private)
    body = p["body"]
    current = (ep.get("julkaisu") or {}).get("youtube_id")
    if replace:
        if private or not current:
            print("--replace needs an episode that already has julkaisu.youtube_id, and no --private")
            return 2
        warnings = [w for w in warnings if not w.startswith("already uploaded")]
        print(f"replace     {current}: the new render is uploaded and scheduled; {current} is then made "
              "private with no schedule and taken out of the playlist (not deleted)")
    playlist = None if private else show["kanavat"]["youtube"].get("soittolista")
    print(f"title       {body['snippet']['title']}")
    print(f"tags        {len(body['snippet']['tags'])}, {tags_length(body['snippet']['tags'])}/{TAGS_MAX} chars")
    print(f"publishAt   {body['status'].get('publishAt', '-')} (private until then)")
    print(f"thumbnail   {p['thumb'].relative_to(ROOT)}")
    print(f"playlist    {playlist or '-'}")
    print(f"video       {video.name}, {video.stat().st_size / 1e9:.2f} GB" if video.is_file() else "video  -")
    print("credentials " + ", ".join(f"{k} {'set' if env(k) else 'MISSING'}" for k in ENV))
    if dry:
        print("\n--- request body ---")
        print(json.dumps(body, ensure_ascii=False, indent=2))
    for w in warnings:
        print("WARN", w)
    for f in findings:
        print("FAIL", f)
    if findings:
        return 1
    if dry:
        print("dry run: nothing sent")
        return 0
    if not all(env(k) for k in ENV):
        print("credentials missing (docs/youtube.md)")
        return 2

    token = Token()
    vid = (ep.get("julkaisu") or {}).get("youtube_id") if not private else None
    old = vid if replace else None
    if old:
        vid = None  # upload the new render; the old video is taken off the schedule below
    if not vid:
        print("uploading …", flush=True)
        vid = resumable_upload(token, video, body)["id"]
        print(f"ok   uploaded {vid}  https://studio.youtube.com/video/{vid}/edit")
        if private:
            print("TEST upload: private, not scheduled, not written to episode.yaml. "
                  "Delete it in YouTube Studio when done.")
        else:
            ep.setdefault("julkaisu", {})["youtube_id"] = vid
            if old:
                ep["julkaisu"]["youtube_korvattu"] = [*(ep["julkaisu"].get("youtube_korvattu") or []), old]
            path.write_text(yaml.safe_dump(ep, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
            print(f"ok   julkaisu.youtube_id written to {path.relative_to(ROOT)}: commit it")
    finish(token, show, vid, p["thumb"], playlist)
    ok = read_back(token, vid, body)
    if old:
        ok = unschedule(token, old, playlist) and ok
    return 0 if ok else 1


def unschedule(token: Token, vid: str, playlist: str | None) -> bool:
    """Take a replaced video off the schedule: private with no publishAt, out of the playlist.
    Nothing is deleted; both hosts decide that in Studio (AGENTS.md rule 4)."""
    res = call("GET", f"{API}/videos?part=status&id={vid}", token).get("items") or []
    if not res:
        print(f"WARN replaced video {vid} not found: nothing to unschedule")
        return True
    status = {k: v for k, v in res[0]["status"].items()
              if k in ("privacyStatus", "embeddable", "license", "publicStatsViewable",
                       "selfDeclaredMadeForKids", "containsSyntheticMedia")}
    status["privacyStatus"] = "private"  # publishAt left out = no schedule
    call("PUT", f"{API}/videos?part=status", token, {"id": vid, "status": status})
    if playlist:
        q = urllib.parse.urlencode({"part": "id", "playlistId": playlist, "videoId": vid})
        for item in call("GET", f"{API}/playlistItems?{q}", token).get("items") or []:
            call("DELETE", f"{API}/playlistItems?id={item['id']}", token)
            print(f"ok   replaced video {vid} removed from playlist {playlist}")
    # The update response echoes the old publishAt even though the schedule is gone
    # (2026-12-21), so the result is read with a fresh GET, retried while it lags.
    for wait in (0, 5, 15, 30):
        time.sleep(wait)
        st = (call("GET", f"{API}/videos?part=status&id={vid}", token).get("items") or [{}])[0].get("status") or {}
        ok = st.get("privacyStatus") == "private" and not st.get("publishAt")
        if ok:
            break
    print(f"{'ok  ' if ok else 'FAIL'} replaced video {vid}: {st.get('privacyStatus')}, "
          f"publishAt {st.get('publishAt') or '-'} (kept private; delete it in Studio once both hosts agree)")
    return ok


def cmd_update(n: int, dry: bool) -> int:
    """Rewrite snippet and status of an uploaded video from the repo (videos.update replaces
    both parts whole: a title or description edited in Studio is overwritten, so the diff
    against the live video is printed first). Visibility and schedule stay as they are live."""
    show, _, ep = load(n)
    vid = (ep.get("julkaisu") or {}).get("youtube_id")
    if not vid:
        print(f"FAIL episode {n} has no julkaisu.youtube_id")
        return 1
    p, findings, warnings = plan(show, ep, None, False)
    # Visibility is never changed here: privacyStatus and publishAt come from the live video
    # below, so a schedule in the past (the video is already public) is not a finding.
    findings = [f for f in findings if "publishAt" not in f and "julkaistu" not in f]
    body = {"id": vid, **p["body"]}
    for w in warnings:
        print("WARN", w)
    for f in findings:
        print("FAIL", f)
    if findings:
        return 1
    if not all(env(k) for k in ENV):
        print("credentials missing (docs/youtube.md)")
        return 2
    token = Token()
    res = call("GET", f"{API}/videos?part=snippet,status&id={vid}", token).get("items") or []
    if not res:
        print(f"FAIL video {vid} not found")
        return 1
    live = res[0]
    # Writable but not managed here: keep the live value rather than reset it to a default.
    body["status"].setdefault("publicStatsViewable", live["status"].get("publicStatsViewable", True))
    body["status"]["privacyStatus"] = live["status"]["privacyStatus"]
    body["status"].pop("publishAt", None)
    if live["status"].get("publishAt"):
        body["status"]["publishAt"] = live["status"]["publishAt"].replace(".000", "")
    changes = 0
    for part in ("snippet", "status"):
        for k, want in body[part].items():
            got = live[part].get(k)
            if k == "publishAt" and got:
                got = got.replace(".000", "")
            if k == "tags" and got:  # YouTube stores tags sorted
                got, want = sorted(got), sorted(want)
            if k == "containsSyntheticMedia" and got is None:
                continue  # write-only: in the update response, never in a later GET
            if got != want:
                changes += 1
                short = (lambda v: f"{len(v)} chars" if k == "description" else repr(v))
                print(f"change {part}.{k}: {short(got) if got is not None else '-'} -> {short(want)}")
    if not changes:
        print(f"ok   {vid} already matches the repo")
        return 0
    if dry:
        print(f"dry run: nothing sent ({changes} changes to {vid})")
        return 0
    res = call("PUT", f"{API}/videos?part=snippet,status", token, body)
    ok = (sorted(res["snippet"].get("tags", [])) == sorted(body["snippet"]["tags"])
          and res["status"].get("containsSyntheticMedia") == body["status"]["containsSyntheticMedia"]
          and res["status"].get("publishAt", "").replace(".000", "") == body["status"].get("publishAt", ""))
    print(f"{'ok  ' if ok else 'FAIL'} updated {vid}: {len(res['snippet'].get('tags', []))} tags, "
          f"containsSyntheticMedia {res['status'].get('containsSyntheticMedia')}, "
          f"publishAt {res['status'].get('publishAt')} (from the update response; a GET right "
          "after may still show the old values)")
    return 0 if ok else 1


def cmd_playlists() -> int:
    if not all(env(k) for k in ENV):
        print("credentials missing (docs/youtube.md)")
        return 2
    token = Token()
    res = call("GET", f"{API}/playlists?part=snippet,status&mine=true&maxResults=50", token)
    for pl in res.get("items", []):
        print(f"{pl['id']}  {pl['status']['privacyStatus']:8} {pl['snippet']['title']}")
    return 0


def cmd_auth() -> int:
    """One-time consent in the browser; only the refresh token goes to stdout."""
    cid, cs = env("YOUTUBE_CLIENT_ID"), env("YOUTUBE_CLIENT_SECRET")
    if not cid or not cs:
        print("set YOUTUBE_CLIENT_ID and YOUTUBE_CLIENT_SECRET in .env first (docs/youtube.md)", file=sys.stderr)
        return 2
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    got: dict = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
            if "code" in q or "error" in q:
                got.update(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write("Valmis. Voit sulkea taman valilehden.".encode())

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    redirect = f"http://127.0.0.1:{srv.server_port}"
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    print(f"Open this in a browser and sign in as the @aikamatka channel's owner:\n\n{url}\n", file=sys.stderr)
    webbrowser.open(url)
    while not got:
        srv.handle_request()
    srv.server_close()
    if got.get("error") or got.get("state") != state:
        print(f"consent failed: {got.get('error', 'state mismatch')}", file=sys.stderr)
        return 1
    body = urllib.parse.urlencode({"code": got["code"], "client_id": cid, "client_secret": cs,
                                   "redirect_uri": redirect, "grant_type": "authorization_code",
                                   "code_verifier": verifier}).encode()
    with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=body), timeout=60) as r:
        res = json.load(r)
    if "refresh_token" not in res:
        print("no refresh token in the answer; remove the app's access at "
              "myaccount.google.com/permissions and run again", file=sys.stderr)
        return 1
    print(res["refresh_token"])
    print("ok: refresh token written to stdout only", file=sys.stderr)
    return 0


def main(argv: list[str]) -> int:
    if argv and argv[0] == "auth":
        return cmd_auth()
    if argv and argv[0] == "playlists":
        return cmd_playlists()
    args = [a for a in argv if not a.startswith("--")]
    if len(args) == 2 and args[0] == "update" and args[1].isdigit():
        try:
            return cmd_update(int(args[1]), "--dry-run" in argv)
        except RuntimeError as e:
            print("FAIL", e)
            return 1
    if len(args) != 2 or not args[0].isdigit():
        print(__doc__)
        return 2
    try:
        return cmd_upload(int(args[0]), Path(args[1]).expanduser(), "--dry-run" in argv, "--private" in argv,
                          "--replace" in argv)
    except RuntimeError as e:
        print("FAIL", e)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
