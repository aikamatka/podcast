"""check_live.py against a fixture feed and a made-up repo state, offline.

fixtures/live-feed.xml is the live feed on the launch morning of the made-up state below:
episodes 2 and 1 and the trailer, as build_feed.py writes them (descriptions shortened).
"""

from __future__ import annotations

import contextlib
import email.message
import http.client
import io
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

import helpers

import build_feed
import check_live
import upload_episode

setUpModule, tearDownModule = helpers.block_network, helpers.unblock_network

FIXTURE = helpers.FIXTURES / "live-feed.xml"
LAUNCH = "2027-01-12T07:00:59"   # the moment the fixture was built for
TZ = ZoneInfo("Europe/Helsinki")
DEFAULT = object()


def state() -> tuple[list[dict], dict]:
    """Episodes 1 and 2 dated 12.1., episode 3 dated 26.1., episode 4 an undated draft with
    no mp3; the trailer dated 7.1."""
    return ([helpers.episode(1, "2027-01-12"), helpers.episode(2, "2027-01-12"),
             helpers.episode(3, "2027-01-26"), helpers.episode(4, None, audio=False)],
            helpers.trailer("2027-01-07"))


def run(*argv: str, eps=None, trailer=DEFAULT, show=None, **patched) -> tuple[int, str]:
    """check_live.py ARGV on the made-up state: exit code and output. Keyword arguments
    replace names in check_live (fetch=, check_url=, time=). No test waits for real: time
    is a Clock unless the test passes its own."""
    made_eps, made_trailer = state()
    patched["load"] = lambda: (show or helpers.show(), made_eps if eps is None else eps)
    patched["load_trailer"] = lambda: made_trailer if trailer is DEFAULT else trailer
    patched.setdefault("time", Clock())
    out = io.StringIO()
    with contextlib.ExitStack() as stack, redirect_stdout(out):
        for name, value in patched.items():
            stack.enter_context(mock.patch.object(check_live, name, value))
        rc = check_live.main(list(argv))
    return rc, out.getvalue()


def built(now: str, eps=None, trailer=DEFAULT) -> bytes:
    """The feed build_feed.py makes of the made-up state at `now`."""
    made_eps, made_trailer = state()
    xml, _ = build_feed.build(helpers.show(), made_eps if eps is None else eps,
                              datetime.fromisoformat(now).replace(tzinfo=TZ), False,
                              made_trailer if trailer is DEFAULT else trailer)
    return xml.encode("utf-8")


def not_found(test: unittest.TestCase, url: str) -> urllib.error.HTTPError:
    """A 404 as urllib raises it. It wraps a file object, so the test closes it at the end."""
    err = urllib.error.HTTPError(url, 404, "Not Found", email.message.Message(), io.BytesIO())
    test.addCleanup(err.close)
    return err


class Clock:
    """Stands in for the time module: sleeping moves the clock, nothing waits."""

    def __init__(self):
        self.t, self.sleeps = 0.0, []

    def monotonic(self) -> float:
        return self.t

    def sleep(self, s: float) -> None:
        self.sleeps.append(s)
        self.t += s


