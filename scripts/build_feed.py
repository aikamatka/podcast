#!/usr/bin/env python3
"""Build the podcast RSS feed (Apple / Spotify / Amazon / Podimo / Podcast Index).

    python3 scripts/build_feed.py [--out PATH] [--now ISO] [--planned] [--check] [--offline] [--allow-empty]

Reads podcast.yaml (`syote:`) and every episode. An episode is in the feed only once its
publish time has come: `julkaistu` (a date) at `some.aikataulu.jakso_klo` in
`some.aikavyohyke`, compared with now (or --now, e.g. 2027-01-12T07:00+02:00). Episodes
that share a day get one second apart in episode order, so the highest number is newest
and apps list them in order. The episode also needs `julkaisu.audio_url` (written by
scripts/upload_episode.py); --planned fills a missing one, and a missing cover URL, with
the URL the upload will produce, for a dry run before anything is uploaded.

An episode without `audio_url` is left out of the feed, while scripts/build_site.py shows
it on the site from its date on. So the build fails (exit 1, naming the episode) when an
episode or the trailer has no `audio_url` and its `julkaistu` day has come or is at most
three days away: early enough to upload the mp3 before the publish morning. An undated
draft and a date further away build as before, and so does everything under --planned.

The pre-launch trailer (ennakko.yaml → traileri) is an item too, behind the same gate:
`<itunes:episodeType>trailer</itunes:episodeType>`, no episode number, GUID
`guid_prefix` + "ennakko" (permanent), mp3 at jaksot/ennakko/aikamatka-ennakko.mp3.

Enclosure URLs go through the OP3 prefix (`syote.tilastot_etuliite`) for download stats;
the repo keeps the direct R2 URL. The item description is the YouTube description
(scripts/texts.py). GUIDs are permanent: never change `syote.guid_prefix` after the first
publish, or every app sees the episodes as new.

--check validates the written feed against Apple's requirements: RSS 2.0, the iTunes tags
Apple requires, HTTPS everywhere, enclosure length = the file's real size, and (unless
--offline) HEAD and a byte-range request on the cover and on every enclosure at its origin
(past the OP3 prefix, so checks are not counted as downloads). Exit 0 = ok,
1 = a finding (from --check, or a missing `audio_url` as above). --allow-empty exits 0
without writing when `syote` is incomplete.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, time, timedelta
from email.utils import format_datetime, parsedate_to_datetime
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
from zoneinfo import ZoneInfo

from build_site import slug
from texts import episode_description, fill, load, load_trailer, trailer_description

ROOT = Path(__file__).resolve().parent.parent
COVER = ROOT / "assets" / "kansikuva-3000.jpg"
REQUIRED = ("osoite", "sivu", "guid", "media_osoite", "kansikuva_url", "omistaja_nimi",
            "omistaja_sahkoposti", "guid_prefix")
NS = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
      "podcast": "https://podcastindex.org/namespace/1.0",
      "atom": "http://www.w3.org/2005/Atom"}
USER_AGENT = "aikamatka-build-feed/1"


def cdata(s: str) -> str:
    return "<![CDATA[" + s.replace("]]>", "]]]]><![CDATA[>") + "]]>"


TRAILER = "ennakko"   # GUID suffix and R2 folder of the trailer; never change it
SOON_DAYS = 3         # this close to its date, an episode with no audio_url fails the build


def audio_key(n: int | str) -> str:
    if n == TRAILER:
        return f"jaksot/{TRAILER}/aikamatka-{TRAILER}.mp3"
    return f"jaksot/{n:03d}/aikamatka-{n:03d}.mp3"


def trailer_time(show: dict, tr: dict | None) -> datetime | None:
    """The trailer's publish time: its `julkaistu` at jakso_klo, like an episode."""
    if not tr or not tr.get("julkaistu"):
        return None
    tz = ZoneInfo(show["some"]["aikavyohyke"])
    hh, mm = (int(x) for x in show["some"]["aikataulu"]["jakso_klo"].split(":"))
    return datetime.combine(date.fromisoformat(str(tr["julkaistu"])[:10]), time(hh, mm), tz)


def cover_key(path: Path = COVER) -> str:
    """Content-addressed, so apps fetch the new image when the cover changes."""
    return f"kansi/kansikuva-{hashlib.sha256(path.read_bytes()).hexdigest()[:8]}.jpg"


