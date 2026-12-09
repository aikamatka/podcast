#!/usr/bin/env python3
"""Plan when each episode and its clips go out, and write the dates into episode.yaml.

    python3 scripts/schedule_clips.py episode 4 2027-02-02            # one regular episode
    python3 scripts/schedule_clips.py launch 2027-01-05 1 2 3 --until 2027-01-19
    ... add --write to store the plan; without it nothing is written. An episode that already
    has a different `julkaistu` date is not moved without --force.

episode: the episode goes out on the given date; its clips on the days in
         podcast.yaml → some.aikataulu.klippipaivat (default 1, 5 and 9 days later, before the
         next episode two weeks on).
launch:  several episodes go out the same day; all their clips are spread evenly from the
         day after up to (not including) --until (the next episode's date). Episodes take
         turns, so the feed alternates topics, and each episode's clips keep their order
         (clip 1 = the editor's strongest pick).

Each clip gets `ajastus: YYYY-MM-DD`; buffer_post.py posts it that day at each platform's own
time (some.aikataulu.ajat), so TikTok, Instagram and YouTube Shorts are staggered through
the evening. Days in `ei_paivina` are skipped (episode mode: the next free day; launch
mode: the nearest free day). A clip that already has a
Buffer post id is left alone.
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_show() -> dict:
    return yaml.safe_load((ROOT / "podcast.yaml").read_text(encoding="utf-8"))


def ep_path(n: int) -> Path:
    return ROOT / "episodes" / f"{n:03d}" / "episode.yaml"


def load_ep(n: int) -> dict:
    return yaml.safe_load(ep_path(n).read_text(encoding="utf-8"))


def posted(clip: dict) -> bool:
    return any((clip.get("julkaisu") or {}).values())


def free_day(d: date, skip: set[int], taken: set[date]) -> date:
    while d.weekday() in skip or d in taken:
        d += timedelta(days=1)
    return d


def spread(start: date, end: date, count: int, skip: set[int]) -> list[date]:
    """`count` days spread evenly over [start, end), avoiding skipped weekdays and repeats."""
    span = (end - start).days
    if count == 0:
        return []
    if span < count:
        raise SystemExit(f"{count} clips do not fit in {span} days: move --until later")
    out: list[date] = []
    taken: set[date] = set()
    for i in range(count):
        d = nearest_free(start + timedelta(days=round(i * span / count)), skip, taken, start, end)
        if d is None:
            raise SystemExit(f"clip {i + 1} has no free day before {end}: too many skipped days")
        out.append(d)
        taken.add(d)
    return sorted(out)


def nearest_free(d: date, skip: set[int], taken: set[date], start: date, end: date) -> date | None:
    """The free day in [start, end) closest to `d`, earlier one first on a tie, so the clips
    stay evenly spaced instead of bunching up after a skipped day."""
    for k in range((end - start).days + 1):
        for c in (d - timedelta(days=k), d + timedelta(days=k)):
            if start <= c < end and c.weekday() not in skip and c not in taken:
                return c
    return None


def interleave(eps: list[dict]) -> list[tuple[int, int]]:
    """(episode index, clip index) pairs, episodes taking turns, each keeping its own order."""
    queues = [[(e, c) for c, clip in enumerate(ep.get("klipit") or []) if not posted(clip)] for e, ep in enumerate(eps)]
    out = []
    while any(queues):
        for q in queues:
            if q:
                out.append(q.pop(0))
    return out


def show_plan(show: dict, rows: list[tuple[date, dict, dict]], ep_dates: dict[int, date]) -> None:
    times = show["some"]["aikataulu"]["ajat"]
    for n, d in sorted(ep_dates.items()):
        print(f"{d} {d:%a}  {show['some']['aikataulu']['jakso_klo']}  JAKSO {n}")
    for d, ep, clip in sorted(rows, key=lambda r: r[0]):
        stagger = " / ".join(f"{k.split('_')[0]} {v}" for k, v in times.items())
        print(f"{d} {d:%a}  #{ep['numero']} {clip['otsikko'][:55]:55}  {stagger}")


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[0] not in ("episode", "launch"):
        print(__doc__)
        return 2
    write, force = "--write" in argv, "--force" in argv
    argv = [a for a in argv if a not in ("--write", "--force")]
    show = load_show()
    cfg = show["some"]["aikataulu"]
    skip = set(cfg.get("ei_paivina") or [])

    if argv[0] == "episode":
        n, d0 = int(argv[1]), date.fromisoformat(argv[2])
        eps = [load_ep(n)]
        taken: set[date] = set()
        rows = []
        unposted = [c for c in eps[0].get("klipit") or [] if not posted(c)]
        if len(unposted) > len(cfg["klippipaivat"]):
            print(f"{len(unposted)} clips but only {len(cfg['klippipaivat'])} klippipaivat in podcast.yaml")
            return 1
        for clip, offset in zip(unposted, cfg["klippipaivat"]):
            d = free_day(d0 + timedelta(days=offset), skip, taken)
            taken.add(d)
            rows.append((d, eps[0], clip))
        ep_dates = {n: d0}
    else:
        if "--until" not in argv:
            print("launch needs --until <date of the next episode>")
            return 2
        i = argv.index("--until")
        until = date.fromisoformat(argv[i + 1])
        d0 = date.fromisoformat(argv[1])
        nums = [int(a) for a in argv[2:i]]
        eps = [load_ep(n) for n in nums]
        order = interleave(eps)
        days = spread(d0 + timedelta(days=1), until, len(order), skip)
        rows = [(d, eps[e], eps[e]["klipit"][c]) for d, (e, c) in zip(days, order)]
        ep_dates = {n: d0 for n in nums}

    show_plan(show, rows, ep_dates)
    if not write:
        print("\n(plan only: add --write to store it in episode.yaml)")
        return 0
    moved = [ep["numero"] for ep in eps
             if ep.get("julkaistu") and str(ep["julkaistu"]) != ep_dates[ep["numero"]].isoformat()]
    if moved and not force:
        print(f"\nepisode(s) {moved} already have another julkaistu date: add --force to move them")
        return 1
    for d, ep, clip in rows:
        clip["ajastus"] = d.isoformat()
    for ep in eps:
        ep["julkaistu"] = ep_dates[ep["numero"]].isoformat()
        ep_path(ep["numero"]).write_text(
            yaml.safe_dump(ep, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8"
        )
    print(f"\nwrote ajastus for {len(rows)} clips and julkaistu for {len(eps)} episodes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
