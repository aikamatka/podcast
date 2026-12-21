#!/usr/bin/env python3
"""Schedule vertical clips to Instagram, TikTok and YouTube Shorts via Buffer.

    python3 scripts/buffer_post.py channels                 # list channel ids for podcast.yaml
    python3 scripts/buffer_post.py create 3 --dry-run       # every post episode 3 still needs
    python3 scripts/buffer_post.py create ennakko           # the pre-launch posts (ennakko.yaml)
    python3 scripts/buffer_post.py fill --dry-run           # all sources, up to the queue limit
    python3 scripts/buffer_post.py fill                     # what the daily workflow runs
    python3 scripts/buffer_post.py verify 3                 # read every recorded post back
    python3 scripts/buffer_post.py verify all               # every source: what CI runs daily

Sources (scripts/sources.py): an episode's ``klipit[]`` or ``ennakko.yaml`` →
``postaukset[]``. Each item needs ``video_url`` (a direct HTTPS link to the mp4, max 1 GB),
``ajastus`` (a date from ``schedule_clips.py``, each platform then posts at its own time
from ``some.aikataulu.ajat``, or a full local time) and ``puhujat`` (who speaks; they are the
Instagram collaborators). Captions are built from ``podcast.yaml``; nobody retypes them.

Media: Buffer fetches the clip from ``video_url`` into its own asset library once
(``uploads.buffer.com/uploads/url``) and the post attaches it by id; ``video.url`` on a
post is removed from the API on 14.4.2027. The asset id and the clip's ETag are kept in
``buffer_asset``, so a re-rendered clip (new ETag) is fetched again and an unchanged one is
not. Instagram and TikTok take their cover from ``some.kansifreimi_ms`` (frame 0 is the
designed cover); YouTube Shorts has no cover control in the API.

Queue limit: Buffer's free plan holds ``some.buffer.jonoraja`` scheduled posts per channel.
``create`` and ``fill`` read how many are queued and create only the earliest posts that
fit; ``fill`` runs daily in CI, so later clips go in as earlier ones are published.

The post id goes into ``julkaisu.<platform>`` the moment Buffer accepts the post, so a
re-run skips it even if a later step fails; then the post is read back and its text and
collaborators compared with what was sent.

Checks before anything is scheduled: the fields above, a clip never before its episode
(``julkaistu`` + ``jakso_klo``), and the media as Buffer fetches it (HTTP 200 without a
redirect, video/mp4, at most 1 GB). ``texts.py check`` (every pull request) also requires
each ``video_url`` to be exactly ``klippimedia.julkinen_osoite/klipit/<NNN|ennakko>/<tiedosto>``.
``verify all`` runs daily and fails when a scheduled post no longer matches the repo (text,
collaborators, due time, deleted or failed in Buffer) or its clip changed on R2 after
scheduling. A clip re-rendered after part of its platforms were scheduled is refused, so
one clip never goes out in two versions. Exit 0 = all good, 1 = finding (for ``fill``: one
that stops a planned post, not a clip still waiting for its upload or date), failed create
(halts) or mismatch (warns, goes on), 2 = usage or missing key. ``BUFFER_API_KEY`` comes
from the environment (GitHub Secret in CI) or ``.env`` in the repo root (git-ignored).

A small client for the Buffer GraphQL API (https://api.buffer.com/graphql): no MCP tool,
no model in the loop.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

import sources

ROOT = Path(__file__).resolve().parent.parent
URL = "https://api.buffer.com/graphql"
UPLOAD_URL = "https://uploads.buffer.com/uploads/url"
PLATFORMS = {  # item julkaisu key -> Buffer service
    "instagram": "instagram",
    "tiktok": "tiktok",
    "youtube_shorts": "youtube",
}
LIMITS = {"instagram": 2200, "tiktok": 2200, "youtube": 5000}
YOUTUBE_META = {"categoryId": "28", "privacy": "public", "license": "youtube",  # 28 = Science & Technology
                "madeForKids": False, "notifySubscribers": True, "embeddable": True}
LEAD = timedelta(minutes=30)  # never create a post due sooner than this

CREATE = """mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) { __typename ... on PostActionSuccess { post { id dueAt status } } ... on MutationError { message } } }"""
GET = """query GetPost($input: PostInput!) { post(input: $input) { id status dueAt channelService text
  metadata { __typename ... on InstagramPostMetadata { collaborators } } } }"""
CHANNELS = """query Channels($input: ChannelsInput!) { channels(input: $input) { id service name } }"""
QUEUED = """query Queued($input: PostsInput!, $after: String) { posts(input: $input, first: 100, after: $after) {
  pageInfo { hasNextPage endCursor } edges { node { id channelId status } } } }"""
ASSETS = """query Assets($input: AssetsInput!) { assets(input: $input) { edges { node { id status } } } }"""


def api_key() -> str | None:
    key = os.environ.get("BUFFER_API_KEY")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("BUFFER_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"')
    return key


def gql(key: str, query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        URL, data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        body = json.load(r)
    if body.get("errors"):
        raise RuntimeError(f"Buffer GraphQL errors: {json.dumps(body['errors'], ensure_ascii=False)[:500]}")
    return body["data"]


def load_show() -> dict:
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    show["tilit"] = yaml.safe_load((ROOT / "hosts.yml").read_text(encoding="utf-8"))["juontajat"]
    return show


def host_line(show: dict, service: str) -> str:
    """Both hosts in screen order, each role next to its account: @-mentions on
    Instagram/TikTok, name and channel link on YouTube."""
    parts = []
    for h in show["tilit"]:
        role = f"{h['rooli']} " if h.get("rooli") else ""
        if service in ("instagram", "tiktok") and h.get(service):
            parts.append(f"{role}@{h[service]}")
        elif service == "youtube" and h.get("youtube"):
            parts.append(f"{role}{h['nimi']} (https://www.youtube.com/{h['youtube']})")
        else:
            parts.append(f"{role}{h['nimi']}")
    return " ja ".join(parts)


def collaborators(show: dict, item: dict) -> list[str]:
    """Instagram collab invites, sent with the post: the hosts who speak in the clip (Lauri,
    2026-12-18). `metadata.instagram.collaborators` takes bare usernames, up to 5; each host
    still accepts the invite in Instagram."""
    return [h["instagram"].lstrip("@") for h in show["tilit"]
            if h.get("tunnus") in (item.get("puhujat") or []) and h.get("instagram")]


def caption(show: dict, src: sources.Source, item: dict, service: str) -> str:
    return show["some"][src.template].format(
        otsikko=item["otsikko"], teksti=item["teksti"],
        numero=src.doc.get("numero", ""), jakso=src.doc.get("otsikko", ""),
        juontajat=host_line(show, service),
        linkki=" Linkki biossa." if service in ("instagram", "tiktok") else "",
    ).strip()


def due_at(show: dict, local: str, key: str) -> str:
    """`ajastus` is a date (the platform's own time from some.aikataulu.ajat is added) or a
    full local time, which then applies to every platform."""
    tz = ZoneInfo(show["some"]["aikavyohyke"])
    local = str(local)
    if len(local) == 10:
        hhmm = show["some"]["aikataulu"]["ajat"][key]
        # An unquoted 17:00 is YAML sexagesimal (1020) and would parse as 10:20: refuse it.
        if not (isinstance(hhmm, str) and re.fullmatch(r"\d\d:\d\d", hhmm)):
            raise ValueError(f'some.aikataulu.ajat.{key} must be a quoted "HH:MM", got {hhmm!r}')
        local = f"{local}T{hhmm}"
    dt = datetime.fromisoformat(local)
    dt = dt.replace(tzinfo=tz) if dt.tzinfo is None else dt
    return dt.isoformat()


def plan(show: dict, src: sources.Source, now: datetime) -> tuple[list[dict], list[str]]:
    """Every post this source still needs, plus findings that block it."""
    posts, findings = [], []
    channels = show["some"]["buffer"]["channels"]
    cover_ms = int(show["some"].get("kansifreimi_ms") or 0)
    for i, item in enumerate(src.items):
        tag = f"{src.label} #{i + 1}"
        url = item.get("video_url") or ""
        bad = []
        if not url.startswith("https://"):
            bad.append("video_url missing or not https")
        if "github.com" in url:
            bad.append("GitHub URLs redirect; Buffer needs a direct link")
        if not item.get("ajastus"):
            bad.append("ajastus missing")
        if not collaborators(show, item):
            bad.append("puhujat missing: Instagram would invite no collaborator")
        elif len(collaborators(show, item)) > 5:
            bad.append("Instagram allows at most 5 collaborators")
        if bad:
            if any(not (item.get("julkaisu") or {}).get(k) for k in PLATFORMS):  # something still to post
                findings += [f"{tag}: {b}" for b in bad]
            continue
        for key, service in PLATFORMS.items():
            if (item.get("julkaisu") or {}).get(key):
                continue  # already posted
            when = due_at(show, item["ajastus"], key)
            if datetime.fromisoformat(when) <= now + LEAD:
                findings.append(f"{tag} {service}: {when} is in the past or too close; give it a new ajastus")
                continue
            if src.key == "klipit":  # a clip never goes out before its episode
                start = src.doc.get("julkaistu")
                if not start:
                    findings.append(f"{tag}: the episode has no julkaistu date")
                    continue
                first = due_at(show, f"{str(start)[:10]}T{show['some']['aikataulu']['jakso_klo']}", key)
                if datetime.fromisoformat(when) <= datetime.fromisoformat(first):
                    findings.append(f"{tag} {service}: {when} is not after the episode ({first})")
                    continue
            text = caption(show, src, item, service)
            if not channels.get(service):
                findings.append(f"{tag}: podcast.yaml has no Buffer channel id for {service}")
                continue
            if len(text) > LIMITS[service]:
                findings.append(f"{tag} {service}: caption {len(text)} > {LIMITS[service]}")
            video_meta: dict = {}
            if service == "instagram":
                meta = {"instagram": {"type": "reel", "shouldShareToFeed": True,
                                      "collaborators": collaborators(show, item)}}
                video_meta = {"thumbnailOffset": cover_ms}
            elif service == "tiktok":
                meta = {"tiktok": {"title": item["otsikko"][:90]}}
                video_meta = {"thumbnailOffset": cover_ms}
            else:
                if len(item["otsikko"]) > 100:
                    findings.append(f"{tag}: YouTube title over 100 chars")
                meta = {"youtube": {"title": item["otsikko"], **YOUTUBE_META}}
            posts.append({
                "src": src, "i": i, "key": key, "tag": tag, "service": service, "dueAt": when,
                "video_meta": video_meta,
                "input": {
                    "channelId": channels[service], "schedulingType": "automatic", "mode": "customScheduled",
                    "dueAt": when, "text": text, "metadata": meta,
                },
            })
    return posts, findings


def queued(key: str, show: dict) -> dict[str, int]:
    """Scheduled posts per service now in Buffer's queue."""
    buf = show["some"]["buffer"]
    by_id = {v: k for k, v in buf["channels"].items()}
    # The API's status filter returned nothing (2026-12-21, 27 posts all "scheduled"), so the
    # status is read per post instead. The list also holds sent posts, newest created first,
    # so every page is read: a queued post may sit behind 100 sent ones.
    out = {s: 0 for s in buf["channels"]}
    after = None
    for _ in range(100):
        data = gql(key, QUEUED, {"input": {"organizationId": buf["organization_id"],
                                           "filter": {"channelIds": list(by_id)}}, "after": after})
        for e in data["posts"]["edges"]:
            s = by_id.get(e["node"]["channelId"])
            if s and e["node"].get("status") in ("scheduled", "needs_approval"):
                out[s] += 1
        page = data["posts"]["pageInfo"]
        if not page["hasNextPage"]:
            return out
        after = page["endCursor"]
    raise RuntimeError("Buffer post list did not end after 100 pages")


def fit(posts: list[dict], free: dict[str, int]) -> tuple[list[dict], list[dict]]:
    """The earliest posts per channel that fit in the free queue slots."""
    take, wait = [], []
    left = dict(free)
    for p in sorted(posts, key=lambda p: p["dueAt"]):
        if left.get(p["service"], 0) > 0:
            left[p["service"]] -= 1
            take.append(p)
        else:
            wait.append(p)
    return take, wait


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # Buffer does not follow redirects either
        return None


_HEAD = urllib.request.build_opener(_NoRedirect)
MAX_BYTES = 1_000_000_000  # Buffer's video limit


def head(url: str) -> tuple[list[str], str]:
    """(problems, etag) for a clip URL as Buffer will fetch it: 200 without a redirect,
    video/mp4, 1 byte to 1 GB."""
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "aikamatka-buffer/1"})
        with _HEAD.open(req, timeout=60) as r:
            status, h = r.status, r.headers
    except urllib.error.HTTPError as e:
        return [f"{url} answers HTTP {e.code}" + (f" -> {e.headers.get('Location')}" if e.headers.get("Location") else "")], ""
    except Exception as e:  # noqa: BLE001 - URLError, timeout, reset, bad URL: all mean "not fetchable"
        return [f"{url or '(no video_url)'} unreachable ({type(e).__name__}: {e})"], ""
    problems = []
    if status != 200:
        problems.append(f"{url} answers HTTP {status}")
    if not (h.get("Content-Type") or "").startswith("video/mp4"):
        problems.append(f"{url} is {h.get('Content-Type')!r}, not video/mp4")
    size = int(h.get("Content-Length") or 0)
    if not 0 < size <= MAX_BYTES:
        problems.append(f"{url} size {size} bytes (Buffer takes 1 byte to 1 GB)")
    return problems, (h.get("ETag") or "").strip('"')