def publish_times(show: dict, eps: list[dict]) -> dict[int, datetime]:
    """Episode number → aware publish time; same-day episodes one second apart in order."""
    tz = ZoneInfo(show["some"]["aikavyohyke"])
    hh, mm = (int(x) for x in show["some"]["aikataulu"]["jakso_klo"].split(":"))
    out, per_day = {}, {}
    for ep in sorted((e for e in eps if e.get("julkaistu")), key=lambda e: e["numero"]):
        day = date.fromisoformat(str(ep["julkaistu"])[:10])
        k = per_day[day] = per_day.get(day, -1) + 1
        out[ep["numero"]] = datetime.combine(day, time(hh, mm), tz) + timedelta(seconds=k)
    return out


def schedule(show: dict, eps: list[dict], trailer: dict | None = None) -> dict[int | str, datetime]:
    """Publish time of every dated episode (by number) and of the trailer (key TRAILER)."""
    times: dict[int | str, datetime] = dict(publish_times(show, eps))
    if trailer_time(show, trailer):
        times[TRAILER] = trailer_time(show, trailer)
    return times


def label(n: int | str) -> str:
    return "trailer" if n == TRAILER else f"episode {n}"


def missing_audio(show: dict, eps: list[dict], now: datetime, trailer: dict | None = None) -> list[str]:
    """One finding for each dated episode, and for the trailer, that has no `audio_url`
    although its day has come or is at most SOON_DAYS days away.

    build() leaves such an item out of the feed without a word, while build_site.py shows
    the episode on the site. Failing the build three days ahead leaves time to upload the
    mp3; a past date fails too, so an episode cannot drop out of the feed later (say, an
    `audio_url` lost in a hand edit). Undated drafts and dates further away are fine."""
    today = now.astimezone(ZoneInfo(show["some"]["aikavyohyke"])).date()
    dated = [(e["numero"], e, f"episodes/{e['numero']:03d}/episode.yaml",
              f"scripts/upload_episode.py {e['numero']} <episode-folder>")
             for e in sorted(eps, key=lambda e: e["numero"]) if e.get("julkaistu")]
    if trailer and trailer.get("julkaistu"):
        dated.append((TRAILER, trailer, "ennakko.yaml traileri", f"scripts/upload_episode.py {TRAILER} <folder>"))
    bad = []
    for n, ep, where, fix in dated:
        day = date.fromisoformat(str(ep["julkaistu"])[:10])
        left = (day - today).days
        if left > SOON_DAYS or (ep.get("julkaisu") or {}).get("audio_url"):
            continue
        when = ("today" if left == 0 else f"in {left} day{'s' if left > 1 else ''}" if left > 0
                else f"{-left} day{'s' if left < -1 else ''} ago")
        bad.append(f"{label(n)} {ep.get('otsikko')!r}: julkaistu {day} ({when}) but {where} has no "
                   f"julkaisu.audio_url, so it cannot be in the feed: upload the mp3 ({fix}) or move the date")
    return bad


