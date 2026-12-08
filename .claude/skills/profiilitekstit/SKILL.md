---
name: profiilitekstit
description: >-
  Change or add a public text about AIkamatka (bio, channel description, tagline, show
  description) so that it stays derived from the canonical description in podcast.yaml.
  Use for "muuta biota", "uusi kuvaus", "lisää alusta X", "päivitä profiilitekstit".
---

# /profiilitekstit

- Texts are reversible decisions (AGENTS.md rule 4): the host working on them approves, and
  the other host may ask for changes afterwards. Derived texts in `johdetut:` must say
  nothing the canonical `kuvaus` does not support.
- A text that is already live on a platform (see the comment in `podcast.yaml`) changes in
  the repo and on the platform together: tell the user which field to update where.
- A new platform gets a new `johdetut.<key>` with its real character limit in `raja`, checked
  from the platform's own help page (write the date in a comment).
- Write in Finnish, plain and concrete. Hosts in order Santeri, then Lauri. Titles exactly as
  in `juontajat` when a title is used.
- After editing: `python3 scripts/texts.py check` (must pass), then `python3 scripts/texts.py render`.
  Text baked into images (the tagline) also needs `python3 scripts/render_assets.py`.
- Show the user the rendered text with its character count before committing.