class Feed(unittest.TestCase):
    def test_fixture_has_every_due_episode(self):
        rc, out = run("feed", "--feed", str(FIXTURE), "--now", LAUNCH)
        self.assertEqual(rc, 0, out)
        self.assertIn("3 due", out)
        self.assertIn("ok   episode 2  testi-002  1002 bytes  "
                      "https://stats.example.org/e/media.example.org/jaksot/002/aikamatka-002.mp3", out)
        self.assertIn("ok   episode 1  testi-001  1001 bytes", out)
        self.assertIn("ok   trailer  testi-ennakko  999 bytes", out)
        self.assertIn("not due yet: episode 3 (2027-01-26 07:00:00)", out)   # the undated draft is no one's business
        self.assertIn("live feed ok", out)

    def test_fixture_is_what_build_feed_serves(self):
        """Titles, GUIDs, enclosure URLs and lengths: the fixture cannot drift from the builder."""
        self.assertEqual(check_live.items(FIXTURE.read_bytes()), check_live.items(built(LAUNCH)))

    def test_expected_names_each_item_by_its_episode(self):
        eps, trailer = state()
        now = datetime.fromisoformat(LAUNCH).replace(tzinfo=TZ)
        want, bad, waiting = check_live.expected(helpers.show(), eps, trailer, now)
        self.assertEqual([(w.what, w.guid, w.length, f"{w.when:%d.%m. %H:%M:%S}") for w in want],
                         [("episode 2", "testi-002", "1002", "12.01. 07:00:01"),
                          ("episode 1", "testi-001", "1001", "12.01. 07:00:00"),
                          ("trailer", "testi-ennakko", "999", "07.01. 07:00:00")])
        self.assertEqual(bad, [])
        self.assertEqual(waiting, ["episode 3 (2027-01-26 07:00:00)"])

    def test_due_episode_missing_from_the_feed_fails_and_is_named(self):
        """The publish morning with no deploy: the old feed is still up."""
        rc, out = run("feed", "--feed", str(FIXTURE), "--now", "2027-01-26T07:00:30")
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 3  due since 2027-01-26 07:00:00 but not in the live feed "
                      "(no item with guid testi-003)", out)
        self.assertIn("ok   episode 2", out)
        self.assertIn("1 finding(s)", out)
        self.assertNotIn("live feed ok", out)

    def test_wrong_enclosure_length_fails(self):
        live = FIXTURE.read_bytes().replace(b'length="1002"', b'length="2002"')
        rc, out = run("feed", "--now", LAUNCH, fetch=lambda src: live)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 2  enclosure length 2002, the repo gives 1002", out)
        self.assertIn("ok   episode 1", out)

    def test_wrong_enclosure_url_fails(self):
        live = FIXTURE.read_bytes().replace(b"https://stats.example.org/e/media.example.org/jaksot/001/",
                                            b"https://media.example.org/jaksot/001/")
        rc, out = run("feed", "--now", LAUNCH, fetch=lambda src: live)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 1  enclosure url 'https://media.example.org/jaksot/001/aikamatka-001.mp3', "
                      "the repo gives 'https://stats.example.org/e/media.example.org/jaksot/001/aikamatka-001.mp3'", out)

    def test_item_without_enclosure_fails(self):
        live = FIXTURE.read_bytes().replace(
            b'<enclosure url="https://stats.example.org/e/media.example.org/jaksot/002/aikamatka-002.mp3" '
            b'length="1002" type="audio/mpeg"/>', b"")
        rc, out = run("feed", "--now", LAUNCH, fetch=lambda src: live)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 2  enclosure url ''", out)
        self.assertIn("enclosure length missing, the repo gives 1002", out)

    def test_item_the_repo_does_not_publish_yet_fails(self):
        """Five days before the launch the feed may hold the trailer only."""
        rc, out = run("feed", "--feed", str(FIXTURE), "--now", "2027-01-07T07:00:30")
        self.assertEqual(rc, 1)
        self.assertIn("ok   trailer", out)
        self.assertIn("FAIL item testi-002 'Testijakso 2'  in the live feed, but the repo does not publish it "
                      "at this time", out)
        self.assertIn("FAIL item testi-001 'Testijakso 1'", out)
        self.assertIn("2 finding(s)", out)

    def test_two_items_with_one_guid_fail(self):
        """An app keeps one of the two, and the wrong one may be the one it keeps."""
        live = FIXTURE.read_bytes()
        start, end = live.index(b"<item>"), live.index(b"</item>") + len(b"</item>")
        wrong = live[start:end].replace(b"https://stats.example.org/e/media.example.org/jaksot/002/",
                                        b"https://elsewhere.example.org/")
        self.assertNotEqual(wrong, live[start:end])
        for twice in (live[:start] + wrong + live[start:], live[:end] + wrong + live[end:]):
            rc, out = run("feed", "--now", LAUNCH, fetch=lambda src, twice=twice: twice)
            self.assertEqual(rc, 1)
            self.assertIn("FAIL https://feed.example.org/  two items share the guid 'testi-002'", out)
            self.assertIn("1 finding(s)", out)

    def test_due_episode_with_no_audio_url_fails_without_waiting(self):
        """The feed from before 07:00 is still up as well, which alone would be waited for."""
        eps = [helpers.episode(1, "2027-01-12"), helpers.episode(2, "2027-01-12", audio=False)]
        clock, looks = Clock(), []

        def stale(src):
            looks.append(src)
            return built("2027-01-12T06:59", eps)

        rc, out = run("feed", "--now", LAUNCH, "--wait", "600", eps=eps, time=clock, fetch=stale)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 2 is due (2027-01-12 07:00:01) but has no audio_url in the repo", out)
        self.assertIn("FAIL episode 1  due since 2027-01-12 07:00:00 but not in the live feed", out)
        self.assertIn("2 finding(s)", out)
        # no feed can come to hold episode 2, so the run fails either way: one look, no wait
        self.assertEqual((len(looks), clock.sleeps), (1, []))

    def test_due_episode_with_no_audio_url_fails_beside_a_good_feed(self):
        eps = [helpers.episode(1, "2027-01-12"), helpers.episode(2, "2027-01-12", audio=False)]
        rc, out = run("feed", "--now", LAUNCH, eps=eps, fetch=lambda src: built(LAUNCH, eps))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 2 is due (2027-01-12 07:00:01) but has no audio_url in the repo", out)
        self.assertIn("ok   episode 1", out)
        self.assertIn("1 finding(s)", out)

    def test_now_with_an_offset_is_that_instant(self):
        """The pages workflow passes its clock in UTC: 05:00:59+00:00 is 07:00:59 in Helsinki."""
        rc, out = run("feed", "--feed", str(FIXTURE), "--now", "2027-01-12T05:00:59+00:00")
        self.assertEqual(rc, 0, out)
        self.assertIn("at 2027-01-12T05:00:59+00:00: 3 due", out)
        rc, out = run("feed", "--feed", str(FIXTURE), "--now", "2027-01-12T04:59:59+00:00")
        self.assertEqual(rc, 1)   # a second before 07:00 the feed may hold the trailer only
        self.assertIn("at 2027-01-12T04:59:59+00:00: 1 due", out)
        self.assertIn("not due yet: episode 1 (2027-01-12 07:00:00)", out)

    def test_nothing_due_and_an_empty_feed_is_fine(self):
        rc, out = run("feed", "--now", "2027-01-07T06:59", fetch=lambda src: built("2027-01-07T06:59"))
        self.assertEqual(rc, 0, out)
        self.assertIn("nothing due yet", out)
        self.assertIn("not due yet: trailer (2027-01-07 07:00:00), episode 1 (2027-01-12 07:00:00)", out)
        self.assertIn("live feed ok", out)

    def test_something_else_than_a_feed_fails(self):
        for body, message in ((b"<html><body>404</body></html>", "not an RSS feed: the root element is <html>"),
                              (b"<feed><channel><item/></channel></feed>", "not an RSS feed: the root element is <feed>"),
                              (b"not found", "not well-formed XML"),
                              (b"<rss version='2.0'/>", "not an RSS feed")):
            rc, out = run("feed", "--now", LAUNCH, fetch=lambda src, body=body: body)
            self.assertEqual(rc, 1)
            self.assertIn(message, out)

    def test_feed_that_cannot_be_fetched_fails(self):
        def gone(src):
            raise not_found(self, src)

        def unreachable(src):
            raise urllib.error.URLError("Name or service not known")

        rc, out = run("feed", "--now", LAUNCH, fetch=gone)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL https://feed.example.org/  HTTP 404", out)
        rc, out = run("feed", "--now", LAUNCH, fetch=unreachable)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL https://feed.example.org/  unreachable: Name or service not known", out)
        rc, out = run("feed", "--now", LAUNCH, "--feed", str(FIXTURE.with_name("no-such-feed.xml")))
        self.assertEqual(rc, 1)
        self.assertIn("No such file", out)

    def test_wait_keeps_looking_until_the_new_feed_is_served(self):
        """Right after a deploy a cache may still hand out the feed from before 07:00."""
        answers = [built("2027-01-12T06:59"), built("2027-01-12T06:59"), FIXTURE.read_bytes()]
        clock = Clock()
        rc, out = run("feed", "--now", LAUNCH, "--wait", "600", time=clock,
                      fetch=lambda src: answers.pop(0))
        self.assertEqual(rc, 0, out)
        self.assertEqual(clock.sleeps, [20, 20])
        self.assertEqual(answers, [])
        self.assertIn("not yet: 2 finding(s), looking again in 20 s (giving up in 600 s)", out)
        self.assertIn("live feed ok", out)

    def test_wait_gives_up_and_fails(self):
        clock, looks = Clock(), []

        def stale(src):
            looks.append(clock.t)
            return built("2027-01-12T06:59")

        rc, out = run("feed", "--now", LAUNCH, "--wait", "50", time=clock, fetch=stale)
        self.assertEqual(rc, 1)
        self.assertEqual(looks, [0, 20, 40, 50])   # the last look is at the deadline
        self.assertIn("FAIL episode 2  due since 2027-01-12 07:00:01 but not in the live feed", out)
        self.assertIn("2 finding(s)", out)

    def test_without_wait_one_look(self):
        clock, looks = Clock(), []

        def stale(src):
            looks.append(src)
            return built("2027-01-12T06:59")

        rc, _ = run("feed", "--now", LAUNCH, time=clock, fetch=stale)
        self.assertEqual(rc, 1)
        self.assertEqual(looks, ["https://feed.example.org/"])   # podcast.yaml syote.osoite, the public address
        self.assertEqual(clock.sleeps, [])

    def test_dry_run_fetches_nothing(self):
        def fetch(src):
            raise AssertionError("a dry run fetched the feed")

        rc, out = run("feed", "--dry-run", "--now", LAUNCH, fetch=fetch)
        self.assertEqual(rc, 0, out)
        self.assertIn(f"would fetch https://feed.example.org/ and expect, at {LAUNCH}+02:00: 3 due", out)
        self.assertIn("episode 2  testi-002  1002 bytes  "
                      "https://stats.example.org/e/media.example.org/jaksot/002/aikamatka-002.mp3", out)
        self.assertIn("trailer  testi-ennakko  999 bytes", out)
        self.assertIn("not due yet: episode 3 (2027-01-26 07:00:00)", out)
        self.assertIn("dry run: nothing fetched", out)
        self.assertNotIn("live feed ok", out)

    def test_dry_run_still_reports_what_needs_no_network(self):
        eps = [helpers.episode(1, "2027-01-12", audio=False)]
        rc, out = run("feed", "--dry-run", "--now", LAUNCH, eps=eps, fetch=None)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 1 is due (2027-01-12 07:00:00) but has no audio_url in the repo", out)

    def test_fetch_asks_the_url_and_reads_a_bounded_answer(self):
        seen = {}

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self, n):
                seen["max"] = n
                return FIXTURE.read_bytes()

        def urlopen(req, timeout=None):
            seen.update(url=req.full_url, agent=req.get_header("User-agent"), timeout=timeout)
            return Response()

        with mock.patch.object(check_live.urllib.request, "urlopen", urlopen):
            rc, out = run("feed", "--now", LAUNCH)
        self.assertEqual(rc, 0, out)
        self.assertEqual(seen, {"url": "https://feed.example.org/", "agent": check_live.USER_AGENT,
                                "timeout": 60, "max": check_live.MAX_BYTES})

    def test_tests_cannot_reach_the_network(self):
        with self.assertRaisesRegex(AssertionError, "tried to use the network"):
            check_live.fetch("https://feed.example.org/")

    def test_incomplete_feed_settings_fail(self):
        show = helpers.show()
        del show["syote"]["osoite"]
        rc, out = run("feed", "--now", LAUNCH, show=show, fetch=None)
        self.assertEqual(rc, 1)
        self.assertIn("FAIL podcast.yaml syote: missing osoite", out)


