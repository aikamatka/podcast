---
name: julkaise-jakso
description: >-
  Publish one finished AIkamatka episode: import its public metadata from the delivered
  episode folder, check and render texts, build the feed, prepare clip scheduling, and
  walk the hosts through the outward-facing steps with a dry run before each. Use for
  "julkaise jakso N", "tuo jakso N", "publish episode N".
argument-hint: <N> <delivered-folder>
---

# /julkaise-jakso

1. **Import.** `python3 scripts/import_episode.py <delivered-folder> <N>`. The folder path is
   private: pass it as an argument, never write it into a file, commit message or PR.
2. **Check.** `python3 scripts/texts.py check`. On FAIL, fix `episodes/NNN/episode.yaml`
   (titles, chapters) and re-run. Show the WARN lines to the user; don't silence them.
3. **Render.** `python3 scripts/texts.py render`, then show `texts/jakso-NNN.md` to the user
   for approval of the description.
4. **Leak scan.** `python3 scripts/leak_scan.py` must print 0 findings.
5. **Commit** the episode folder and `texts/` by name: `jakso: N <title>`. Push only after the
   user says so.
6. **Publish (each step only on the user's yes):**
   - YouTube: upload the full video, paste the description from `texts/jakso-NNN.md`, set the
     thumbnail `episodes/NNN/pikkukuva.jpg`, add to the podcast playlist. Record `youtube_id`.
   - Audio: follow the chosen hosting in docs/julkaisu.md. For self-hosting, upload the mp3,
     set `julkaisu.audio_url` and `julkaistu`, then `python3 scripts/build_feed.py`.
   - Clips: fill `video_url` and `ajastus` per clip, show
     `python3 scripts/buffer_post.py create N --dry-run`, and run it without `--dry-run`
     only after approval. The script writes post ids back; commit them.
7. Report what is live, with links, and what is still manual (e.g. the Spotify video upload).

Never retype a caption or description by hand: they come from the scripts.