def etag(url: str) -> str:
    problems, tag = head(url)
    if problems:
        raise RuntimeError("; ".join(problems))
    return tag


def asset_id(key: str, show: dict, src: sources.Source, item: dict) -> str:
    """Buffer's asset id for the clip, fetched into Buffer once per clip version."""
    tag = etag(item["video_url"])
    have = item.get("buffer_asset") or {}
    if have.get("id") and have.get("etag") == tag:
        return have["id"]
    org = show["some"]["buffer"]["organization_id"]
    # ?v= makes a re-rendered clip a new URL for any cache between R2 and Buffer
    body = {"url": f"{item['video_url']}?v={tag}", "metadata": {"filename": item["tiedosto"], "organizationId": org}}
    req = urllib.request.Request(UPLOAD_URL, data=json.dumps(body).encode(), method="POST", headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {key}", "Prefer": "wait=60"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            asset = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Buffer upload of {item['tiedosto']}: HTTP {e.code} {e.read()[:300]!r}") from e
    aid, status, delay = asset["id"], asset.get("status"), 5
    while status == "processing":
        time.sleep(delay)
        delay = min(delay * 2, 60)
        edges = gql(key, ASSETS, {"input": {"organizationId": org, "ids": [aid]}})["assets"]["edges"]
        status = edges[0]["node"]["status"] if edges else "missing"
    if status != "ready":
        raise RuntimeError(f"Buffer asset {aid} for {item['tiedosto']} is {status}")
    item["buffer_asset"] = {"id": aid, "etag": tag}
    src.save()
    print(f"asset {item['tiedosto']}  {aid}")
    return aid


