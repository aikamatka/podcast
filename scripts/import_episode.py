#!/usr/bin/env python3
"""Import one finished episode's public metadata into episodes/NNN/.

    python3 scripts/import_episode.py <delivered-folder> <number>

Reads only the public files that the Video-editori finishing step writes next to the
episode: ``ai-kamatka-NN_kuvaus.txt`` (the YouTube description), ``ai-kamatka-NN_pikkukuva.jpg``
(thumbnail), ``someklipit/ai-kamatka-NN-klipit.txt`` (clip titles and captions), and
probes ``ai-kamatka-NN.mp3`` / ``.mp4`` for duration and size. Nothing else in the folder
is opened: the editor's internal notes file stays private. Media files are never copied into git.

Writes ``episodes/NNN/episode.yaml`` and ``episodes/NNN/pikkukuva.jpg`` (re-encoded,
so no EXIF or other metadata is carried over). The delivered folder's path is not
written anywhere.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TITLE_RE = re.compile(r"^AI-?kamatka\s*#(\d+)\s*\|\s*(.+)$")
CHAPTER_RE = re.compile(r"^(\d+(?::\d\d){1,2})\s+(.+)$")


def parse_kuvaus(text: str) -> dict:
    lines = text.strip().splitlines()
    m = TITLE_RE.match(lines[0].strip())
    if not m:
        raise SystemExit(f"first line is not 'AI-kamatka #N | title': {lines[0]!r}")
    body, chapters, section = [], [], "body"
    for line in lines[1:]:
        s = line.strip()
        if s.startswith("Luvut:"):
            section = "luvut"
            continue
        if s.startswith("Keskustelemassa:") or s.startswith("Tunnusmusiikki:"):
            section = "loppu"
            continue
        if section == "body" and s:
            body.append(s)
        elif section == "luvut" and s:
            c = CHAPTER_RE.match(s)
            if c:
                chapters.append({"aika": c.group(1), "otsikko": c.group(2)})
    # The editor still writes the old "AI-kamatka"; the name is spelled "AIkamatka".
    kuvaus = re.sub(r"AI-kamatka", "AIkamatka", " ".join(body))
    return {"numero": int(m.group(1)), "otsikko": m.group(2).strip(), "kuvaus": kuvaus, "luvut": chapters}


def parse_klipit(text: str) -> list[dict]:
    clips, cur = [], None
    for line in text.splitlines():
        if line.strip().endswith(".mp4") and not line.startswith(" "):
            cur = {"tiedosto": line.strip()}
            clips.append(cur)
        elif cur is not None and ":" in line:
            key, _, val = line.strip().partition(":")
            key = key.strip().lower()
            if key == "otsikko":
                cur["otsikko"] = val.strip()
            elif key == "teksti":
                cur["teksti"] = val.strip()
            elif key == "puhujat":  # who speaks in the clip (hosts.yml `tunnus`), screen order
                cur["puhujat"] = [p.strip().lower() for p in val.split(",") if p.strip()]
            elif key == "lähde":
                r = re.search(r"([\d.]+)-([\d.]+)\s*s", val)
                if r:
                    cur["lahde_s"] = [float(r.group(1)), float(r.group(2))]
    for c in clips:
        c["julkaisu"] = {"instagram": None, "tiktok": None, "youtube_shorts": None}
    return clips


def probe(path: Path) -> dict | None:
    if not path.exists():
        return None
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout
    f = json.loads(out)["format"]
    return {"kesto_s": round(float(f["duration"]), 1), "koko_tavua": int(f["size"])}


def keep_state(new: dict, old: dict) -> None:
    """A re-import refreshes the texts and media facts but keeps the publishing state:
    `julkaistu`, every non-empty `julkaisu` value, keys added later by other scripts (e.g.
    `youtube_id`), and per clip (matched by `tiedosto`) `ajastus`, `video_url`, `julkaisu`.
    Losing those would make buffer_post.py post the clips a second time."""
    if old.get("julkaistu"):
        new["julkaistu"] = old["julkaistu"]
    for k, v in (old.get("julkaisu") or {}).items():
        if v:
            new["julkaisu"][k] = v
    for k, v in old.items():
        new.setdefault(k, v)
    by_file = {c.get("tiedosto"): c for c in old.get("klipit") or [] if c.get("tiedosto")}
    for clip in new["klipit"]:
        for k, v in (by_file.pop(clip.get("tiedosto"), None) or {}).items():
            if k == "julkaisu":
                clip[k] = {**(clip.get(k) or {}), **{p: i for p, i in (v or {}).items() if i}}
            elif k not in clip and v is not None:  # state added after import (ajastus, video_url)
                clip[k] = v
    for f, c in by_file.items():
        if c.get("julkaisu") and any(c["julkaisu"].values()):
            raise SystemExit(f"clip {f} is already posted but no longer in the clip list: fix by hand")


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src, n =Path(sys.argv[1]).expanduser(), int(sys.argv[2])
    stem = f"ai-kamatka-{n:02d}"
    meta = parse_kuvaus((src / f"{stem}_kuvaus.txt").read_text(encoding="utf-8"))
    if meta["numero"] != n:
        raise SystemExit(f"{stem}_kuvaus.txt says episode #{meta['numero']}, expected #{n}")

    klipit_txt = src / "someklipit" / f"{stem}-klipit.txt"
    episode = {
        "numero": n,
        "otsikko": meta["otsikko"],
        "julkaistu": None,  # ISO date once it is out
        "kuvaus": meta["kuvaus"],
        "luvut": meta["luvut"],
        "media": {
            "video": probe(src / f"{stem}.mp4"),
            "audio": probe(src / f"{stem}.mp3"),
        },
        "julkaisu": {"youtube_id": None, "audio_url": None, "spotify_url": None, "apple_url": None},
        "klipit": parse_klipit(klipit_txt.read_text(encoding="utf-8")) if klipit_txt.exists() else [],
    }
    out = ROOT / "episodes" / f"{n:03d}"
    out.mkdir(parents=True, exist_ok=True)
    if (out / "episode.yaml").exists():
        keep_state(episode, yaml.safe_load((out / "episode.yaml").read_text(encoding="utf-8")) or {})
    (out / "episode.yaml").write_text(
        yaml.safe_dump(episode, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8"
    )
    thumb = src / f"{stem}_pikkukuva.jpg"
    if thumb.exists():
        from PIL import Image

        with Image.open(thumb) as im:
            im.convert("RGB").save(out / "pikkukuva.jpg", "JPEG", quality=90)  # no exif passed on
    print(f"wrote episodes/{n:03d}/episode.yaml ({len(episode['luvut'])} chapters, {len(episode['klipit'])} clips)")


if __name__ == "__main__":
    main()
