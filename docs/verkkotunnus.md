# Oma verkkotunnus: aikamatkapodcast.fi

Valittu ja ostettu (Nordweb) 18.12.2026. Nimipalvelimet ovat Cloudflaressa, ja
syötteen ohjaus toimii (tarkistettu 19.12.2026). Verkkotunnuksella on kaksi osoitetta:

| Osoite | Mihin | Missä |
|---|---|---|
| `https://aikamatkapodcast.fi/` | nettisivu | GitHub Pages tästä reposta |
| `https://feed.aikamatkapodcast.fi/` | podcastin RSS-syöte | Cloudflaren 302-ohjaus RSS.com:n syötteeseen `https://media.rss.com/aikamatka/feed.xml` |

## Miksi syöte ohjataan

Spotifylle, Applelle ja muille annetaan syötteen osoitteeksi `feed.aikamatkapodcast.fi`, ei
RSS.com:n osoitetta. Ne tallentavat oman osoitteen. Jos isäntä myöhemmin vaihtuu, vain
ohjauksen kohde muutetaan, eikä vanhan isännän tarvitse tehdä mitään. Äänitiedostot ja
latausmäärätilastot pysyvät RSS.com:ssa.

- Ohjauksen pitää olla **302** (väliaikainen). 301 on pysyvä siirto: silloin Apple tallentaa
  RSS.com:n osoitteen, ja tämä hyöty katoaa.
- RSS.com:n syötteessä ei ole `itunes:new-feed-url`-tagia (tarkistettu 18.12.2026).
  `atom:link rel="self"` osoittaa RSS.com:iin, eikä sitä voi ilmaistasolla muuttaa.
  Applen ja Spotifyn osoite ei muutu sen takia.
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
   - RSS.com: ohjelman asetuksissa verkkosivuksi `https://aikamatkapodcast.fi/`. Tämä on
     syötteen `<link>`.
   - Profiilien linkkikentät (`texts/profiilit.md` päivittyy renderöinnissä).
   - Google Cloudin suostumusnäyttö (docs/youtube.md): kotisivu ja tietosuojasivu uuteen
     osoitteeseen. Authorised domains: `aikamatkapodcast.fi`.
9. **Hakemistot** (docs/ennen-julkaisua.md): Spotify, Apple, Amazon Music, Podimo, Pocket
   Casts ja Podcast Index saavat syötteen osoitteeksi `https://feed.aikamatkapodcast.fi/`.

Lähteet: <https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site>,
<https://developers.cloudflare.com/rules/url-forwarding/single-redirects/>,
<https://podcasters.apple.com/support/837-change-the-rss-feed-url>.