def run(names: list[str], dry: bool, strict: bool) -> int:
    """create (strict: any finding blocks) and fill (findings are reported, the rest goes on)."""
    show = load_show()
    now = datetime.now(ZoneInfo(show["some"]["aikavyohyke"]))
    srcs = [sources.load(n) for n in names]
    posts, findings = [], []
    for s in srcs:
        p, f = plan(show, s, now)
        posts += p
        findings += f
    # The media as Buffer will fetch it, before anything is scheduled (dry runs too).
    bad_media, seen = set(), set()
    for p in posts:
        item = p["src"].items[p["i"]]
        if id(item) in seen:
            continue
        seen.add(id(item))
        problems, tag = head(item["video_url"])
        have = (item.get("buffer_asset") or {}).get("etag")
        if not problems and have and tag != have and any((item.get("julkaisu") or {}).values()):
            # Some platforms already carry the old render: posting the rest with the new one
            # would put two versions of the clip out (and hide the old one from verify).
            problems.append("the clip on R2 changed after part of it was scheduled: delete its "
                            "Buffer posts and julkaisu ids, then schedule all platforms again")
        if problems:
            bad_media.add(id(item))
            findings += [f"{p['tag']}: {x}" for x in problems]
    posts = [p for p in posts if id(p["src"].items[p["i"]]) not in bad_media]
    for f in findings:
        print("FAIL" if strict else "WARN", f)
    if strict and findings:
        return 1
    # fill goes on with what is fine, but a post that can no longer go out as planned (past
    # due, before its episode, bad media) fails the run so the daily workflow turns red;
    # a clip simply not uploaded or dated yet does not.
    pending = ("video_url missing", "ajastus missing")
    blocked = [f for f in findings if not any(x in f for x in pending)]
    cap = int(show["some"]["buffer"].get("jonoraja") or 10)
    key = api_key()
    if key:
        free = {s: max(0, cap - n) for s, n in queued(key, show).items()}
    elif dry:
        free = {s: cap for s in PLATFORMS.values()}
        print(f"(no BUFFER_API_KEY: assuming an empty queue of {cap} per channel)")
    else:
        print("BUFFER_API_KEY is not set")
        return 2
    take, wait = fit(posts, free)
    for p in take:
        collab = p["input"]["metadata"].get("instagram", {}).get("collaborators")
        extra = f"  collab: {', '.join('@' + c for c in collab)}" if collab else ""
        print(f"{'plan' if dry else 'post'} {p['service']:9} {p['dueAt'][:16]}  {p['tag']:12} "
              f"{p['input']['text'].splitlines()[0][:50]}{extra}")
    for p in wait:
        print(f"wait {p['service']:9} {p['dueAt'][:16]}  {p['tag']:12} queue full ({cap}/channel): a later fill adds it")
    if dry or not take:
        print(f"{len(take)} posts {'fit now (dry run, nothing sent)' if dry else 'to create'}, {len(wait)} wait for queue room")
        return 1 if blocked else 0
    created, status = [], 1 if blocked else 0
    for p in take:
        src, item = p["src"], p["src"].items[p["i"]]
        try:
            aid = asset_id(key, show, src, item)
        except Exception as e:  # noqa: BLE001 - stop before creating a post without media
            print(f"FAIL {p['tag']}: {e}")
            status = 1
            break
        p["input"]["assets"] = [{"video": {"id": aid, **({"metadata": p["video_meta"]} if p["video_meta"] else {})}}]
        res = gql(key, CREATE, {"input": p["input"]})["createPost"]
        if res["__typename"] == "LimitReachedError":
            # the queue filled up meanwhile (a post scheduled by hand): the next fill goes on
            print(f"full {p['service']} {p['tag']}: {res.get('message')}; a later fill adds it")
            continue
        if res["__typename"] != "PostActionSuccess":
            print(f"FAIL {p['service']} {p['tag']}: {res.get('message')}")
            status = 1
            break
        # Record the id the moment the post exists, before anything else can fail:
        # a post without an id here would be created again on the next run.
        pid = res["post"]["id"]
        item.setdefault("julkaisu", {})[p["key"]] = pid
        src.save()
        created.append(p)
        if not check_back(key, show, src, item, p["key"], pid):
            status = 1
            continue
        print(f"ok   {p['service']:9} {p['tag']:12} {pid}  {res['post'].get('dueAt')}")
    summary(created, wait)
    return status


