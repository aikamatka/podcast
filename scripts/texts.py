#!/usr/bin/env python3
"""Derive and check every public text from podcast.yaml and episodes/*/episode.yaml.

    python3 scripts/texts.py check            # exit 1 on any finding (CI runs this)
    python3 scripts/texts.py render           # writes texts/*.md, ready to paste
    python3 scripts/texts.py episode 3        # prints episode 3's description (YouTube / RSS)
    python3 scripts/texts.py episode ennakko  # prints the trailer's RSS description

Checks: each derived text fits its platform limit after placeholders are filled; the
hosts appear in screen order (Santeri first) wherever both are named; no derived text
contradicts the canonical `kuvaus` by naming a host with a different title; every
episode has a title, a description and chapters starting at 0:00; the show is spelled
"AIkamatka" (owners' decision 2026-12-08).
"""

from __future__ import annotations

import re
import sys
import unicodedata
import urllib.parse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load():
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    show["tilit"] = yaml.safe_load((ROOT / "hosts.yml").read_text(encoding="utf-8"))["juontajat"]
    eps = []
    for p in sorted((ROOT / "episodes").glob("*/episode.yaml")):
        ep = yaml.safe_load(p.read_text(encoding="utf-8"))
        if ep.get("numero") != int(p.parent.name):
            raise SystemExit(f"{p.parent.name}/episode.yaml: numero {ep.get('numero')!r} does not match its folder")
        eps.append(ep)
    return show, eps


def seconds(t: str) -> int:
    parts = [int(x) for x in t.split(":")]
    return sum(v * 60 ** i for i, v in enumerate(reversed(parts)))


def check_episode(show: dict, ep: dict) -> list[str]:
    """Data an episode needs to be published right. Chapter times must be quoted strings:
    YAML reads an unquoted 1:02 as the number 62, and YouTube would then see no chapters."""
    n, errors = ep.get("numero"), []
    luvut = ep.get("luvut") or []
    prev = -1
    length = ((ep.get("media") or {}).get("video") or {}).get("kesto_s")
    for i, c in enumerate(luvut):
        t = c.get("aika")
        if not (isinstance(t, str) and re.fullmatch(r"\d+(:\d\d){1,2}", t)):
            errors.append(f"episode {n}: chapter {i + 1} time {t!r} must be a quoted \"M:SS\"")
            continue
        s = seconds(t)
        if i == 0 and s != 0:
            errors.append(f"episode {n}: first chapter must start at 0:00 (YouTube chapters)")
        if i and s - prev < 10:
            errors.append(f"episode {n}: chapter {i} is under 10 s or out of order (YouTube chapters)")
        if length and s >= length:
            errors.append(f"episode {n}: chapter {i + 1} starts after the episode ends")
        prev = s
    if luvut and length and length - prev < 10:
        errors.append(f"episode {n}: last chapter is under 10 s (YouTube chapters)")
    for i, c in enumerate(ep.get("klipit") or []):
        for f in ("tiedosto", "otsikko", "teksti"):
            if not isinstance(c.get(f), str) or not c[f].strip():
                errors.append(f"episode {n} clip {i + 1}: missing {f}")
        if c.get("video_url") is not None and not isinstance(c["video_url"], str):
            errors.append(f"episode {n} clip {i + 1}: video_url must be a string")
        if c.get("ajastus") is not None and not re.fullmatch(r"\d{4}-\d\d-\d\d(T.*)?", str(c["ajastus"])):
            errors.append(f"episode {n} clip {i + 1}: ajastus {c['ajastus']!r} is not a date")
    # YouTube rejects < and > in titles and descriptions
    for where, text in [("title", ep.get("otsikko") or ""), ("description", episode_description(show, ep))] + [
        (f"clip {i + 1}", f"{c.get('otsikko') or ''} {c.get('teksti') or ''}") for i, c in enumerate(ep.get("klipit") or [])
    ]:
        if "<" in text or ">" in text:
            errors.append(f"episode {n} {where}: YouTube does not accept < or >")
        if unicodedata.normalize("NFC", text) != text:
            errors.append(f"episode {n} {where}: not NFC (pasted from macOS?), ä counts as two characters")
    return errors


