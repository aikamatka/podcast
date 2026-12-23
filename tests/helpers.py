"""Shared by the tests: the scripts on the import path, a made-up repo state, no network.

    python3 -m unittest discover -s tests

The show is the real podcast.yaml with its feed block and publish clock replaced by fixed
values, and the episodes are made up. So a test depends on no real episode, date or
address, and block_network() makes any attempt to connect fail the test.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from texts import load  # noqa: E402  (needs the path above)

FIXTURES = Path(__file__).resolve().parent / "fixtures"
MEDIA = "https://media.example.org"
STATS = "https://stats.example.org/e/"   # stands in for the OP3 prefix

_no_network = [mock.patch(name, side_effect=AssertionError("a test tried to use the network"))
               for name in ("socket.getaddrinfo", "socket.socket.connect")]   # no lookup, no connection


def block_network() -> None:
    for p in _no_network:
        p.start()


def unblock_network() -> None:
    for p in _no_network:
        p.stop()


def show() -> dict:
    s, _ = load()
    s["syote"] = {
        "osoite": "https://feed.example.org/",
        "tiedosto_url": "https://example.org/feed.xml",
        "sivu": "https://example.org/",
        "guid": "00000000-0000-5000-8000-000000000000",
        "media_osoite": MEDIA,
        "tilastot_etuliite": STATS,
        "kansikuva_url": f"{MEDIA}/kansi/kansikuva-00000000.jpg",
        "omistaja_nimi": "Testi",
        "omistaja_sahkoposti": "omistaja@example.org",
        "guid_prefix": "testi-",
    }
    s["some"]["aikavyohyke"] = "Europe/Helsinki"
    s["some"]["aikataulu"]["jakso_klo"] = "07:00"
    return s


def episode(n: int, julkaistu: str | None, audio: bool = True) -> dict:
    """Episode n as import_episode.py writes it: n kB + n bytes of mp3, uploaded unless audio=False."""
    return {
        "numero": n,
        "otsikko": f"Testijakso {n}",
        "julkaistu": julkaistu,
        "kuvaus": f"Testijakson {n} kuvaus.",
        "luvut": [{"aika": "0:00", "otsikko": "Alku"}, {"aika": "1:00", "otsikko": "Keskikohta"},
                  {"aika": "2:00", "otsikko": "Loppu"}],
        "media": {"audio": {"kesto_s": 600.0 + n, "koko_tavua": 1000 + n}},
        "julkaisu": {"audio_url": f"{MEDIA}/jaksot/{n:03d}/aikamatka-{n:03d}.mp3" if audio else None},
        "klipit": [],
    }


def trailer(julkaistu: str | None = "2027-01-07", audio: bool = True) -> dict:
    """ennakko.yaml → traileri."""
    return {
        "otsikko": "Testitraileri",
        "kuvaus": "Testitrailerin kuvaus.",
        "julkaistu": julkaistu,
        "media": {"audio": {"kesto_s": 54.4, "koko_tavua": 999}},
        "julkaisu": {"audio_url": f"{MEDIA}/jaksot/ennakko/aikamatka-ennakko.mp3" if audio else None},
    }
