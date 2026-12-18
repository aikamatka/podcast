"""Where social posts come from, for upload_clips.py and buffer_post.py.

A source is named on the command line:

- ``3`` (an episode number): ``episodes/003/episode.yaml`` → ``klipit[]``, clips hosted at
  ``klipit/003/<tiedosto>``, captions from ``podcast.yaml`` → ``some.kuvateksti``.
- ``ennakko``: ``ennakko.yaml`` → ``postaukset[]``, posts that belong to no single episode
  (the pre-launch trailer), hosted at ``klipit/ennakko/<tiedosto>``, captions from
  ``some.kuvateksti_ennakko``.

Every item has the same fields: ``tiedosto``, ``otsikko``, ``teksti``, ``puhujat``,
``video_url``, ``ajastus``, ``julkaisu.{instagram,tiktok,youtube_shorts}`` and, once
uploaded to Buffer, ``buffer_asset``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PROMO = "ennakko"


@dataclass
class Source:
    name: str          # "3" or "ennakko"
    path: Path
    doc: dict
    key: str           # list key in doc: klipit / postaukset
    prefix: str        # R2 folder under klipit/
    template: str      # podcast.yaml some.<template>

    @property
    def items(self) -> list[dict]:
        return self.doc.get(self.key) or []

    @property
    def label(self) -> str:
        return "ennakko" if self.name == PROMO else f"jakso {self.name}"

    def save(self) -> None:
        self.path.write_text(yaml.safe_dump(self.doc, allow_unicode=True, sort_keys=False, width=100),
                             encoding="utf-8")


def load(name: str) -> Source:
    if name == PROMO:
        path = ROOT / "ennakko.yaml"
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
        return Source(PROMO, path, doc or {}, "postaukset", PROMO, "kuvateksti_ennakko")
    if not name.isdigit():
        raise SystemExit(f"source must be an episode number or '{PROMO}', got {name!r}")
    n = int(name)
    path = ROOT / "episodes" / f"{n:03d}" / "episode.yaml"
    return Source(str(n), path, yaml.safe_load(path.read_text(encoding="utf-8")), "klipit", f"{n:03d}", "kuvateksti")


def all_names() -> list[str]:
    names = [str(int(p.parent.name)) for p in sorted((ROOT / "episodes").glob("[0-9][0-9][0-9]/episode.yaml"))]
    return ([PROMO] if (ROOT / "ennakko.yaml").exists() else []) + names
