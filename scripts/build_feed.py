#!/usr/bin/env python3
"""Build the podcast RSS feed (Apple / Spotify / Podimo / Amazon / Podcast Index) into build/feed.xml.

    python3 scripts/build_feed.py [--allow-empty]

Only for the self-hosted option in docs/julkaisu.md: a hosting service builds its own feed.
Reads podcast.yaml (`syote:` section) and every episode with `julkaistu` and
`julkaisu.audio_url` set. The description of each item is the same text as the YouTube
description (scripts/texts.py). GUIDs are permanent: never change `syote.guid_prefix` after
the first publish, or every app will see the episodes as new.
"""

from __future__ import annotations

import sys
from datetime import datetime, time
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from texts import episode_description, load

ROOT = Path(__file__).resolve().parent.parent


def cdata(s: str) -> str:
    return "<![CDATA[" + s.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def main() -> int:
    show, eps = load()
    feed = show.get("syote") or {}
    missing = [k for k in ("osoite", "sivu", "kansikuva_url", "omistaja_nimi", "omistaja_sahkoposti", "guid_prefix") if not feed.get(k)]
    if missing:
        print(f"podcast.yaml syote: missing {', '.join(missing)}")
        return 0 if "--allow-empty" in sys.argv else 1
    tz = ZoneInfo(show["some"]["aikavyohyke"])
    items = []
    for ep in sorted(eps, key=lambda e: e["numero"], reverse=True):
        pub, audio = ep.get("julkaistu"), (ep.get("julkaisu") or {}).get("audio_url")
        if not pub or not audio:
            continue
        a = (ep.get("media") or {}).get("audio") or {}
        when = datetime.combine(datetime.fromisoformat(str(pub)).date(), time(6, 0), tz)
        secs = int(a.get("kesto_s", 0))
        items.append(f"""    <item>
      <title>{escape(ep['otsikko'])}</title>
      <description>{cdata(episode_description(show, ep))}</description>
      <enclosure url="{escape(audio)}" length="{a.get('koko_tavua', 0)}" type="audio/mpeg"/>
      <guid isPermaLink="false">{escape(feed['guid_prefix'])}{ep['numero']:03d}</guid>
      <pubDate>{format_datetime(when)}</pubDate>
      <itunes:episode>{ep['numero']}</itunes:episode>
      <itunes:episodeType>full</itunes:episodeType>
      <itunes:duration>{secs}</itunes:duration>
      <itunes:explicit>{'true' if show['explicit'] else 'false'}</itunes:explicit>
    </item>""")
    cats = "\n".join(f'    <itunes:category text="{escape(c)}"/>' for c in show["kategoria"])
    authors = " & ".join(h["nimi"] for h in show["juontajat"])
    desc = " ".join(show["kuvaus"].split())
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:podcast="https://podcastindex.org/namespace/1.0">
  <channel>
    <title>{escape(show['nimi'])}</title>
    <link>{escape(feed['sivu'])}</link>
    <atom:link href="{escape(feed['osoite'])}" rel="self" type="application/rss+xml"/>
    <language>{show['kieli']}</language>
    <description>{cdata(desc)}</description>
    <itunes:author>{escape(authors)}</itunes:author>
    <itunes:owner><itunes:name>{escape(feed['omistaja_nimi'])}</itunes:name><itunes:email>{escape(feed['omistaja_sahkoposti'])}</itunes:email></itunes:owner>
    <itunes:image href="{escape(feed['kansikuva_url'])}"/>
{cats}
    <itunes:explicit>{'true' if show['explicit'] else 'false'}</itunes:explicit>
    <itunes:type>episodic</itunes:type>
    <podcast:locked>yes</podcast:locked>
{chr(10).join(items)}
  </channel>
</rss>
"""
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    (out / "feed.xml").write_text(xml, encoding="utf-8")
    print(f"wrote build/feed.xml ({len(items)} episodes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