def build(show: dict, eps: list[dict], now: datetime, planned: bool,
          trailer: dict | None = None) -> tuple[str, list[int | str]]:
    """`trailer` is ennakko.yaml → traileri: an itunes:episodeType trailer item with no
    episode number, GUID `guid_prefix` + "ennakko", same publish-time gate as episodes."""
    feed = dict(show["syote"])
    media = feed["media_osoite"].rstrip("/")
    if planned and not feed.get("kansikuva_url"):
        feed["kansikuva_url"] = f"{media}/{cover_key()}"
    prefix = feed.get("tilastot_etuliite") or ""
    explicit = "true" if show["explicit"] else "false"
    times = schedule(show, eps, trailer)
    entries = [(n, trailer if n == TRAILER else next(e for e in eps if e["numero"] == n)) for n in times]
    items, shown = [], []
    for n, ep in sorted(entries, key=lambda x: times[x[0]], reverse=True):
        when = times[n]
        audio = (ep.get("julkaisu") or {}).get("audio_url")
        if planned and not audio:
            audio = f"{media}/{audio_key(n)}"
        if when > now or not audio:
            continue
        if prefix:
            audio = prefix + audio.removeprefix("https://")
        a = (ep.get("media") or {}).get("audio") or {}
        if n == TRAILER:
            link, desc, guid = feed["sivu"], trailer_description(show, ep), TRAILER
            numbering = "      <itunes:episodeType>trailer</itunes:episodeType>"
        else:
            link = f"{feed['sivu'].rstrip('/')}/#jakso-{n}-{slug(ep['otsikko'])}"  # build_site.py's id
            desc, guid = episode_description(show, ep), f"{n:03d}"
            numbering = (f"      <itunes:episode>{n}</itunes:episode>\n"
                         "      <itunes:episodeType>full</itunes:episodeType>")
        items.append(f"""    <item>
      <title>{escape(ep['otsikko'])}</title>
      <itunes:title>{escape(ep['otsikko'])}</itunes:title>
      <link>{escape(link)}</link>
      <description>{cdata(desc)}</description>
      <enclosure url={quoteattr(audio)} length="{int(a.get('koko_tavua', 0))}" type="audio/mpeg"/>
      <guid isPermaLink="false">{escape(feed['guid_prefix'])}{guid}</guid>
      <pubDate>{format_datetime(when)}</pubDate>
{numbering}
      <itunes:duration>{round(float(a.get('kesto_s', 0)))}</itunes:duration>
      <itunes:explicit>{explicit}</itunes:explicit>
    </item>""")
        shown.append(n)
    cats = "\n".join(f"    <itunes:category text={quoteattr(c)}/>" for c in show["kategoria"])
    authors = " & ".join(h["nimi"] for h in show["juontajat"])
    desc = fill(show["johdetut"]["podcast_sarja"]["teksti"], show)
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="{NS['itunes']}" xmlns:atom="{NS['atom']}" xmlns:podcast="{NS['podcast']}">
  <channel>
    <title>{escape(show['nimi'])}</title>
    <link>{escape(feed['sivu'])}</link>
    <atom:link href={quoteattr(feed['osoite'])} rel="self" type="application/rss+xml"/>
    <language>{show['kieli']}</language>
    <description>{cdata(desc)}</description>
    <image><url>{escape(feed['kansikuva_url'])}</url><title>{escape(show['nimi'])}</title><link>{escape(feed['sivu'])}</link></image>
    <itunes:author>{escape(authors)}</itunes:author>
    <itunes:owner><itunes:name>{escape(feed['omistaja_nimi'])}</itunes:name><itunes:email>{escape(feed['omistaja_sahkoposti'])}</itunes:email></itunes:owner>
    <itunes:image href={quoteattr(feed['kansikuva_url'])}/>
{cats}
    <itunes:explicit>{explicit}</itunes:explicit>
    <itunes:type>episodic</itunes:type>
    <podcast:guid>{escape(str(feed['guid']))}</podcast:guid>
    <podcast:locked owner={quoteattr(feed['omistaja_sahkoposti'])}>yes</podcast:locked>
{chr(10).join(items)}
  </channel>
