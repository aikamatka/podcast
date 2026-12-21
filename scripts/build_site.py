#!/usr/bin/env python3
"""Build the AIkamatka website into build/site/ (published by .github/workflows/pages.yml).

    python3 scripts/build_site.py [--now YYYY-MM-DDTHH:MM] [--today YYYY-MM-DD]

One static page from the same files as everything else: podcast.yaml (description, links),
hosts.yml (hosts and their accounts), episodes/*/episode.yaml (titles, descriptions,
chapters, YouTube/Spotify ids) and assets/ (logo images). An episode shows up only once
its publish time has come: `julkaistu` at `some.aikataulu.jakso_klo` in `some.aikavyohyke`,
the same gate as the feed (scripts/build_feed.py), so the site can be built ahead of the
launch. `--now` sets the clock (default: now); `--today D` shows everything dated D or
earlier, whatever the hour. YouTube and
Spotify players are embedded when the episode has `julkaisu.youtube_id` /
`julkaisu.spotify_url`. Fonts are Red Hat Display (SIL OFL), served from the site itself.
"""

from __future__ import annotations

import html
import re
import shutil
import sys
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from texts import derived, load

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "site"
FONTS = ROOT / "fonts"
E = html.escape

CSS = """
@font-face{font-family:"Red Hat Display";font-weight:400;src:url(fonts/RedHatDisplay-Regular.ttf)}
@font-face{font-family:"Red Hat Display";font-weight:700;src:url(fonts/RedHatDisplay-Bold.ttf)}
@font-face{font-family:"Red Hat Display";font-weight:900;src:url(fonts/RedHatDisplay-Black.ttf)}
:root{--ink:#101418;--ink2:#181d22;--sammal:#5a5e00;--accent:#b5bc2a;--fg:#f2f3ee;--muted:#a9ada3}
*{box-sizing:border-box}
body{margin:0;background:var(--ink);color:var(--fg);font:400 18px/1.6 "Red Hat Display",system-ui,sans-serif}
a{color:var(--fg);text-decoration-color:var(--accent);text-underline-offset:3px}
a:hover{color:var(--accent)}
.wrap{max-width:880px;margin:0 auto;padding:0 24px}
header{padding:72px 0 40px;background:radial-gradient(ellipse at 90% 120%,rgba(90,94,0,.45),transparent 60%),
  radial-gradient(rgba(255,255,255,.08) 1px,transparent 1px) 0 0/28px 28px}
.logo{display:flex;align-items:center;gap:.18em;font-weight:900;font-size:clamp(48px,11vw,104px);line-height:1;letter-spacing:-.01em}
.logo .ai{background:var(--sammal);border-radius:.14em;padding:.06em .16em .08em}
.tagline{font-weight:700;font-size:clamp(20px,3vw,26px);margin:24px 0 8px}
.lead{color:var(--muted);max-width:680px}
.buttons{display:flex;flex-wrap:wrap;gap:10px;margin:28px 0 0;padding:0;list-style:none}
.buttons a{display:inline-block;padding:10px 18px;border:1.5px solid var(--accent);border-radius:999px;text-decoration:none;font-weight:700;font-size:16px}
.buttons a:hover{background:var(--accent);color:var(--ink)}
section{padding:40px 0;border-top:1px solid #262c32}
h2{font-weight:900;font-size:28px;margin:0 0 20px}
.hosts{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:20px}
.host{background:var(--ink2);border-radius:14px;padding:20px 22px}
.host h3{margin:0;font-size:22px}
.host p{margin:4px 0 12px;color:var(--muted)}
.host a{margin-right:14px;font-size:16px}
article{background:var(--ink2);border-radius:14px;padding:24px;margin:0 0 20px}
article h3{margin:0 0 4px;font-size:23px;line-height:1.3}
.meta{color:var(--muted);font-size:15px;margin:0 0 12px}
.num{display:inline-block;background:var(--sammal);border-radius:6px;padding:0 8px;margin-right:8px;font-weight:900;color:#fff}
.player{position:relative;aspect-ratio:16/9;margin:16px 0;border-radius:10px;overflow:hidden}
.player iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.spotify iframe{width:100%;height:152px;border:0;border-radius:12px}
details{margin-top:12px}summary{cursor:pointer;color:var(--accent);font-weight:700}
ol.chapters{list-style:none;padding:0;margin:10px 0 0;font-size:16px}
ol.chapters span{display:inline-block;min-width:56px;color:var(--muted);font-variant-numeric:tabular-nums}
.empty{color:var(--muted)}
footer{padding:32px 0 56px;color:var(--muted);font-size:15px;border-top:1px solid #262c32}
"""


