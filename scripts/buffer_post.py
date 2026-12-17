#!/usr/bin/env python3
"""Schedule an episode's vertical clips to Instagram, TikTok and YouTube Shorts via Buffer.

    python3 scripts/buffer_post.py channels                 # list channel ids for podcast.yaml
    python3 scripts/buffer_post.py create 3 --dry-run       # print every post it would make
    python3 scripts/buffer_post.py create 3                 # create, read back, write ids
    python3 scripts/buffer_post.py verify 3                 # read every recorded post back

Input: ``episodes/NNN/episode.yaml`` → ``klipit[]``. Each clip needs ``video_url`` (a direct,
non-redirecting HTTPS URL to the mp4, max 1 GB: Buffer fetches it, so GitHub release
links do not work) and ``ajastus``: a date written by ``schedule_clips.py`` (each platform
then posts at its own time from ``some.aikataulu.ajat``) or a full local time. Captions are
built from ``podcast.yaml`` → ``some.kuvateksti``; nobody retypes them.

The post id goes into ``klipit[].julkaisu.<platform>`` the moment Buffer accepts the post,
so a re-run skips it even if a later step fails; then the post is read back and its text
compared with what was sent. A clip already carrying an id is never posted again. Exit 0 =
all good, 1 = finding, failed create (halts) or mismatch (warns, goes on), 2 = usage or
missing key. ``BUFFER_API_KEY`` comes from the environment (GitHub Secret in CI) or
``.env`` in the repo root (git-ignored).

This is a small, fresh client for the Buffer GraphQL API (https://api.buffer.com/graphql),
the same approach the hosts use elsewhere: no MCP tool, no model in the loop.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
URL = "https://api.buffer.com/graphql"
PLATFORMS = {  # episode.yaml key -> Buffer service
    "instagram": "instagram",
    "tiktok": "tiktok",
    "youtube_shorts": "youtube",
}
LIMITS = {"instagram": 2200, "tiktok": 2200, "youtube": 5000}
YOUTUBE_META = {"categoryId": "28", "privacy": "public", "license": "youtube",  # 28 = Science & Technology
                "madeForKids": False, "notifySubscribers": True, "embeddable": True}

CREATE = """mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) { __typename ... on PostActionSuccess { post { id dueAt status } } ... on MutationError { message } } }"""
GET = """query GetPost($input: PostInput!) { post(input: $input) { id status dueAt channelService text } }"""
CHANNELS = """query Channels($input: ChannelsInput!) { channels(input: $input) { id service name } }"""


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


def load(n: int):
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    show["tilit"] = yaml.safe_load((ROOT / "hosts.yml").read_text(encoding="utf-8"))["juontajat"]
    path = ROOT / "episodes" / f"{n:03d}" / "episode.yaml"
    return show, path, yaml.safe_load(path.read_text(encoding="utf-8"))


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


def collaborators(show: dict) -> list[str]:
    """Instagram collab invites, sent with the post: `metadata.instagram.collaborators`,
    bare usernames, up to 5 (developers.buffer.com/types/InstagramPostMetadataInput.md,
    field confirmed by schema introspection 2026-12-17). Each host still accepts the invite."""
    return [h["instagram"].lstrip("@") for h in show["tilit"] if h.get("instagram")]


def caption(show: dict, ep: dict, clip: dict, service: str) -> str:
    return show["some"]["kuvateksti"].format(
        otsikko=clip["otsikko"], teksti=clip["teksti"], numero=ep["numero"], jakso=ep["otsikko"],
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


def plan(show: dict, ep: dict) -> tuple[list[dict], list[str]]:
    """Every post still to create, plus findings that block the whole batch."""
    posts, findings = [], []
    channels = show["some"]["buffer"]["channels"]
    now = datetime.now(ZoneInfo(show["some"]["aikavyohyke"]))
    for i, clip in enumerate(ep.get("klipit") or []):
        tag = f"clip {i + 1}"
        url = clip.get("video_url") or ""
        if not url.startswith("https://"):
            findings.append(f"{tag}: video_url missing or not https")
        if "github.com" in url:
            findings.append(f"{tag}: GitHub URLs redirect; Buffer needs a direct link")
        if not clip.get("ajastus"):
            findings.append(f"{tag}: ajastus missing")
            continue
        for key, service in PLATFORMS.items():
            if (clip.get("julkaisu") or {}).get(key):
                continue  # already posted
            when = due_at(show, clip["ajastus"], key)
            if datetime.fromisoformat(when) <= now:
                findings.append(f"{tag} {service}: {when} is in the past")
            text = caption(show, ep, clip, service)
            if not channels.get(service):
                findings.append(f"{tag}: podcast.yaml has no Buffer channel id for {service}")
                continue
            if len(text) > LIMITS[service]:
                findings.append(f"{tag} {service}: caption {len(text)} > {LIMITS[service]}")
            meta: dict = {}
            if service == "instagram":
                collab = collaborators(show)
                if len(collab) > 5:
                    findings.append(f"{tag}: Instagram allows at most 5 collaborators, hosts.yml has {len(collab)}")
                meta = {"instagram": {"type": "reel", "shouldShareToFeed": True, "collaborators": collab}}
            elif service == "tiktok":
                meta = {"tiktok": {"title": clip["otsikko"][:90]}}
            elif service == "youtube":
                if len(clip["otsikko"]) > 100:
                    findings.append(f"{tag}: YouTube title over 100 chars")
                meta = {"youtube": {"title": clip["otsikko"], **YOUTUBE_META}}
            posts.append({
                "clip": i, "key": key,
                "input": {
                    "channelId": channels[service], "schedulingType": "automatic", "mode": "customScheduled",
                    "dueAt": when, "text": text, "assets": [{"video": {"url": clip.get("video_url")}}],
                    "metadata": meta,
                },
            })
    return posts, findings


def cmd_create(n: int, dry: bool) -> int:
    show, path, ep = load(n)
    posts, findings = plan(show, ep)
    for p in posts:
        i = p["input"]
        collab = i["metadata"].get("instagram", {}).get("collaborators")
        extra = f"  collab: {', '.join('@' + c for c in collab)}" if collab else ""
        print(f"{p['key']:15} clip {p['clip'] + 1}  {i['dueAt']}  {i['text'].splitlines()[0][:60]}{extra}")
    for f in findings:
        print("FAIL", f)
    if findings:
        return 1
    if dry or not posts:
        print(f"{len(posts)} posts {'planned (dry run, nothing sent)' if dry else 'to create'}")
        return 0
    key = api_key()
    if not key:
        print("BUFFER_API_KEY is not set")
        return 2
    created, status = [], 0
    for p in posts:
        res = gql(key, CREATE, {"input": p["input"]})["createPost"]
        if res["__typename"] != "PostActionSuccess":
            print(f"FAIL {p['key']} clip {p['clip'] + 1}: {res.get('message')}")
            status = 1
            break
        # Record the id the moment the post exists, before anything else can fail:
        # a post without an id here would be created again on the next run.
        pid = res["post"]["id"]
        ep["klipit"][p["clip"]].setdefault("julkaisu", {})[p["key"]] = pid
        path.write_text(yaml.safe_dump(ep, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
        created.append(p)
        try:
            back = gql(key, GET, {"input": {"id": pid}})["post"] or {}
        except Exception as e:  # noqa: BLE001 - the post exists; report and go on
            print(f"WARN {pid} created but read-back failed ({e}); run `verify {n}`")
            status = 1
            continue
        if (back.get("text") or "").strip() != p["input"]["text"].strip():
            print(f"WARN {pid} created but its text differs from what was sent; check it in Buffer")
            status = 1
            continue
        print(f"ok   {p['key']:15} clip {p['clip'] + 1}  {pid}  {back.get('dueAt')}")
    report(show, ep, created)
    return status


def report(show: dict, ep: dict, created: list[dict]) -> None:
    """Instagram collab invites go out with each post; each host must accept them, so list
    them here and, in Actions, in the run summary where they are hard to miss."""
    ig = [p for p in created if p["key"] == "instagram"]
    if not ig:
        return
    names = ", ".join(f"@{c}" for c in collaborators(show))
    lines = [f"Instagram collab invites to {names} go out with each post: each host accepts them in Instagram"]
    for p in ig:
        lines.append(f"- clip {p['clip'] + 1}  {ep['klipit'][p['clip']]['julkaisu']['instagram']}  {p['input']['dueAt']}")
    print("\n" + "\n".join(lines))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("### Instagram\n\n" + "\n".join(lines) + "\n")


def cmd_verify(n: int) -> int:
    show, _, ep = load(n)
    key = api_key()
    if not key:
        print("BUFFER_API_KEY is not set")
        return 2
    bad = 0
    for i, clip in enumerate(ep.get("klipit") or []):
        for k, pid in (clip.get("julkaisu") or {}).items():
            if not pid:
                continue
            back = gql(key, GET, {"input": {"id": pid}})["post"]
            ok = bool(back) and (back.get("text") or "").strip() == caption(show, ep, clip, PLATFORMS[k])
            bad += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {k:15} clip {i + 1}  {pid}  {back['status'] if back else 'MISSING'}")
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
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "channels":
        return cmd_channels()
    if argv[0] in ("create", "verify") and len(argv) >= 2:
        n = int(argv[1])
        return cmd_create(n, "--dry-run" in argv) if argv[0] == "create" else cmd_verify(n)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