</rss>
"""
    return xml, shown


def http(url: str, method: str = "HEAD", rng: str | None = None) -> tuple[int, dict, str]:
    """Follows redirects (OP3 answers 302); returns status, headers and the final URL."""
    headers = {"User-Agent": USER_AGENT}
    if rng:
        headers["Range"] = rng
    req = urllib.request.Request(url, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, dict(r.headers), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), url
    except urllib.error.URLError as e:
        return 0, {}, f"unreachable: {e.reason}"


def check_media(url: str, ctype: str, length: int | None) -> list[str]:
    bad = []
    status, h, final = http(url)
    if status != 200:
        return [f"HEAD {url}: HTTP {status} {final if not status else ''}".rstrip()]
    if not final.startswith("https://"):
        bad.append(f"{url}: ends at non-HTTPS {final}")
    if h.get("Content-Type", "").split(";")[0].strip() != ctype:
        bad.append(f"{url}: Content-Type {h.get('Content-Type')!r}, not {ctype}")
    if length is not None and int(h.get("Content-Length", -1)) != length:
        bad.append(f"{url}: Content-Length {h.get('Content-Length')} but the feed says {length}")
    status, h, _ = http(url, "GET", "bytes=0-1")
    if status != 206:
        bad.append(f"{url}: byte-range request gave HTTP {status}, not 206")
    return bad


def check(xml: str, now: datetime, offline: bool, prefix: str = "") -> list[str]:
    """Apple's requirements: https://podcasters.apple.com/support/823-podcast-requirements

    Enclosures are fetched at their origin, past the OP3 `prefix`: a check must not count
    as a download, and an OP3 outage must not stop the site deploy."""
    try:
        root = ET.fromstring(xml.encode("utf-8"))
    except ET.ParseError as e:
        return [f"not well-formed XML: {e}"]
    bad = []
    if root.tag != "rss" or root.get("version") != "2.0":
        bad.append("root is not <rss version=\"2.0\">")
    ch = root.find("channel")
    for tag in ("title", "link", "description", "language", "itunes:author", "itunes:image",
                "itunes:category", "itunes:explicit", "itunes:owner/itunes:email", "podcast:guid"):
        el = ch.find(tag, NS)
        if el is None or not ((el.text or "").strip() or el.get("href") or el.get("text")):
            bad.append(f"channel: missing <{tag}>")
    def href(tag: str) -> str:
        el = ch.find(tag, NS)
        return el.get("href", "") if el is not None else ""

    cover = href("itunes:image")
    urls = [("cover", cover), ("link", ch.findtext("link", "")), ("atom:link", href("atom:link"))]
    guids = set()
    for it in ch.findall("item"):
        t = it.findtext("title", "?")
        enc = it.find("enclosure")
        for tag in ("title", "guid", "pubDate", "description"):
            if not (it.findtext(tag) or "").strip():
                bad.append(f"item {t!r}: missing <{tag}>")
        if enc is None or enc.get("type") != "audio/mpeg" or not enc.get("length", "0").isdigit() \
                or int(enc.get("length", "0")) <= 0:
            bad.append(f"item {t!r}: enclosure needs url, type audio/mpeg and a length > 0")
        else:
            urls.append((f"item {t!r} enclosure", enc.get("url", "")))
        g = it.findtext("guid")
        if g in guids:
            bad.append(f"item {t!r}: duplicate guid {g}")
        guids.add(g)
        pub = it.findtext("pubDate")
        if pub and parsedate_to_datetime(pub) > now:
            bad.append(f"item {t!r}: pubDate {pub} is in the future")
    bad += [f"{what}: not HTTPS: {u!r}" for what, u in urls if not u.startswith("https://")]
    if not offline:
        bad += check_media(cover, "image/jpeg", None)
        for it in ch.findall("item"):
            enc = it.find("enclosure")
            if enc is not None:
                url = enc.get("url", "")
                if prefix and url.startswith(prefix):
                    url = "https://" + url.removeprefix(prefix)
                bad += check_media(url, "audio/mpeg", int(enc.get("length", "0")))
    return bad


def main(argv: list[str]) -> int:
    def opt(name: str) -> str | None:
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None

    show, eps = load()
    feed = show.get("syote") or {}
    planned = "--planned" in argv
    missing = [k for k in REQUIRED if not feed.get(k) and not (planned and k == "kansikuva_url")]
    if missing:
        print(f"podcast.yaml syote: missing {', '.join(missing)}; feed not built")
        return 0 if "--allow-empty" in argv else 1
    tz = ZoneInfo(show["some"]["aikavyohyke"])
    now = datetime.fromisoformat(opt("--now")) if opt("--now") else datetime.now(tz)
    if now.tzinfo is None:
        now = now.replace(tzinfo=tz)
    trailer = load_trailer()
    xml, shown = build(show, eps, now, planned, trailer)
    out = Path(opt("--out") or ROOT / "build" / "feed.xml")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(xml, encoding="utf-8")
    times = schedule(show, eps, trailer)
    waiting = sorted((n for n in times if times[n] > now), key=times.get)
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} at {now.isoformat()}: "
          f"items {shown or 'none'}"
          + (f"; not yet: {', '.join(f'{n} ({times[n]:%Y-%m-%d %H:%M:%S})' for n in waiting)}" if waiting else ""))
    # --planned stands in for a missing audio_url, so nothing is missing under it
    bad = [] if planned else missing_audio(show, eps, now, trailer)
    checking = "--check" in argv
    if checking:
        bad += check(xml, now, "--offline" in argv, feed.get("tilastot_etuliite") or "")
    for b in bad:
        print(f"FAIL {b}")
    if bad:
        print(f"{len(bad)} finding(s)")
    elif checking:
        print("feed ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
