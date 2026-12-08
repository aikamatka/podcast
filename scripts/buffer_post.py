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

Every created post is read back and its text compared with what was sent; the post id goes
into ``klipit[].julkaisu.<platform>`` so a re-run skips it. A clip already carrying an id is
never posted again. Exit 0 = all good, 1 = finding or mismatch (halts at once), 2 = usage
or missing key. ``BUFFER_API_KEY`` comes from the environment (GitHub Secret in CI) or
``.env`` in the repo root (git-ignored).

This is a small, fresh client for the Buffer GraphQL API (https://api.buffer.com/graphql),
the same approach the hosts use elsewhere: no MCP tool, no model in the loop.
"""

from __future__ import annotations

import json
import os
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
    """Instagram collab invites: Buffer's API has no field for them (lavanti-2027 found the
    same in 2026-10), so they are printed as a step to finish in Buffer before publishing."""
    return [h["instagram"] for h in show["tilit"] if h.get("instagram")]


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
        local = f"{local}T{show['some']['aikataulu']['ajat'][key]}"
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
        if not clip.get("video_url", "").startswith("https://"):
            findings.append(f"{tag}: video_url missing or not https")
        if "github.com" in clip.get("video_url", ""):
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
                meta = {"instagram": {"type": "reel", "shouldShareToFeed": True}}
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
        print(f"{p['key']:15} clip {p['clip'] + 1}  {i['dueAt']}  {i['text'].splitlines()[0][:60]}")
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
    for p in posts:
        res = gql(key, CREATE, {"input": p["input"]})["createPost"]
        if res["__typename"] != "PostActionSuccess":
            print(f"FAIL {p['key']} clip {p['clip'] + 1}: {res.get('message')}")
            return 1
        pid = res["post"]["id"]
        back = gql(key, GET, {"input": {"id": pid}})["post"]
        if (back or {}).get("text", "").strip() != p["input"]["text"].strip():
            print(f"FAIL read-back of {pid} differs from what was sent; check it in Buffer")
            return 1
        ep["klipit"][p["clip"]].setdefault("julkaisu", {})[p["key"]] = pid
        path.write_text(yaml.safe_dump(ep, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
        print(f"ok   {p['key']:15} clip {p['clip'] + 1}  {pid}  {back['dueAt']}")
    ig = [p for p in posts if p["key"] == "instagram"]
    if ig:
        names = ", ".join(f"@{c}" for c in collaborators(show))
        print(f"\nTODO in Buffer before each Instagram post goes out: add collaborators {names}")
        for p in ig:
            print(f"  clip {p['clip'] + 1}  {ep['klipit'][p['clip']]['julkaisu']['instagram']}  {p['input']['dueAt']}")
    return 0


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
            ok = back and back["text"].strip() == caption(show, ep, clip, PLATFORMS[k])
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