def fill(text: str, show: dict) -> str:
    k = show["kanavat"]
    return text.format(
        kuvaus=" ".join(show["kuvaus"].split()),
        instagram=k["instagram"]["kahva"] or "",
        tiktok=k["tiktok"]["kahva"] or "",
        youtube=k["youtube"]["kahva"] or "",
        youtube_url=k["youtube"]["url"] or "",
        sivusto=show["sivusto"]["osoite"] or "",
    ).strip()


def derived(show: dict) -> dict[str, str]:
    return {key: fill(v["teksti"], show) for key, v in show["johdetut"].items()}


def load_trailer() -> dict | None:
    """ennakko.yaml → traileri: the pre-launch trailer as an item of our own feed."""
    path = ROOT / "ennakko.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None
    return (doc or {}).get("traileri")


def _names(show: dict) -> str:
    return " ja ".join(
        f"{h['nimi']} (https://www.youtube.com/{h['youtube']})" if h.get("youtube") else h["nimi"]
        for h in show["tilit"]
    )


def trailer_description(show: dict, tr: dict) -> str:
    """The trailer's RSS <description>: its own lines, then the show description."""
    return (
        f"{show['nimi']} | {tr['otsikko']}\n\n"
        f"{' '.join(tr['kuvaus'].split())}\n\n"
        f"{derived(show)['podcast_sarja']}\n\n"
        f"Keskustelemassa: {_names(show)}.\n\n"
        f"{' '.join(show['tunnusmusiikki']['kredit'].split())}"
    )


def episode_description(show: dict, ep: dict) -> str:
    """The one episode description: YouTube video description and RSS <description>."""
    names = _names(show)
    chapters = "\n".join(f"{c['aika']} {c['otsikko']}" for c in ep["luvut"])
    return (
        f"{show['nimi']} #{ep['numero']} | {ep['otsikko']}\n\n"
        f"{ep['kuvaus']}\n\n"
        f"Luvut:\n{chapters}\n\n"
        f"Keskustelemassa: {names}.\n\n"
        f"{' '.join(show['tunnusmusiikki']['kredit'].split())}"
    )


def clip_url(show: dict, prefix: str, tiedosto: str) -> str:
    """Where upload_clips.py puts a clip: klippimedia.julkinen_osoite/klipit/<prefix>/<file>."""
    key = urllib.parse.quote(f"klipit/{prefix}/{tiedosto}")  # quoted as upload_clips.py does
    return f"{show['klippimedia']['julkinen_osoite'].rstrip('/')}/{key}"


