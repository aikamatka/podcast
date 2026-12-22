# Oma verkkotunnus: aikamatkapodcast.fi

Valittu ja ostettu (Nordweb) 18.12.2026. Nimipalvelimet ovat Cloudflaressa, ja
syötteen ohjaus toimii (tarkistettu 19.12.2026). Verkkotunnuksella on kolme osoitetta:

| Osoite | Mihin | Missä |
|---|---|---|
| `https://aikamatkapodcast.fi/` | nettisivu ja syötetiedosto `feed.xml` | GitHub Pages tästä reposta |
| `https://feed.aikamatkapodcast.fi/` | podcastin RSS-syöte | Cloudflaren 302-ohjaus omaan syötteeseen `https://aikamatkapodcast.fi/feed.xml` (20.12.2026 alkaen; sitä ennen RSS.com:n syöte `https://media.rss.com/aikamatka/feed.xml`, ks. [Siirto omaan syötteeseen](#siirto-omaan-syötteeseen)) |
| `https://media.aikamatkapodcast.fi/` | jaksojen mp3:t, kansikuva ja klipit | R2-ämpärin `aikamatka-media` oma osoite (lisätty 19.12.2026, klipit 20.12.2026 alkaen); vanha osoite `aikamatka.lavanti.fi` näyttää yhä saman ämpärin, mutta repo ei käytä sitä |

## Miksi syöte ohjataan

Spotifylle, Applelle ja muille annetaan syötteen osoitteeksi `feed.aikamatkapodcast.fi`, ei
syötetiedoston omaa osoitetta. Ne tallentavat oman osoitteen. Jos isäntä myöhemmin vaihtuu,
vain ohjauksen kohde muutetaan, eikä vanhan isännän tarvitse tehdä mitään.

- Ohjauksen pitää olla **302** (väliaikainen). 301 on pysyvä siirto: silloin Apple tallentaa
  kohteen osoitteen, ja tämä hyöty katoaa.
- Oman syötteen `atom:link rel="self"` on `https://feed.aikamatkapodcast.fi/`.
  RSS.com:n syötteessä se osoitti RSS.com:iin, eikä sitä voinut ilmaistasolla muuttaa.
- Syöte on omassa alidomainissaan, jotta nettisivu voi olla suoraan GitHubissa ilman
  Cloudflaren välitystä. GitHub tekee silloin HTTPS-varmenteen itse.
- Syöte pitää lisätä hakemistoihin omalla osoitteella **heti alusta**. Jälkikäteen vaihto
  vaatii 301-ohjauksen RSS.com:sta, jolloin syöte on taas RSS.com:n osoitteessa.

## Käyttöönotto

Domainin osto on maksu, joten siihen tarvitaan molempien juontajien hyväksyntä
(AGENTS.md, sääntö 4). Muut vaiheet ovat palautettavia.

1. **Osto.** Osta `aikamatkapodcast.fi` suomalaiselta .fi-rekisteröijältä. Cloudflare ei
   myy .fi-päätteitä. Halvimmat tarkistettiin 18.12.2026 rekisteröijien omilta sivuilta:
   Nordweb ja Domainkeskus maksavat 12 € vuodessa + alv sekä ensimmäisenä vuonna että
   jatkossa, ja kummassakin nimipalvelimet voi vaihtaa itse. Zoner maksaa ensimmäisenä
   vuonna 10,80 € mutta sen jälkeen 26,40 € vuodessa (molemmat + alv). Kirjaa haltija:
   yksityishenkilö (tiedot eivät näy julkisesti) tai yhdistys tai yritys (tiedot ovat
   julkisia).
2. **Cloudflare.** Lisää domain Cloudflareen (Add a domain, Free-taso) ja vaihda
   rekisteröijän hallinnassa nimipalvelimiksi ne kaksi, jotka Cloudflare antaa. Odota,
   kunnes Cloudflare näyttää domainin tilaksi Active.
3. **GitHubin domainin vahvistus.** Organisaation `aikamatka` asetuksista: Pages → Add a
   domain → `aikamatkapodcast.fi`. Lisää GitHubin antama TXT-tietue
   (`_github-pages-challenge-aikamatka`) Cloudflareen ja paina Verify. Tämä estää muita
   GitHub-käyttäjiä ottamasta domainia käyttöön.
4. **Nettisivun DNS-tietueet** Cloudflareen. Kaikissa tietueissa välitys **pois**
   (harmaa pilvi, DNS only):

   | Tyyppi | Nimi | Arvo |
   |---|---|---|
   | A | `@` | 185.199.108.153 |
   | A | `@` | 185.199.109.153 |
   | A | `@` | 185.199.110.153 |
   | A | `@` | 185.199.111.153 |
   | AAAA | `@` | 2606:50c0:8000::153 |
   | AAAA | `@` | 2606:50c0:8001::153 |
   | AAAA | `@` | 2606:50c0:8002::153 |
   | AAAA | `@` | 2606:50c0:8003::153 |
   | CNAME | `www` | `aikamatka.github.io` |

5. **Syötteen ohjaus** Cloudflareen:
   - DNS: `AAAA`, nimi `feed`, arvo `100::`, välitys **päällä** (oranssi pilvi). Osoite on
     tyhjä paikanpitäjä, koska Cloudflare vastaa ohjauksella itse.
   - Rules → Redirect Rules → Create rule (Single Redirect): ehto *Hostname equals*
     `feed.aikamatkapodcast.fi`, kohde *Static* `https://media.rss.com/aikamatka/feed.xml`,
     tilakoodi **302**, *Preserve query string* pois.
   - Tarkista: `curl -sI https://feed.aikamatkapodcast.fi/` näyttää `HTTP/2 302` ja
     `location: https://media.rss.com/aikamatka/feed.xml`.
6. **Repo**, yksi commit:
   - `podcast.yaml` → `sivusto.verkkotunnus: aikamatkapodcast.fi` ja
     `sivusto.osoite: "https://aikamatkapodcast.fi/"`.
   - `podcast.yaml` → `kanavat.rss.url: "https://feed.aikamatkapodcast.fi/"`. Silloin
     sivun RSS-linkki käyttää omaa osoitetta.
   - `python3 scripts/texts.py check`, `python3 scripts/texts.py render`,
     `python3 scripts/leak_scan.py`. Push `main`iin.
7. **GitHub Pages.** Sivu julkaistaan Actions-työnkululla, joten GitHub ei lue
   CNAME-tiedostoa. Domain asetetaan repon `aikamatka/podcast` asetuksissa: Pages → Custom
   domain → `aikamatkapodcast.fi` → Save. Tee tämä samaan aikaan, kun kohdan 6 muutos
   yhdistetään `main`iin. Kun varmenne on valmis (yleensä alle tunti), laita päälle
   **Enforce HTTPS**. Vanha osoite `aikamatka.github.io/podcast/` ohjautuu uuteen itsestään.
8. **Muut paikat:**
   - RSS.com: ohjelman asetuksissa verkkosivuksi `https://aikamatkapodcast.fi/` (tarpeeton,
     jos siirrytään omaan syötteeseen; oman syötteen `<link>` on `syote.sivu`).
   - Profiilien linkkikentät (`texts/profiilit.md` päivittyy renderöinnissä).
   - Google Cloudin suostumusnäyttöä **ei muuteta** (päätetty 22.12.2026). Vanhat osoitteet
     ohjautuvat 301:llä uusiin, esimerkiksi `aikamatka.github.io/podcast/tietosuoja.html` →
     `aikamatkapodcast.fi/tietosuoja.html`. Muutos voisi vaatia Googlen uuden tarkistuksen ja
     pysäyttää YouTube-latauksen, ja uusi Authorised domain pitäisi todentaa Search
     Consolessa. Osoitteet vaihdetaan vasta, jos sovellus todennetaan Googlella muusta syystä.
9. **Hakemistot** (docs/ennen-julkaisua.md): Spotify, Apple, Amazon Music, Podimo, Pocket
   Casts ja Podcast Index saavat syötteen osoitteeksi `https://feed.aikamatkapodcast.fi/`.

## Siirto omaan syötteeseen

Päätetty 19.12.2026 (ks. [julkaisu.md](julkaisu.md#päätökset)). Tee kohdat järjestyksessä.
Kohdat 1–4 tehty 20.12.2026 ja kohta 5 21.12.2026; jäljellä on 6 (hakemistot).

1. **Molempien hyväksyntä** siirrolle, koska se kumoaa yhteisen 8.12. päätöksen (tehty
   19.12.2026).
2. **Kansikuva ja jaksot R2:een** (R2-avain `.env`:ssä, ks. ennen-julkaisua.md):

   ```bash
   python3 scripts/upload_episode.py cover --dry-run
   python3 scripts/upload_episode.py cover
   python3 scripts/upload_episode.py 1 <jaksokansio-1> --dry-run
   python3 scripts/upload_episode.py 1 <jaksokansio-1>
   ```

   ja samoin jaksot 2 ja 3. Sitten `python3 scripts/build_feed.py --now 2027-01-12T07:00:59 --check`
   (jaksot 3, 2, 1, feed ok), `python3 scripts/leak_scan.py`, commit ja push `main`iin.
3. **Syötetiedosto on julki:** `pages`-ajon jälkeen
   `curl -s https://aikamatkapodcast.fi/feed.xml | grep -c '<item>'` näyttää ennen
   7.1.2027 klo 7.00 nollan ja 7.1.–12.1. yhden (traileri, ks.
   [julkaisu.md](julkaisu.md#traileri-syötteessä)).
4. **Ohjauksen kohde** Cloudflaressa (palautettava, Lauri voi hyväksyä): zone
   `aikamatkapodcast.fi` → Rules → Redirect Rules → muokkaa sääntöä "Podcast feed: 302 to
   RSS.com" → kohde *Static* `https://aikamatkapodcast.fi/feed.xml`, tilakoodi pysyy
   **302**, *Preserve query string* pois. Nimeä sääntö "Podcast feed: 302 to own feed
   (keep 302, never 301)". Tarkista: `curl -sI https://feed.aikamatkapodcast.fi/` näyttää
   `HTTP/2 302` ja `location: https://aikamatkapodcast.fi/feed.xml`. Paluu RSS.com:iin on
   sama muutos toisin päin.
5. **RSS.com:n jaksot** (ks. ennen-julkaisua.md): jakson 1 ajastus perutaan ennen
   12.1.2027, jotta samalla GUID:llä ei julkaista kahta syötettä. Tehty 21.12.2026, ja
   jaksot 1–3 poistettiin RSS.com:sta samana päivänä.
6. **Hakemistot 7.1.2027 klo 7.30 jälkeen**, kun traileri on syötteessä (päätetty
   21.12.2026; aiemmin 12.1.). Juontajien käsin tehtävä lista:
   [ennen-julkaisua.md](ennen-julkaisua.md#tilit-ja-asetukset). Jos jokin hakemisto ei
   hyväksy pelkkää traileria, se lisätään 12.1.2027 klo 7.30 jälkeen.

Lähteet: <https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site>,
<https://developers.cloudflare.com/rules/url-forwarding/single-redirects/>,
<https://podcasters.apple.com/support/837-change-the-rss-feed-url>.
