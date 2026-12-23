#!/usr/bin/env python3
"""Check what is live against the repo: the public feed, and the mp3s behind it.

    python3 scripts/check_live.py feed [--now ISO] [--wait SECONDS] [--feed URL|FILE] [--dry-run]
    python3 scripts/check_live.py media [--dry-run]

feed: fetches the public feed (podcast.yaml syote.osoite, redirects followed, as a podcast
app does) and fails unless every episode whose publish time has come is an item in it,
with the enclosure URL and length the repo gives it. "Has come" is `julkaistu` at
some.aikataulu.jakso_klo compared with now (or --now), the gate of scripts/build_feed.py,
and the trailer counts as an episode. What the repo gives is read from the feed that
build_feed.py builds for that moment, so the two cannot drift apart. An item the repo does
not publish at that moment fails too: it went out early, or the feed is not ours. So does a
guid that two items share. --wait
keeps asking for that many seconds before it gives up, because right after a deploy a
cache may still hold the previous feed (Pages serves it with max-age=600). --feed reads
another URL, or a file, instead.

media: asks, without credentials, whether the mp3 of every dated episode and of the trailer
answers at its recorded `audio_url` the way Apple fetches it: HTTPS, 200 with no redirect,
audio/mpeg, the size in media.audio.koko_tavua, byte ranges (the check that
scripts/upload_episode.py makes after an upload). The feed build fetches an mp3 only once
its episode is in the feed, which is the publish morning; this finds a lost or replaced
file before that. An item with no audio_url yet is skipped: build_feed.py fails for it
from three days before its date. A problem counts only when three looks ten seconds apart
all have one, so a dropped connection does not turn a run red, and an mp3 that cannot be
read at all is a finding that names it, after which the rest are still checked.

--dry-run prints what would be fetched and what is expected, and fetches nothing.
Exit 0 = all good, 1 = a finding, 2 = usage.

The `pages` workflow runs `feed` after every deploy, and `live-check` runs both daily.
"""

from __future__ import annotations

import http.client
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from build_feed import REQUIRED, build, label, schedule
from texts import load, load_trailer
from upload_episode import check_url

USER_AGENT = "aikamatka-check-live/1"
POLL_S = 20             # between looks under --wait
MEDIA_LOOKS = 3         # looks at one mp3 before its problems count
MEDIA_PAUSE_S = 10      # between them
MAX_BYTES = 5_000_000   # the feed is a few kB; never read an endless answer
FLAGS = {  # per command: option → takes a value
    "feed": {"--now": True, "--wait": True, "--feed": True, "--dry-run": False},
    "media": {"--dry-run": False},
}


@dataclass(frozen=True)
class Item:
    what: str        # "episode 3" or "trailer"
    title: str
    guid: str
    url: str         # enclosure URL as apps get it, stats prefix included
    length: str      # enclosure length in bytes
    when: datetime   # publish time