def slug(s: str) -> str:
    s = s.lower().translate(str.maketrans("äöå", "aoa"))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def secs(t: str) -> int:
    parts = [int(p) for p in str(t).split(":")]
    return sum(p * 60 ** i for i, p in enumerate(reversed(parts)))


def spotify_embed(url: str) -> str | None:
    m = re.search(r"open\.spotify\.com/(episode|show)/([A-Za-z0-9]+)", url or "")
    return f"https://open.spotify.com/embed/{m.group(1)}/{m.group(2)}" if m else None


def episode_html(show: dict, ep: dict) -> str:
    pub = (ep.get("julkaisu") or {})
    yt = pub.get("youtube_id")
    parts = [f'<article id="jakso-{ep["numero"]}-{slug(ep["otsikko"])}">',
             f'<h3><span class="num">#{ep["numero"]}</span>{E(ep["otsikko"])}</h3>']
    a = (ep.get("media") or {}).get("audio") or (ep.get("media") or {}).get("video") or {}
    mins = round(a.get("kesto_s", 0) / 60)
    pd = date.fromisoformat(str(ep["julkaistu"]))
    parts.append(f'<p class="meta">{pd.day}.{pd.month}.{pd.year}{f" · {mins} min" if mins else ""}</p>')
    if yt:
        parts.append(f'<div class="player"><iframe src="https://www.youtube-nocookie.com/embed/{E(yt)}" '
                     f'title="{E(ep["otsikko"])}" loading="lazy" allowfullscreen '
                     f'allow="encrypted-media; picture-in-picture"></iframe></div>')
    parts.append(f"<p>{E(ep['kuvaus'])}</p>")
    sp = spotify_embed(pub.get("spotify_url"))
    if sp:
        parts.append(f'<div class="spotify"><iframe src="{sp}" loading="lazy" title="Spotify" '
                     f'allow="encrypted-media"></iframe></div>')
    links = []
    if yt:
        links.append(f'<a href="https://www.youtube.com/watch?v={E(yt)}">YouTube</a>')
    for key, label in (("spotify_url", "Spotify"), ("apple_url", "Apple Podcasts")):
        if pub.get(key):
            links.append(f'<a href="{E(pub[key])}">{label}</a>')
    if links:
        parts.append(f'<p>{" · ".join(links)}</p>')
    chap = []
    for c in ep.get("luvut") or []:
        t = E(str(c["aika"]))
        t = f'<a href="https://www.youtube.com/watch?v={E(yt)}&amp;t={secs(c["aika"])}s">{t}</a>' if yt else t
        chap.append(f"<li><span>{t}</span> {E(c['otsikko'])}</li>")
    if chap:
        parts.append(f'<details><summary>Luvut</summary><ol class="chapters">{"".join(chap)}</ol></details>')
    parts.append("</article>")
    return "\n".join(parts)