def check(show: dict, eps: list[dict]) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    hosts = [h["nimi"] for h in show["juontajat"]]
    if [h["nimi"] for h in show["tilit"]] != hosts:
        errors.append("hosts.yml: hosts differ from podcast.yaml juontajat (names or order)")
    for key, text in derived(show).items():
        limit = show["johdetut"][key]["raja"]
        if len(text) > limit:
            errors.append(f"{key}: {len(text)} chars, limit {limit}")
        if all(h in text for h in hosts) and text.index(hosts[0]) > text.index(hosts[1]):
            errors.append(f"{key}: hosts out of screen order (Santeri first)")
        for service in ("instagram", "tiktok"):  # bios name the hosts by handle
            a, b = (f"@{h.get(service)}" for h in show["tilit"][:2])
            if a in text and b in text and text.index(a) > text.index(b):
                errors.append(f"{key}: {service} handles out of screen order (Santeri first)")
        for h in show["juontajat"] if not key.endswith("_avainsanat") else []:
            # a host named with a title must use the canonical title (keyword lists are
            # comma-separated, so a comma after a name there is no title)
            m = re.search(re.escape(h["nimi"]) + r",\s*([^.,]+)", text)
            if m and not h["titteli"].startswith(m.group(1).strip().split(" sekä")[0]):
                errors.append(f"{key}: {h['nimi']} titled {m.group(1)!r}, canonical {h['titteli']!r}")
        if "{" in text:
            errors.append(f"{key}: unfilled placeholder")
    for ep in eps:
        n = ep.get("numero")
        for f in ("otsikko", "kuvaus", "luvut"):
            if not ep.get(f):
                errors.append(f"episode {n}: missing {f}")
        if ep.get("otsikko") and ep.get("luvut"):
            errors += check_episode(show, ep)
        if len(ep.get("luvut") or []) < 3:
            errors.append(f"episode {n}: YouTube needs at least 3 chapters")
        desc = episode_description(show, ep)
        if len(desc) > 5000:
            errors.append(f"episode {n}: description {len(desc)} chars, YouTube limit 5000")
        # owners decided 2026-12-08: the name is written "AIkamatka", never "AI-kamatka"
        if "AI-kamatka" in (ep.get("kuvaus") or "") + (ep.get("otsikko") or ""):
            errors.append(f"episode {n}: spell the show 'AIkamatka', not 'AI-kamatka'")
        ids = [h.get("tunnus") for h in show["tilit"]]
        aik = show["some"]["aikataulu"]
        for c in ep.get("klipit") or []:
            # the link Buffer fetches is exactly this clip's file on the clip domain
            want = clip_url(show, f"{n:03d}" if isinstance(n, int) else str(n), c.get("tiedosto") or "")
            if c.get("video_url") and c["video_url"] != want:
                errors.append(f"episode {n} clip {c.get('tiedosto')}: video_url {c['video_url']!r}, expected {want!r}")
            # a clip never goes out before its episode (a moved julkaistu leaves clips behind)
            if c.get("ajastus"):
                when, start = str(c["ajastus"]), str(ep.get("julkaistu") or "")
                if not start:
                    errors.append(f"episode {n} clip {c.get('tiedosto')}: ajastus {when} but the episode has no julkaistu date")
                else:
                    tz = ZoneInfo(show["some"]["aikavyohyke"])

                    def moment(s: str) -> datetime:  # local unless it carries an offset
                        d = datetime.fromisoformat(s.replace(" ", "T"))
                        return d if d.tzinfo else d.replace(tzinfo=tz)

                    first = moment(f"{start[:10]}T{aik['jakso_klo']}")
                    try:
                        times = ([moment(f"{when}T{t}") for t in aik["ajat"].values()] if len(when) == 10
                                 else [moment(when)])
                    except ValueError:
                        times = []  # the date-format check in check_episode reports it
                    if times and min(times) <= first:
                        errors.append(f"episode {n} clip {c.get('tiedosto')}: ajastus {when} is not after "
                                      f"the episode ({first:%Y-%m-%d %H:%M})")
            if len(c.get("otsikko") or "") > 100:
                errors.append(f"episode {n} clip {c.get('tiedosto')}: title over 100 chars (YouTube Shorts)")
            # Instagram collaborators are the speakers: an empty or unknown list would invite nobody
            p = c.get("puhujat")
            if not p or not isinstance(p, list) or any(x not in ids for x in p):
                errors.append(f"episode {n} clip {c.get('tiedosto')}: puhujat {p!r} must list hosts.yml tunnus values {ids}")
            elif p != [x for x in ids if x in p]:
                errors.append(f"episode {n} clip {c.get('tiedosto')}: puhujat out of screen order (Santeri first)")
    promo = ROOT / "ennakko.yaml"
    ids = [h.get("tunnus") for h in show["tilit"]]
    for i, c in enumerate(((yaml.safe_load(promo.read_text(encoding="utf-8")) or {}) if promo.exists() else {})
                          .get("postaukset") or []):
        where = f"ennakko.yaml #{i + 1}"
        for f in ("tiedosto", "otsikko", "teksti"):
            if not isinstance(c.get(f), str) or not c[f].strip():
                errors.append(f"{where}: missing {f}")
        text = f"{c.get('otsikko') or ''} {c.get('teksti') or ''}"
        if len(c.get("otsikko") or "") > 100:
            errors.append(f"{where}: title over 100 chars (YouTube Shorts)")
        if "<" in text or ">" in text or unicodedata.normalize("NFC", text) != text:
            errors.append(f"{where}: < or > or non-NFC text")
        if "AI-kamatka" in text:
            errors.append(f"{where}: spell the show 'AIkamatka', not 'AI-kamatka'")
        want = clip_url(show, "ennakko", c.get("tiedosto") or "")
        if c.get("video_url") and c["video_url"] != want:
            errors.append(f"{where}: video_url {c['video_url']!r}, expected {want!r}")
        p = c.get("puhujat")
        if not p or any(x not in ids for x in p) or p != [x for x in ids if x in p]:
            errors.append(f"{where}: puhujat {p!r} must list hosts.yml tunnus values in screen order")
    tr = load_trailer()
    if tr is not None:
        for f in ("otsikko", "kuvaus", "julkaistu"):
            if not str(tr.get(f) or "").strip():
                errors.append(f"ennakko.yaml traileri: missing {f}")
        if tr.get("otsikko") and tr.get("kuvaus"):
            text = trailer_description(show, tr)
            if "<" in text or ">" in text or unicodedata.normalize("NFC", text) != text:
                errors.append("ennakko.yaml traileri: < or > or non-NFC text")
            if "AI-kamatka" in text:
                errors.append("ennakko.yaml traileri: spell the show 'AIkamatka', not 'AI-kamatka'")
            if len(text) > 4000:
                errors.append(f"ennakko.yaml traileri: description {len(text)} chars, Apple limit 4000")
        try:
            datetime.fromisoformat(str(tr.get("julkaistu"))[:10])
        except ValueError:
            errors.append(f"ennakko.yaml traileri: julkaistu {tr.get('julkaistu')!r} is not a date")
    aik = show["some"]["aikataulu"]
    for k, v in {"jakso_klo": aik["jakso_klo"], **{f"ajat.{a}": b for a, b in aik["ajat"].items()}}.items():
        # unquoted 17:00 is YAML for 1020, which buffer_post would turn into 10:20
        if not (isinstance(v, str) and re.fullmatch(r"\d\d:\d\d", v)):
            errors.append(f"some.aikataulu.{k}: {v!r} must be a quoted \"HH:MM\"")
    if not show["tunnusmusiikki"]["hyvaksytty"]:
        warnings.append("tunnusmusiikki: not approved yet (docs/tunnusmusiikki.md)")
    return errors, warnings