class Media(unittest.TestCase):
    def state(self) -> tuple[list[dict], dict]:
        """Episode 1 dated and uploaded, 2 dated with no mp3 yet, 3 uploaded but undated."""
        return ([helpers.episode(1, "2027-01-12"), helpers.episode(2, "2027-01-26", audio=False),
                 helpers.episode(3, None)], helpers.trailer("2027-01-07"))

    def test_checks_every_dated_item_that_has_an_mp3(self):
        eps, trailer = self.state()
        asked = []

        def check_url(url, ctype, size):
            asked.append((url, ctype, size))
            return []

        rc, out = run("media", eps=eps, trailer=trailer, check_url=check_url)
        self.assertEqual(rc, 0, out)
        self.assertEqual(asked, [
            ("https://media.example.org/jaksot/001/aikamatka-001.mp3", "audio/mpeg", 1001),
            ("https://media.example.org/jaksot/ennakko/aikamatka-ennakko.mp3", "audio/mpeg", 999)])
        self.assertIn("ok   episode 1  https://media.example.org/jaksot/001/aikamatka-001.mp3  1001 bytes", out)
        self.assertIn("skip episode 2  no audio_url yet (julkaistu 2027-01-26)", out)
        self.assertIn("skip episode 3  no julkaistu date", out)
        self.assertIn("ok   trailer", out)
        self.assertIn("media ok", out)

    def test_failing_mp3_fails_and_is_named(self):
        eps, trailer = self.state()
        clock = Clock()
        rc, out = run("media", eps=eps, trailer=trailer, time=clock,
                      check_url=lambda url, ctype, size: ["HTTP 404"] if "/001/" in url else [])
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 1  https://media.example.org/jaksot/001/aikamatka-001.mp3  HTTP 404", out)
        self.assertIn("ok   trailer", out)
        self.assertIn("1 finding(s)", out)
        self.assertNotIn("media ok", out)
        self.assertEqual(clock.sleeps, [10, 10])   # three looks before it counts

    def test_mp3_that_answers_on_the_second_look_is_fine(self):
        eps, trailer = self.state()
        clock, answers = Clock(), [["HTTP 503"], []]
        rc, out = run("media", eps=eps, trailer=trailer, time=clock,
                      check_url=lambda url, ctype, size: answers.pop(0) if "/001/" in url else [])
        self.assertEqual(rc, 0, out)
        self.assertEqual((answers, clock.sleeps), ([], [10]))
        self.assertIn("not yet: episode 1  HTTP 503; looking again in 10 s", out)
        self.assertIn("ok   episode 1", out)
        self.assertIn("media ok", out)

    def test_dropped_connection_is_a_finding_and_the_rest_are_checked(self):
        """check_url lets a stall or a hang-up after the connection opened through as an error."""
        eps, trailer = self.state()
        for error in (TimeoutError("The read operation timed out"), ConnectionResetError(104, "Connection reset by peer"),
                      http.client.RemoteDisconnected("Remote end closed connection without response")):
            asked = []

            def check_url(url, ctype, size, error=error):
                asked.append(url)
                if "/001/" in url:
                    raise error
                return []

            rc, out = run("media", eps=eps, trailer=trailer, check_url=check_url)
            self.assertEqual(rc, 1, error)
            self.assertIn("FAIL episode 1  https://media.example.org/jaksot/001/aikamatka-001.mp3  could not be read: ", out)
            self.assertIn(str(error), out)
            self.assertIn("ok   trailer", out)
            self.assertEqual(len(asked), 4)   # three looks at episode 1, then the trailer

    ONE = "https://media.example.org/jaksot/001/aikamatka-001.mp3"
    TRAILER = "https://media.example.org/jaksot/ennakko/aikamatka-ennakko.mp3"

    def r2(self, objects: dict[str, dict]):
        """Stands in for upload_episode.OPENER.open, the opener that follows no redirect.
        objects: url → size, and where the answer should be wrong: type, ranged (the status
        a byte-range request gets) or location (the address redirects there)."""
        test = self

        class Response:
            def __init__(self, status, headers):
                self.status, self.headers = status, headers

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def open_(req, timeout=None):
            obj = objects.get(req.full_url)
            if obj is None:
                raise not_found(test, req.full_url)
            if "location" in obj:
                headers = email.message.Message()
                headers["Location"] = obj["location"]
                moved = urllib.error.HTTPError(req.full_url, 302, "Found", headers, io.BytesIO())
                test.addCleanup(moved.close)
                raise moved
            if req.get_method() == "HEAD":
                return Response(200, {"Content-Type": obj.get("type", "audio/mpeg"),
                                      "Content-Length": str(obj["size"])})
            return Response(obj.get("ranged", 206) if req.get_header("Range") else 200, {})

        return mock.patch.object(upload_episode.OPENER, "open", open_)

    def test_size_is_compared_with_what_r2_answers(self):
        """Through upload_episode.check_url, with R2 played by a stand-in opener."""
        eps, trailer = self.state()
        one, tr = self.ONE, self.TRAILER
        with self.r2({one: {"size": 1001}, tr: {"size": 999}}):
            rc, out = run("media", eps=eps, trailer=trailer)
        self.assertEqual(rc, 0, out)
        with self.r2({one: {"size": 5}, tr: {"size": 999}}):   # re-rendered after the import
            rc, out = run("media", eps=eps, trailer=trailer)
        self.assertEqual(rc, 1)
        self.assertIn(f"FAIL episode 1  {one}  size 5, expected 1001", out)
        with self.r2({one: {"size": 1001}}):   # the trailer is gone from the bucket
            rc, out = run("media", eps=eps, trailer=trailer)
        self.assertEqual(rc, 1)
        self.assertIn(f"FAIL trailer  {tr}  HTTP 404", out)

    def test_answer_must_be_audio_with_byte_ranges_and_no_redirect(self):
        """What Apple needs of an enclosure besides its size, also through check_url."""
        eps, trailer = self.state()
        one, tr = self.ONE, self.TRAILER
        for wrong, message in (
                ({"size": 1001, "type": "text/html; charset=utf-8"},
                 "Content-Type 'text/html; charset=utf-8', not audio/mpeg"),
                ({"size": 1001, "ranged": 200}, "byte-range request gave HTTP 200, not 206"),
                ({"location": "https://elsewhere.example.org/x.mp3"},
                 "HTTP 302 redirects to https://elsewhere.example.org/x.mp3")):
            with self.r2({one: wrong, tr: {"size": 999}}):
                rc, out = run("media", eps=eps, trailer=trailer)
            self.assertEqual(rc, 1, wrong)
            self.assertIn(f"FAIL episode 1  {one}  {message}", out)
            self.assertIn("ok   trailer", out)
            self.assertIn("1 finding(s)", out)
        with self.r2({one: {"size": 1001, "type": "audio/mpeg; charset=binary"}, tr: {"size": 999}}):
            rc, out = run("media", eps=eps, trailer=trailer)
        self.assertEqual(rc, 0, out)   # a parameter after the type is fine

    def test_size_not_recorded_fails(self):
        eps, trailer = self.state()
        del eps[0]["media"]["audio"]["koko_tavua"]
        rc, out = run("media", eps=eps, trailer=trailer, check_url=lambda *a: [])
        self.assertEqual(rc, 1)
        self.assertIn("FAIL episode 1  https://media.example.org/jaksot/001/aikamatka-001.mp3  "
                      "media.audio.koko_tavua is not recorded", out)

    def test_dry_run_fetches_nothing(self):
        eps, trailer = self.state()

        def check_url(*args):
            raise AssertionError("a dry run asked R2")

        rc, out = run("media", "--dry-run", eps=eps, trailer=trailer, check_url=check_url)
        self.assertEqual(rc, 0, out)
        self.assertIn("would check episode 1  https://media.example.org/jaksot/001/aikamatka-001.mp3  "
                      "audio/mpeg, 1001 bytes", out)
        self.assertIn("would check trailer", out)
        self.assertIn("skip episode 2", out)
        self.assertIn("dry run: nothing fetched", out)

    def test_no_trailer_file(self):
        eps, _ = self.state()
        rc, out = run("media", eps=eps, trailer=None, check_url=lambda *a: [])
        self.assertEqual(rc, 0, out)
        self.assertNotIn("trailer", out)