def privacy_html(show: dict) -> str:
    """tietosuoja.html: the privacy policy the Google OAuth consent screen links to
    (docs/youtube.md). Plain facts about the site and the hosts' own upload tool."""
    k = show["kanavat"]
    gh = k["github"]["url"]
    contact = f'<a href="{E(gh)}/issues">GitHub-repon issueina</a>' if gh else "GitHubissa"
    return f"""<!doctype html>
<html lang="fi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tietosuoja – {E(show['nimi'])}</title>
<link rel="icon" href="avatar.png">
<style>{CSS}</style>
</head>
<body>
<main class="wrap">
<section style="border:0">
<p><a href="./">← {E(show['nimi'])}</a></p>
<h2>Tietosuoja</h2>
<p>Päivitetty 10.12.2026.</p>
<h3>Tämä sivusto</h3>
<p>Sivusto ei käytä evästeitä, analytiikkaa eikä lomakkeita, eikä se kerää tietoja kävijöistä.
Sivua isännöi GitHub Pages, joka voi kirjata palvelimen lokeihin teknisiä tietoja, kuten
IP-osoitteen (<a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement">GitHubin tietosuojaseloste</a>).
Jaksojen YouTube- ja Spotify-soittimet ladataan näiden palveluiden omilta palvelimilta, ja
niihin sovelletaan YouTuben ja Spotifyn omia tietosuojakäytäntöjä.</p>
<h3>Julkaisutyökalu "AIkamatka julkaisu"</h3>
<p>AIkamatkan juontajat käyttävät omaa julkaisutyökaluaan, joka lataa podcastin jaksot
YouTube Data API:n kautta podcastin omalle YouTube-kanavalle {E(k['youtube']['kahva'] or '')}.
Työkalua käyttävät vain podcastin juontajat, eikä se ole muiden käytettävissä.</p>
<ul>
<li>Työkalu käyttää Google-tiliin annettua lupaa vain podcastin omien videoiden lataamiseen,
ajastamiseen, pikkukuvan asettamiseen ja podcast-soittolistaan lisäämiseen.</li>
<li>Se ei lue, tallenna eikä jaa muiden käyttäjien tietoja, katselijatietoja tai
kommentteja.</li>
<li>Kirjautumistunnus säilytetään vain juontajien omalla koneella ja salattuna GitHub
Secretsissä. Sitä ei luovuteta kolmansille osapuolille.</li>
<li>Luvan voi perua milloin tahansa osoitteessa
<a href="https://myaccount.google.com/permissions">myaccount.google.com/permissions</a>.</li>
</ul>
<p>Työkalun käyttö Googlen rajapintojen kautta noudattaa
<a href="https://developers.google.com/terms/api-services-user-data-policy">Google API Services User Data Policy</a>
-ehtoja, myös Limited Use -vaatimuksia, sekä
<a href="https://www.youtube.com/t/terms">YouTuben käyttöehtoja</a>.</p>
<p lang="en"><em>In English:</em> this site sets no cookies and collects no visitor data. The
"AIkamatka julkaisu" app is used only by the podcast's hosts to upload their own episodes to
their own YouTube channel; it does not access, store or share any other user's data.</p>
<h3>Yhteydenotot</h3>
<p>Kysymykset ja pyynnöt {contact}.</p>
</section>
</main>
</body>
</html>
"""