def check_back(key: str, show: dict, src: sources.Source, item: dict, k: str, pid: str) -> bool:
    try:
        back = gql(key, GET, {"input": {"id": pid}})["post"] or {}
    except Exception as e:  # noqa: BLE001 - the post exists; report and go on
        print(f"WARN {pid} read-back failed ({e}); run `verify {src.name}`")
        return False
    if not back:
        print(f"WARN {pid} is not in Buffer (deleted?); clear julkaisu.{k} and schedule it again")
        return False
    if back.get("status") == "error":
        print(f"WARN {pid} failed to publish in Buffer; check it there")
        return False
    if (back.get("text") or "").strip() != caption(show, src, item, PLATFORMS[k]):
        print(f"WARN {pid} text differs from the repo (changed after scheduling?); edit it in Buffer")
        return False
    if back.get("status") != "sent" and item.get("ajastus") and back.get("dueAt"):
        want = datetime.fromisoformat(due_at(show, item["ajastus"], k))
        got = datetime.fromisoformat(back["dueAt"].replace("Z", "+00:00"))
        if got != want:
            print(f"WARN {pid} is due {got.isoformat()} in Buffer, the repo says {want.isoformat()}")
            return False
    if k == "instagram":
        got = sorted((back.get("metadata") or {}).get("collaborators") or [])
        if got != sorted(collaborators(show, item)):
            print(f"WARN {pid} Instagram collaborators {got} differ from {collaborators(show, item)}; fix in Buffer")
            return False
    return True