def items(xml: bytes) -> dict[str, dict[str, str]]:
    """guid → title, enclosure url and length, in feed order. ValueError if it is no feed,
    or if two items share a guid: an app keeps one of them, and not always the right one."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as e:
        raise ValueError(f"not well-formed XML: {e}") from None
    ch = root.find("channel")
    if root.tag != "rss" or ch is None:
        raise ValueError(f"not an RSS feed: the root element is <{root.tag}>")
    out = {}
    for it in ch.findall("item"):
        enc = it.find("enclosure")
        guid = (it.findtext("guid") or "").strip()
        if guid in out:
            raise ValueError(f"two items share the guid {guid!r}")
        out[guid] = {
            "title": (it.findtext("title") or "").strip(),
            "url": enc.get("url", "") if enc is not None else "",
            "length": enc.get("length", "") if enc is not None else "",
        }
    return out


def expected(show: dict, eps: list[dict], trailer: dict | None,
             now: datetime) -> tuple[list[Item], list[str], list[str]]:
    """What must be live at `now`: the due items, newest first; the findings that need no
    network (a due item with no audio_url, which no feed can hold); and what still waits."""
    times = schedule(show, eps, trailer)
    xml, shown = build(show, eps, now, False, trailer)
    built = list(items(xml.encode("utf-8")).items())
    if len(built) != len(shown):
        raise RuntimeError(f"build_feed.py built {len(built)} items for {shown}")
    want = [Item(label(n), got["title"], guid, got["url"], got["length"], times[n])
            for n, (guid, got) in zip(shown, built)]   # build() writes the items in this order
    by_time = sorted(times, key=times.get)
    bad = [f"{label(n)} is due ({times[n]:%Y-%m-%d %H:%M:%S}) but has no audio_url in the repo, "
           "so no feed can hold it" for n in by_time if times[n] <= now and n not in shown]
    waiting = [f"{label(n)} ({times[n]:%Y-%m-%d %H:%M:%S})" for n in by_time if times[n] > now]
    return want, bad, waiting


def compare(want: list[Item], live: dict[str, dict[str, str]]) -> list[tuple[str, list[str]]]:
    """(what, problems) for each item the repo expects, then for each item only the live
    feed has. No problems = that item is fine."""
    rows = []
    for w in want:
        got = live.get(w.guid)
        if got is None:
            rows.append((w.what, [f"due since {w.when:%Y-%m-%d %H:%M:%S} but not in the live feed "
                                  f"(no item with guid {w.guid})"]))
            continue
        problems = []
        if got["url"] != w.url:
            problems.append(f"enclosure url {got['url']!r}, the repo gives {w.url!r}")
        if got["length"] != w.length:
            problems.append(f"enclosure length {got['length'] or 'missing'}, the repo gives {w.length}")
        rows.append((w.what, problems))
    known = {w.guid for w in want}
    rows += [(f"item {guid or '(no guid)'} {got['title']!r}",
              ["in the live feed, but the repo does not publish it at this time"])
             for guid, got in live.items() if guid not in known]
    return rows


def fetch(src: str) -> bytes:
    """The feed at a URL (redirects followed, as apps do) or in a local file."""
    if not src.startswith(("https://", "http://")):
        return Path(src).read_bytes()
    req = urllib.request.Request(src, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(MAX_BYTES)


def look(src: str, want: list[Item]) -> list[tuple[str, list[str]]]:
    """One look at the feed at `src`: compare()'s rows, or one row saying it cannot be read."""
    try:
        live = items(fetch(src))
    except urllib.error.HTTPError as e:
        return [(src, [f"HTTP {e.code}"])]
    except urllib.error.URLError as e:
        return [(src, [f"unreachable: {e.reason}"])]
    except (OSError, http.client.HTTPException, ValueError) as e:
        return [(src, [str(e) or type(e).__name__])]
    return compare(want, live)


def parse(argv: list[str], flags: dict[str, bool]) -> dict[str, str]:
    """Options as a dict. ValueError for an unknown option or a missing or empty value: a
    typo must not turn `--wait 600` into no wait at all, nor an empty `--now` (a workflow
    output that did not arrive) into the wall clock."""
    opts, i = {}, 0
    while i < len(argv):
        name = argv[i]
        if name not in flags:
            raise ValueError(f"unknown option {name}")
        if not flags[name]:
            opts[name], i = "yes", i + 1
        elif i + 1 >= len(argv) or not argv[i + 1].strip():
            raise ValueError(f"{name} needs a value")
        else:
            opts[name], i = argv[i + 1], i + 2
    return opts


