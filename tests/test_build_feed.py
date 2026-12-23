"""build_feed.py: a dated episode with no audio_url fails the build near its date.

Without the guard the episode is left out of the feed with exit 0 while the site shows it.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import helpers

import build_feed

setUpModule, tearDownModule = helpers.block_network, helpers.unblock_network


def run(eps: list[dict], now: str, *flags: str, trailer: dict | None = None) -> tuple[int, str, str]:
    """build_feed.py --now NOW on a made-up repo state: exit code, output, the feed written."""
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp, \
            mock.patch.object(build_feed, "load", return_value=(helpers.show(), eps)), \
            mock.patch.object(build_feed, "load_trailer", return_value=trailer), \
            redirect_stdout(out):
        path = Path(tmp) / "feed.xml"
        rc = build_feed.main(["--now", now, "--out", str(path), *flags])
        xml = path.read_text(encoding="utf-8") if path.exists() else ""
    return rc, out.getvalue(), xml


class MissingAudio(unittest.TestCase):
    def test_due_today_fails_and_names_the_episode(self):
        eps = [helpers.episode(1, "2027-01-12"), helpers.episode(2, "2027-01-12", audio=False)]
        rc, out, xml = run(eps, "2027-01-12T07:00:59")
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 2 'Testijakso 2': julkaistu 2027-01-12 (today)", out)
        self.assertIn("episodes/002/episode.yaml has no julkaisu.audio_url", out)
        self.assertNotIn("episode 1 ", out)
        # the feed is still written, with the episode that has its mp3
        self.assertIn("testi-001", xml)
        self.assertNotIn("testi-002", xml)

    def test_three_days_ahead_fails(self):
        eps = [helpers.episode(1, "2027-01-12", audio=False)]
        rc, out, _ = run(eps, "2027-01-09T12:00")
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 1 'Testijakso 1': julkaistu 2027-01-12 (in 3 days)", out)

    def test_four_days_ahead_builds(self):
        rc, out, _ = run([helpers.episode(1, "2027-01-12", audio=False)], "2027-01-08T23:59")
        self.assertEqual(rc, 0)
        self.assertNotIn("FAIL", out)

    def test_far_future_date_builds(self):
        eps = [helpers.episode(1, "2027-01-12"), helpers.episode(2, "2027-03-01", audio=False)]
        rc, out, xml = run(eps, "2027-01-12T07:00:59", "--check", "--offline")
        self.assertEqual(rc, 0)
        self.assertIn("feed ok", out)
        self.assertIn("testi-001", xml)

    def test_undated_draft_builds(self):
        eps = [helpers.episode(1, "2027-01-12"), helpers.episode(2, None, audio=False)]
        rc, out, _ = run(eps, "2027-01-12T07:00:59", "--check", "--offline")
        self.assertEqual(rc, 0)
        self.assertNotIn("FAIL", out)

    def test_past_date_fails(self):
        """An audio_url lost after the publish day must not drop the episode quietly."""
        rc, out, _ = run([helpers.episode(1, "2027-01-12", audio=False)], "2027-01-20T12:00")
        self.assertEqual(rc, 1)
        self.assertIn("julkaistu 2027-01-12 (8 days ago)", out)

    def test_today_is_the_day_in_the_show_timezone(self):
        eps = [helpers.episode(1, "2027-01-12", audio=False)]
        # 21:30 UTC on the 8th is still the 8th in Helsinki: four days to go
        self.assertEqual(run(eps, "2027-01-08T21:30+00:00")[0], 0)
        # 22:30 UTC on the 8th is already the 9th in Helsinki: three days to go
        self.assertEqual(run(eps, "2027-01-08T22:30+00:00")[0], 1)

    def test_trailer_without_audio_fails(self):
        rc, out, _ = run([], "2027-01-06T10:00", trailer=helpers.trailer("2027-01-07", audio=False))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL trailer 'Testitraileri': julkaistu 2027-01-07 (in 1 day)", out)
        self.assertIn("ennakko.yaml traileri has no julkaisu.audio_url", out)

    def test_planned_stands_in_for_the_missing_url(self):
        """CI builds every dated episode with --planned before its mp3 is uploaded."""
        eps = [helpers.episode(1, "2027-01-12", audio=False)]
        rc, out, xml = run(eps, "2027-01-12T07:00:59", "--planned", "--check", "--offline")
        self.assertEqual(rc, 0)
        self.assertIn("feed ok", out)
        self.assertIn(f"{helpers.STATS}media.example.org/jaksot/001/aikamatka-001.mp3", xml)

    def test_reported_together_with_check_findings(self):
        eps = [helpers.episode(1, "2027-01-12"), helpers.episode(2, "2027-01-12", audio=False)]
        eps[0]["media"]["audio"]["koko_tavua"] = 0   # --check: enclosure needs a length > 0
        rc, out, _ = run(eps, "2027-01-12T07:00:59", "--check", "--offline")
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 2 'Testijakso 2'", out)
        self.assertIn("enclosure needs url, type audio/mpeg and a length > 0", out)
        self.assertIn("2 finding(s)", out)
        self.assertNotIn("feed ok", out)

    def test_everything_uploaded_builds(self):
        eps = [helpers.episode(1, "2027-01-12"), helpers.episode(2, "2027-01-12")]
        rc, out, xml = run(eps, "2027-01-12T07:00:59", "--check", "--offline", trailer=helpers.trailer())
        self.assertEqual(rc, 0)
        self.assertIn("items [2, 1, 'ennakko']", out)
        self.assertIn("feed ok", out)
        self.assertEqual(xml.count("<item>"), 3)


class Schedule(unittest.TestCase):
    def test_same_day_episodes_are_a_second_apart_and_the_trailer_has_its_own_key(self):
        eps = [helpers.episode(2, "2027-01-12"), helpers.episode(1, "2027-01-12"), helpers.episode(3, None)]
        times = build_feed.schedule(helpers.show(), eps, helpers.trailer("2027-01-07"))
        self.assertEqual({n: t.isoformat() for n, t in times.items()}, {
            1: "2027-01-12T07:00:00+02:00",
            2: "2027-01-12T07:00:01+02:00",
            build_feed.TRAILER: "2027-01-07T07:00:00+02:00",
        })


if __name__ == "__main__":
    unittest.main()