def summary(created: list[dict], wait: list[dict]) -> None:
    lines = [f"- {p['service']} {p['dueAt'][:16]} {p['tag']}" for p in created]
    if any(p["key"] == "instagram" for p in created):
        lines.append("\nInstagram collab invites go out with each Reel: the invited host accepts them in Instagram.")
    if wait:
        lines.append(f"\n{len(wait)} posts wait for queue room; the daily fill adds them.")
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out and lines:
        with open(out, "a", encoding="utf-8") as f:
            f.write("### Buffer\n\n" + "\n".join(lines) + "\n")


def cmd_verify(names: list[str]) -> int:
    """Every recorded post against the repo (text, collaborators, due time, still there) and
    its clip against R2: a clip re-rendered after scheduling is still the old one in Buffer."""
    show, key = load_show(), api_key()
    if not key:
        print("BUFFER_API_KEY is not set")
        return 2
    bad = 0
    for src in (sources.load(n) for n in names):
        for i, item in enumerate(src.items):
            ids = {k: pid for k, pid in (item.get("julkaisu") or {}).items() if pid}
            if not ids:
                continue
            tag = f"{src.label} #{i + 1}"
            problems, now_tag = head(item.get("video_url") or "")
            have = (item.get("buffer_asset") or {}).get("etag")
            if have and now_tag and have != now_tag:
                problems.append("the clip on R2 changed after it was scheduled: Buffer posts the old "
                                "version (delete those posts and their julkaisu ids, then create again)")
            for p in problems:
                bad += 1
                print(f"FAIL media           {tag}  {p}")
            for k, pid in ids.items():
                ok = check_back(key, show, src, item, k, pid)
                bad += not ok
                print(f"{'ok  ' if ok else 'FAIL'} {k:15} {tag}  {pid}")
    if bad:
        out = os.environ.get("GITHUB_STEP_SUMMARY")
        if out:
            with open(out, "a", encoding="utf-8") as f:
                f.write(f"### Buffer verify\n\n{bad} problem(s): see the log of this run.\n")
    return 1 if bad else 0


def cmd_channels() -> int:
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    org, key = show["some"]["buffer"]["organization_id"], api_key()
    if not key or not org:
        print("needs BUFFER_API_KEY and some.buffer.organization_id in podcast.yaml")
        return 2
    for c in gql(key, CHANNELS, {"input": {"organizationId": org}})["channels"]:
        print(f"{c['service']:10} {c['id']}  {c.get('name', '')}")
    return 0


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    args = [a for a in argv if a != "--dry-run"]
    if not args:
        print(__doc__)
        return 2
    if args[0] == "channels":
        return cmd_channels()
    if args[0] == "fill":
        return run(sources.all_names(), dry, strict=False)
    if args[0] == "verify" and len(args) >= 2:
        return cmd_verify(sources.all_names() if args[1] == "all" else [args[1]])
    if args[0] == "create" and len(args) >= 2:
        return run([args[1]], dry, strict=True)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
