#!/usr/bin/env python3
"""Derive and check every public text from podcast.yaml and episodes/*/episode.yaml.

    python3 scripts/texts.py check            # exit 1 on any finding (CI runs this)
    python3 scripts/texts.py render           # writes texts/*.md, ready to paste
    python3 scripts/texts.py episode 3        # prints episode 3's description (YouTube / RSS)

Checks: each derived text fits its platform limit after placeholders are filled; the
hosts appear in screen order (Santeri first) wherever both are named; no derived text
contradicts the canonical `kuvaus` by naming a host with a different title; every
episode has a title, a description and chapters starting at 0:00; the show is spelled
"AIkamatka" (owners' decision 2026-12-08).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load():
    show = yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))
    show["tilit"] = yaml.safe_load((ROOT / "hosts.yml").read_text(encoding="utf-8"))["juontajat"]
    eps = []
    for p in sorted((ROOT / "episodes").glob("*/episode.yaml")):
        eps.append(yaml.safe_load(p.read_text(encoding="utf-8")))
    return show, eps


def fill(text: str, show: dict) -> str:
    k = show["kanavat"]
    return text.format(
        kuvaus=" ".join(show["kuvaus"].split()),
        instagram=k["instagram"]["kahva"] or "",
        tiktok=k["tiktok"]["kahva"] or "",
        youtube=k["youtube"]["kahva"] or "",
        youtube_url=k["youtube"]["url"] or "",
    ).strip()


def derived(show: dict) -> dict[str, str]:
    return {key: fill(v["teksti"], show) for key, v in show["johdetut"].items()}


def episode_description(show: dict, ep: dict) -> str:
    """The one episode description: YouTube video description and RSS <description>."""
    names = " ja ".join(
        f"{h['nimi']} (https://www.youtube.com/{h['youtube']})" if h.get("youtube") else h["nimi"]
        for h in show["tilit"]
    )
    chapters = "\n".join(f"{c['aika']} {c['otsikko']}" for c in ep["luvut"])
    return (
        f"{show['nimi']} #{ep['numero']} | {ep['otsikko']}\n\n"
        f"{ep['kuvaus']}\n\n"
        f"Luvut:\n{chapters}\n\n"
        f"Keskustelemassa: {names}.\n\n"
        f"{' '.join(show['tunnusmusiikki']['kredit'].split())}"
    )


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
        for h in show["juontajat"]:
            # a host named with a title must use the canonical title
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
        if ep.get("luvut") and str(ep["luvut"][0]["aika"]) not in ("0:00", "00:00"):
            errors.append(f"episode {n}: first chapter must start at 0:00 (YouTube chapters)")
        if len(ep.get("luvut") or []) < 3:
            errors.append(f"episode {n}: YouTube needs at least 3 chapters")
        desc = episode_description(show, ep)
        if len(desc) > 5000:
            errors.append(f"episode {n}: description {len(desc)} chars, YouTube limit 5000")
        # owners decided 2026-12-08: the name is written "AIkamatka", never "AI-kamatka"
        if "AI-kamatka" in ep.get("kuvaus", "") + ep.get("otsikko", ""):
            errors.append(f"episode {n}: spell the show 'AIkamatka', not 'AI-kamatka'")
        for c in ep.get("klipit") or []:
            if len(c.get("otsikko", "")) > 100:
                errors.append(f"episode {n} clip {c['tiedosto']}: title over 100 chars (YouTube Shorts)")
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
    print(f"wrote texts/profiilit.md and {len(eps)} episode files")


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
    if cmd == "episode":
        n = int(sys.argv[2])
        print(episode_description(show, next(e for e in eps if e["numero"] == n)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