def feed_main(opts: dict[str, str]) -> int:
    show, eps = load()
    tz = ZoneInfo(show["some"]["aikavyohyke"])
    try:
        wait = int(opts.get("--wait") or 0)
        now = datetime.fromisoformat(opts["--now"]) if opts.get("--now") else datetime.now(tz)
    except ValueError as e:
        print(f"--wait takes seconds and --now an ISO time such as 2027-01-12T07:00:59 ({e})")
        return 2
    if now.tzinfo is None:
        now = now.replace(tzinfo=tz)
    conf = show.get("syote") or {}
    missing = [k for k in REQUIRED if not conf.get(k)]
    if missing:
        print(f"FAIL podcast.yaml syote: missing {', '.join(missing)}, so there is no feed to check")
        return 1
    src = opts.get("--feed") or conf["osoite"]
    want, bad, waiting = expected(show, eps, load_trailer(), now)
    due = f"{len(want)} due" if want else "nothing due yet"

    if "--dry-run" in opts:
        print(f"would fetch {src} and expect, at {now.isoformat()}: {due}")
        for w in want:
            print(f"     {w.what}  {w.guid}  {w.length} bytes  {w.url}")
        rows = []
    else:
        print(f"feed {src} at {now.isoformat()}: {due}", flush=True)
        # an audio_url missing from the repo does not appear by waiting
        deadline = time.monotonic() + (0 if bad else wait)
        while True:
            rows = look(src, want)
            left = deadline - time.monotonic()
            if left <= 0 or not any(problems for _, problems in rows):
                break
            print(f"not yet: {sum(bool(p) for _, p in rows)} finding(s), looking again in "
                  f"{min(POLL_S, left):.0f} s (giving up in {left:.0f} s)", flush=True)
            time.sleep(min(POLL_S, left))
        by_what = {w.what: w for w in want}
        for what, problems in rows:
            w = by_what.get(what)
            print(f"FAIL {what}  {'; '.join(problems)}" if problems
                  else f"ok   {what}  {w.guid}  {w.length} bytes  {w.url}")
    if waiting:
        print(f"not due yet: {', '.join(waiting)}")
    for b in bad:
        print(f"FAIL {b}")
    findings = len(bad) + sum(bool(problems) for _, problems in rows)
    if "--dry-run" in opts:
        print("dry run: nothing fetched")
    if findings:
        print(f"{findings} finding(s)")
    elif "--dry-run" not in opts:
        print("live feed ok")
    return 1 if findings else 0


def check_media(url: str, size: int) -> list[str]:
    """check_url's findings for one mp3. A connection that stalls or drops after it opened
    is a finding as well, where check_url would let the error through."""
    try:
        return check_url(url, "audio/mpeg", size)
    except (OSError, http.client.HTTPException, ValueError) as e:
        return [f"could not be read: {str(e) or type(e).__name__}"]


def media_main(opts: dict[str, str]) -> int:
    _, eps = load()
    dry = "--dry-run" in opts
    targets = [(label(e["numero"]), e) for e in sorted(eps, key=lambda e: e["numero"])]
    trailer = load_trailer()
    if trailer:
        targets.append(("trailer", trailer))
    bad = 0
    for what, ep in targets:
        url = (ep.get("julkaisu") or {}).get("audio_url")
        size = int(((ep.get("media") or {}).get("audio") or {}).get("koko_tavua") or 0)
        if not ep.get("julkaistu"):
            print(f"skip {what}  no julkaistu date")
        elif not url:
            print(f"skip {what}  no audio_url yet (julkaistu {str(ep['julkaistu'])[:10]})")
        elif not size:
            bad += 1
            print(f"FAIL {what}  {url}  media.audio.koko_tavua is not recorded")
        elif dry:
            print(f"would check {what}  {url}  audio/mpeg, {size} bytes")
        else:
            for looks_left in range(MEDIA_LOOKS - 1, -1, -1):
                problems = check_media(url, size)
                if not problems or not looks_left:
                    break
                print(f"not yet: {what}  {'; '.join(problems)}; looking again in {MEDIA_PAUSE_S} s", flush=True)
                time.sleep(MEDIA_PAUSE_S)
            bad += bool(problems)
            print(f"{'ok  ' if not problems else 'FAIL'} {what}  {url}  {'; '.join(problems) or f'{size} bytes'}",
                  flush=True)
    if dry:
        print("dry run: nothing fetched")
    if bad:
        print(f"{bad} finding(s)")
    elif not dry:
        print("media ok")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    try:
        if cmd not in FLAGS:
            raise ValueError(f"unknown command {cmd}" if cmd else "no command given")
        opts = parse(argv[1:], FLAGS[cmd])
    except ValueError as e:
        print(f"{e}\n{__doc__}")
        return 2
    return feed_main(opts) if cmd == "feed" else media_main(opts)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