def render(show: dict, eps: list[dict]) -> None:
    out = ROOT / "texts"
    out.mkdir(exist_ok=True)
    d = derived(show)
    lines = [
        "# Profiilitekstit",
        "",
        "Generoitu: `python3 scripts/texts.py render`. Älä muokkaa käsin, vaan muokkaa `podcast.yaml`.",
        "",
    ]
    for key, text in d.items():
        lines += [f"## {key} ({len(text)}/{show['johdetut'][key]['raja']} merkkiä)", "", "```text", text, "```", ""]
    (out / "profiilit.md").write_text("\n".join(lines), encoding="utf-8")
    for ep in eps:
        (out / f"jakso-{ep['numero']:03d}.md").write_text(
            f"# Jakso {ep['numero']}: {ep['otsikko']}\n\nGeneroitu, älä muokkaa käsin.\n\n"
            f"## YouTube / RSS -kuvaus\n\n```text\n{episode_description(show, ep)}\n```\n",
            encoding="utf-8",
        )
    tr = load_trailer()
    if tr:
        (out / "ennakko.md").write_text(
            f"# Traileri: {tr['otsikko']}\n\nGeneroitu, älä muokkaa käsin.\n\n"
            f"## RSS-kuvaus\n\n```text\n{trailer_description(show, tr)}\n```\n",
            encoding="utf-8",
        )
    print(f"wrote texts/profiilit.md, {len(eps)} episode files" + (" and ennakko.md" if tr else ""))


def main() -> int:
    show, eps = load()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        errors, warnings = check(show, eps)
        for w in warnings:
            print("WARN", w)
        for e in errors:
            print("FAIL", e)
        print(f"{len(errors)} errors, {len(warnings)} warnings")
        return 1 if errors else 0
    if cmd == "render":
        render(show, eps)
        return 0
    if cmd == "episode" and sys.argv[2:3] == ["ennakko"]:
        print(trailer_description(show, load_trailer()))
        return 0
    if cmd == "episode":
        n = int(sys.argv[2])
        print(episode_description(show, next(e for e in eps if e["numero"] == n)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
