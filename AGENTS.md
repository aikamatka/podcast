# AGENTS.md

Context for coding agents (Claude Code, Codex, others) working in this repo. CLAUDE.md
points here. Write public texts in Finnish; code, comments and this file in English.

## What this repo is

The **public** publishing repo of the AIkamatka podcast (hosts Santeri Leinonen and Lauri
Lavanti). Episodes are edited elsewhere, with Lauri's Video-editori tool
(see docs/tyokalut.md). This repo takes the finished episode's public metadata and
publishes it: texts, profile images, the website, YouTube uploads, clip hosting and Buffer
scheduling for clips. The RSS feed is our own (`scripts/build_feed.py`, served with the
site, mp3s on R2 via `scripts/upload_episode.py`); it replaced RSS.com on 2026-12-19
(docs/julkaisu.md).

## Hard rules

1. **Everything here is public.** Never commit local paths, cloud-sync folder names, private
   e-mail addresses, tokens, the editor's internal notes, or media files. Delivered
   episodes live in a private folder whose path is passed as a CLI argument and never written
   down. Run `python3 scripts/leak_scan.py` before every commit; CI runs it on every push.
2. **Secrets live only in GitHub Secrets** (org `aikamatka`) or a git-ignored `.env`.
   Never ask a human to paste a secret into chat; give them the `gh secret set` command.
3. **One source of truth.** `podcast.yaml` → `kuvaus` is the canonical description. Every
   other text derives from it. After any text change run `python3 scripts/texts.py check`
   and `python3 scripts/texts.py render`. Never hand-edit `texts/` (generated).
4. **Who approves (hosts' rule, 2026-12-08).** A *reversible* decision (texts, bios,
   descriptions, images, schedules, anything that can later be changed or undone) needs the
   approval of the host who is working on it; the other host may ask for changes
   afterwards. An *irreversible* decision (e.g. publishing an episode, sending a message,
   paying, deleting, transferring an account or handle, signing up to binding terms) needs
   both hosts' approval. When unsure which it is, treat it as irreversible.
5. **Host order is fixed:** Santeri first (left/top), Lauri second (right/bottom), in
   text and in images. `texts.py check` enforces it in text.
6. **Brand:** Red Hat Display (Black for the logo, Regular for names, Bold for taglines);
   Sammal #5A5E00 block behind white "AI", then "kamatka"; background INK rgb(16,20,24).
   All drawing goes through `scripts/brand.py`; regenerate with `scripts/render_assets.py`,
   never edit PNGs by hand.
7. **Licenses:** theme music only CC0/CC BY (or a license that explicitly allows editing and
   commercial distribution); no NC, no ND. Never download candidate audio without the hosts'
   choice. The credit line lives in `podcast.yaml` → `tunnusmusiikki`.
8. **Outward-facing actions need a human yes** (per rule 4: one host for reversible ones,
   both for irreversible ones): pushing, publishing a release, scheduling Buffer posts,
   uploading to YouTube or a podcast host. Every publishing script has a `--dry-run`; show
   it first, then run the real command only after approval.
9. **Tag the hosts.** `hosts.yml` holds both hosts' accounts per platform. Clip captions
   @-mention both on Instagram and TikTok and link both channels on YouTube (automatic via
   `{juontajat}`). Every Instagram post invites the hosts who *speak in the clip*
   (`klipit[].puhujat`, from Video-editori's `Puhujat:` line) as collaborators;
   `buffer_post.py` sets Buffer's `metadata.instagram.collaborators` (Lauri, 2026-12-18).
   Every YouTube video and Short invites both channels as collaborators in YouTube Studio
   by hand (no API). The hosts accept the invites themselves.
10. **Buffer media must be direct HTTPS URLs** (no redirects, ≤ 1 GB). GitHub release URLs
   redirect and do not work. Buffer fetches each clip into its asset library and posts
   attach it by id (`buffer_asset`); `video.url` on posts is removed on 2027-04-14.

## Commands

See docs/tyokalut.md. Python 3.11+, PyYAML, Pillow; ffprobe for imports only.
Tests: `python3 -m unittest discover -s tests` (offline, made-up episodes; CI runs them).

## Commits

Small commits, message `<area>: <what>` (e.g. `texts: shorter TikTok bio`). Stage files by
name. Commit identity must be a GitHub noreply address; leak_scan checks author and
committer e-mails in history.