class Usage(unittest.TestCase):
    def test_unknown_command_or_option_is_a_usage_error(self):
        for argv, why in (([], "no command given"), (["feeds"], "unknown command feeds"),
                          (["feed", "--dryrun"], "unknown option --dryrun"),
                          (["feed", "--wait"], "--wait needs a value"),
                          (["media", "--now", LAUNCH], "unknown option --now")):
            rc, out = run(*argv, fetch=None, check_url=None)
            self.assertEqual(rc, 2, argv)
            self.assertIn(why, out)
            self.assertIn("python3 scripts/check_live.py feed", out)

    def test_empty_value_is_a_usage_error(self):
        """A workflow output that did not arrive must not become the wall clock or no wait."""
        for name in ("--now", "--wait", "--feed"):
            for value in ("", " "):
                rc, out = run("feed", name, value, fetch=None)
                self.assertEqual(rc, 2, (name, value))
                self.assertIn(f"{name} needs a value", out)

    def test_bad_values_are_a_usage_error(self):
        for argv in (["feed", "--wait", "soon"], ["feed", "--now", "tomorrow"]):
            rc, _ = run(*argv, fetch=None)
            self.assertEqual(rc, 2, argv)

    def test_temp_file_feed(self):
        """--feed takes a file: the way to look at a feed built locally."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "feed.xml"
            path.write_bytes(built(LAUNCH))
            rc, out = run("feed", "--feed", str(path), "--now", LAUNCH)
        self.assertEqual(rc, 0, out)
        self.assertIn(f"feed {path} at", out)


if __name__ == "__main__":
    unittest.main()