def main(argv: list[str]) -> int:
    show, eps = load()
    tz = ZoneInfo(show["some"]["aikavyohyke"])
    hh, mm = (int(x) for x in show["some"]["aikataulu"]["jakso_klo"].split(":"))
    if "--today" in argv:
        now = datetime.combine(date.fromisoformat(argv[argv.index("--today") + 1]), time(23, 59, 59), tz)
    elif "--now" in argv:
        now = datetime.fromisoformat(argv[argv.index("--now") + 1])
        now = now if now.tzinfo else now.replace(tzinfo=tz)
    else:
        now = datetime.now(tz)

    def published(e: dict) -> bool:  # same gate as build_feed.py: julkaistu at jakso_klo
        return bool(e.get("julkaistu")) and datetime.combine(
            date.fromisoformat(str(e["julkaistu"])), time(hh, mm), tz) <= now
    d = derived(show)
    k = show["kanavat"]
    out_eps = sorted(filter(published, eps),
                     key=lambda e: e["numero"], reverse=True)

    buttons = [(k["youtube"]["url"], "YouTube"), (k["spotify"]["url"], "Spotify"),
               (k["apple"]["url"], "Apple Podcasts"), (k["rss"]["url"], "RSS-syöte"),
               (k["instagram"]["url"], "Instagram"), (k["tiktok"]["url"], "TikTok")]
    btn = "".join(f'<li><a href="{E(u)}">{E(t)}</a></li>' for u, t in buttons if u)

    titles = {h["nimi"]: h["titteli"] for h in show["juontajat"]}
    hosts = []
    for h in show["tilit"]:
        acc = []
        if h.get("youtube"):
            acc.append(f'<a href="https://www.youtube.com/{E(h["youtube"])}">YouTube</a>')
        if h.get("instagram"):
            acc.append(f'<a href="https://www.instagram.com/{E(h["instagram"])}/">Instagram</a>')
        if h.get("tiktok"):
            acc.append(f'<a href="https://www.tiktok.com/@{E(h["tiktok"])}">TikTok</a>')
        hosts.append(f'<div class="host"><h3>{E(h["nimi"])}</h3><p>{E(titles.get(h["nimi"], ""))}</p>{"".join(acc)}</div>')

    episodes = "\n".join(episode_html(show, e) for e in out_eps) or \
        '<p class="empty">Ensimmäiset jaksot julkaistaan tammikuussa 2027.</p>'
    site_url = (show.get("sivusto") or {}).get("osoite") or ""
    og_img = f"{site_url.rstrip('/')}/yleiskuva.png" if site_url else "yleiskuva.png"
    desc = d["lyhyt"]

    page = f"""<!doctype html>
<html lang="fi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(show['nimi'])}: {E(d['tunnuslause'])}</title>
<meta name="description" content="{E(desc)}">
<meta property="og:title" content="{E(show['nimi'])}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{E(og_img)}">
<meta property="og:type" content="website">
{f'<meta property="og:url" content="{E(site_url)}">' if site_url else ''}
{f'<link rel="alternate" type="application/rss+xml" title="{E(show["nimi"])}" href="{E(k["rss"]["url"])}">' if k["rss"]["url"] else ''}
<link rel="icon" href="avatar.png">
<style>{CSS}</style>
</head>
<body>
<header><div class="wrap">
<h1 class="logo" aria-label="{E(show['nimi'])}"><span class="ai">AI</span><span>kamatka</span></h1>
<p class="tagline">{E(d['tunnuslause'])}</p>
<p class="lead">{E(" ".join(show['kuvaus'].split()))}</p>
<ul class="buttons">{btn}</ul>
</div></header>
<main class="wrap">
<section><h2>Jaksot</h2>
{episodes}
</section>
<section><h2>Juontajat</h2><div class="hosts">{"".join(hosts)}</div></section>
</main>
<footer><div class="wrap">
Tekstit ja kuvat <a href="https://creativecommons.org/licenses/by/4.0/deed.fi">CC BY 4.0</a> AIkamatka / Santeri Leinonen ja Lauri Lavanti.
{E(" ".join(show['tunnusmusiikki']['kredit'].split()))}
Sivun lähdekoodi: {f'<a href="{E(k["github"]["url"])}">GitHub</a>' if k["github"]["url"] else 'GitHub'}.
<a href="tietosuoja.html">Tietosuoja</a>.
</div></footer>
</body>
</html>
"""
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "fonts").mkdir(parents=True)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "tietosuoja.html").write_text(privacy_html(show), encoding="utf-8")
    shutil.copy(ROOT / "assets" / "avatar.png", OUT / "avatar.png")
    shutil.copy(ROOT / "assets" / "yleiskuva-1200x630.png", OUT / "yleiskuva.png")
    for f in FONTS.glob("RedHatDisplay-*.ttf"):
        shutil.copy(f, OUT / "fonts" / f.name)
    if (FONTS / "OFL.txt").exists():
        shutil.copy(FONTS / "OFL.txt", OUT / "fonts" / "OFL.txt")
    domain = (show.get("sivusto") or {}).get("verkkotunnus")
    if domain:
        (OUT / "CNAME").write_text(domain + "\n")
    print(f"wrote build/site/ ({len(out_eps)} episodes shown, as of {now:%Y-%m-%d %H:%M %Z})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
