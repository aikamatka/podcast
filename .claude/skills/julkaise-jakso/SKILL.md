---
name: julkaise-jakso
description: >-
  Publish one finished AIkamatka episode: import its public metadata from the delivered
  episode folder, check and render texts, upload clips, prepare scheduling, and
  walk the hosts through the outward-facing steps with a dry run before each. Use for
  "julkaise jakso N", "tuo jakso N", "publish episode N".
argument-hint: <N> <delivered-folder>
---

# /julkaise-jakso

1. **Import.** `python3 scripts/import_episode.py <delivered-folder> <N>`. The folder path is
   private: pass it as an argument, never write it into a file, commit message or PR.
   A re-import keeps the publishing state (dates, post ids, video URLs) already recorded.
2. **Check.** `python3 scripts/texts.py check`. On FAIL, fix `episodes/NNN/episode.yaml`
   (titles, chapters) and re-run. Show the WARN lines to the user; don't silence them.
3. **Render.** `python3 scripts/texts.py render`, then show `texts/jakso-NNN.md` to the user
   for approval of the description.
4. **Leak scan.** `python3 scripts/leak_scan.py` must print 0 findings.
5. **Commit** the episode folder and `texts/` by name: `jakso: N <title>`. Push only after the
   user says so.
6. **Schedule.** `python3 scripts/schedule_clips.py episode N <date>` (or `launch …` for
   several episodes at once, see docs/julkaisu.md) shows the plan; with `--write` it sets
   `julkaistu` and each clip's `ajastus`. The site shows the episode from that date on.
7. **Publish (each step only on the user's yes; public and irreversible = both hosts):**
   - YouTube: `python3 scripts/youtube_upload.py N <video> --dry-run`, then without the flag.
     It uploads a scheduled private video with description, thumbnail and playlist, and
     records `youtube_id` (docs/youtube.md). Then the user invites both hosts' channels as
     collaborators in YouTube Studio (no API; steps in docs/julkaisu.md), and each host
     accepts on their own channel.
   - Audio (own feed): `python3 scripts/upload_episode.py N <episode-folder> --dry-run`, then
     without the flag; it uploads the mp3 to R2 and records `julkaisu.audio_url`. Show
     `python3 scripts/build_feed.py --now <date>T07:00:59 --check` (episode N listed) and
     `--now <date>T06:59` (not listed), then commit and push. Do this at least four days
     before the date: from three days before it, `build_feed.py` and with it the `pages`
     deploy fail for a dated episode with no `audio_url`. A `pages` run after 07:00 on the
     date adds the episode to the feed and then checks the live feed against the repo
     (`python3 scripts/check_live.py feed`, which a host can also run by hand). Tell the
     hosts to start `pages` by hand at 07:01 that morning, not before 07:00
     (`gh workflow run pages --repo aikamatka/podcast`): its scheduled runs have started
     hours late (docs/julkaisu.md, "Julkaisuaamu"). Spotify, Apple and the rest read the
     feed.
     Record `julkaisu.spotify_url` / `apple_url` once they exist (site players). If the hosts
     are still on RSS.com, upload the mp3 there by hand instead (docs/julkaisu.md).
   - Clips: `python3 scripts/upload_clips.py N <clip-folder>` sets `video_url`. Show
     `python3 scripts/buffer_post.py create N --dry-run`, then run the `buffer` workflow
     with dry run off; the other host approves it in the `buffer` environment, and the
     workflow commits the post ids. Only the earliest 10 posts per channel fit Buffer's
     queue; with `BUFFER_AUTO` on, the daily `fill` adds the rest. Check that every clip
     has `puhujat` (from Video-editori's `Puhujat:` line): Instagram collab invites go to
     the hosts who speak in the clip, and they accept them. Once each Short is live, invite
     both channels as collaborators on it in YouTube Studio as with the full episode.
8. Report what is live, with links, and what is still manual (e.g. the Spotify video upload).

Never retype a caption or description by hand: they come from the scripts.
