# Jaksojen julkaisu: vaihtoehdot ja suositus

Tarkistettu 7.12.2026 virallisista lähteistä (linkit kunkin kohdan perässä). Hinnat ja ehdot
muuttuvat, joten tarkista ne uudelleen ennen kuin maksat mitään.

## Päätökset

- **Ääni ja syöte: RSS.com, ilmainen taso** (8.12.2026). Se maksaa 0 €, siinä on tilastot,
  eikä omaa verkkotunnusta tarvita.
  - Jakson mp3 ladataan RSS.com:iin selaimessa. Kuvaus on tiedostossa `texts/jakso-NNN.md`
    ja kansikuva `assets/kansikuva-3000.jpg`. Ilmaistasolla ei ole rajapintaa, joten tämä
    vaihe on käsityötä.
  - Ilmaistasolla voi olla ajastettuna vain yksi jakso kerrallaan (todettu 18.12.2026).
    Jakson numero, tyyppi Full, explicit No ja AI content No täytetään lomakkeeseen.
    Ajastuksen kellonaika on selaimen aikavyöhykkeessä.
  - RSS.com:n syöte lisätään kerran Spotifyyn, Apple Podcastsiin, Amazon Musiciin, Podimoon,
    Pocket Castsiin ja Podcast Indexiin, kaikkiin omalla osoitteella
    `https://feed.aikamatkapodcast.fi/`, joka ohjaa RSS.com:iin 302:lla (18.12.2026,
    ks. [verkkotunnus.md](verkkotunnus.md)).
  - Video menee YouTubeen (`scripts/youtube_upload.py`). Spotifyyn sen voi halutessaan
    ladata käsin Spotify for Creatorsissa (reitti 3 alla).
  - `scripts/build_feed.py` jää käyttämättä. Jos myöhemmin siirrytään Buzzsproutiin tai
    omaan syötteeseen, RSS.com:n syötteen voi ohjata 301-uudelleenohjauksella.
  - Käytä tilin sähköpostina podcastin yhteistä osoitetta, koska syötteen omistajasähköposti
    on julkinen.
- **Klippien videot: Cloudflare R2** (9.12.2026), ks. [Jakson julkaisu vaiheittain](#jakson-julkaisu-vaiheittain).
- **Nettisivu: GitHub Pages tästä reposta** (8.12.2026), ks. [Nettisivut](#nettisivut).
- **Tahti:** jaksot 1–3 kerralla tammikuun 2027 alussa, sitten jakso kahden viikon välein.

Alla olevat vertailu ja suositus ovat taustaa, jonka pohjalta päätökset tehtiin.

## Lähtökohta

- Video (1080p, 1–2,6 Gt) ja ääni (mp3 noin 50 Mt), jakso kahden viikon välein.
- Alustat: YouTube (myös YouTube Podcasts), Spotify (mieluiten video), Apple Podcasts, Amazon
  Music, Podimo, Pocket Casts, Overcast ja Podcast Index.
- Tavoitteena on automatisoida mahdollisimman paljon GitHub Actionsista.

## Tärkein yksittäinen fakta: video Spotifyhin

Spotifyssa on vain kolme tietä videoon:

1. **Spotify for Creators** -isännöinti ja videon lataus selaimessa. Rajapintaa ei ole.
2. **Spotifyn jakelukumppani**, joka lähettää videon automaattisesti. Kumppaneita ovat
   Audioboom, Audiomeans, Buzzsprout, Flightcast, Libsyn, Podigee ja Podspace.
3. **Mikä tahansa muu RSS** ja sen jälkeen jakson äänen korvaaminen videolla käsin Spotify
   for Creatorsissa, jakso kerrallaan.

Lähde: <https://support.spotify.com/us/creators/article/video-episodes-for-shows-not-hosted-with-spotify/>

Spotify lukee RSS-syötteestä vain äänen. Yksityishenkilöille ei ole julkista
latausrajapintaa.

## Vertailu

| Vaihtoehto | Hinta | Video Spotifyhin | Rajapinta CI:lle | Syötteen omistus | Huomioita |
|---|---|---|---|---|---|
| Spotify for Creators | ilmainen | kyllä, mutta vain Spotifyssa | ei ole | 301-uudelleenohjaus on mahdollinen, mutta videot jäävät pois | ei automaatiota |
| RSS.com | video ja API vain Max-tilauksessa, 37 $/kk | käsin | Max-tilauksessa (beta) | | ilmaistaso on vain ääntä eikä siinä ole API:a |
| **Buzzsprout** Audio + Video | **25 $/kk** (vuosilaskutus) | **automaattisesti (kumppani)** | **kyllä, video enintään 50 GiB** | 301 | 72 h vuodessa riittää (26 jaksoa × 45 min ≈ 20 h) |
| Transistor | 19 $/kk | luvattu, mutta Transistor ei ole Spotifyn kumppanilistalla | kyllä, video enintään 5 Gt | | Spotify-tuki on epävarma |
| Captivate / Podbean | 17 €/kk / ? | käsin | kyllä | | eivät ole Spotify-kumppaneita |
| **Oma RSS (GitHub Actions + Cloudflare R2)** | **0 €** (mp3:t mahtuvat ilmaistasoon) | käsin | itse rakennettu (`scripts/build_feed.py`) | täysi | vaatii oman verkkotunnuksen Cloudflaressa; latausmäärätilastoja ei ole |

Lähteet: <https://www.buzzsprout.com/pricing>, <https://github.com/buzzsprout/buzzsprout-api>,
<https://rss.com/pricing/>, <https://transistor.fm/pricing/>, <https://developers.cloudflare.com/r2/pricing/>,
<https://support.spotify.com/us/creators/article/switching-away-from-spotify-for-creators-with-a-301-redirect/>

### YouTube

- **Data API v3 -lataus CI:stä toimii.** Lataus maksaa 1 yksikön omasta kiintiöstään, ja
  päivässä voi ladata 100 videota. Marraskuun 2026 alusta myös verifioimattoman projektin
  lataukset voivat olla julkisia. OAuth-sovellus pitää asettaa tilaan "In production", koska
  "Testing"-tilassa refresh token vanhenee 7 päivässä.
  Lähteet: <https://developers.google.com/youtube/v3/revision_history>, <https://developers.google.com/identity/protocols/oauth2>
- **YouTuben RSS-tuonti** on käytössä Suomessa, mutta se tekee äänestä still-kuvavideon.
  Siitä ei siis ole hyötyä videopodcastille. Lataa oikea video ja lisää se YouTuben
  podcast-soittolistaan. Lähde: <https://support.google.com/youtube/answer/13525207>

### Apple Podcasts ja muut hakemistot

- Applen vaatimukset: RSS 2.0 ja iTunes-tagit, HTTPS, HEAD- ja byte-range-pyynnöt mediapalvelimella,
  pysyvä GUID ja kansikuva 1400–3000 px (`assets/kansikuva-3000.jpg` täyttää vaatimuksen).
  Lähde: <https://podcasters.apple.com/support/823-podcast-requirements>
- Amazon Music, Podimo, Pocket Casts ja Podcast Index ovat kertaluonteisia lisäyksiä
  RSS-osoitteella. Overcast hakee ohjelman Applelta. Sen jälkeen ne lukevat syötettä
  itse, joten automaation tarvitsee päivittää vain syöte.

### GitHub ja Buffer

- **Release-tiedoston koko on alle 2 GiB**, joten 2,6 Gt:n jakso 1 ei mahdu. mp3 mahtuu.
  Ilmainen **Git LFS** antaa 10 GiB tallennustilaa ja 10 GiB siirtoa kuukaudessa, mikä ei
  riitä jaksomedialle. <https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases>,
  <https://docs.github.com/en/billing/concepts/product-billing/git-lfs>
- **Buffer** tarvitsee suoran, uudelleenohjaamattoman osoitteen, ja videon enimmäiskoko on
  1 Gt. GitHubin release-linkit ohjaavat eteenpäin, joten klipit pitää isännöidä muualla,
  esimerkiksi R2:ssa. <https://developers.buffer.com/guides/hosting-media.md>

## Mitä repoon tulee jaksoista

**Repoon tulevat metatiedot, ei mediaa.** `episodes/NNN/episode.yaml` sisältää otsikon,
kuvauksen, luvut, kestot, koot, klippien tekstit ja julkaisulinkit. Lisäksi repossa on
pikkukuva. Videot ja mp3:t eivät mahdu gitiin järkevästi. Julkinen kopio on itse alusta
(YouTube ja podcast-syöte), ja varmuuskopio on omistajien omassa tallennuksessa. Releaseen
voisi lisätä mp3:t (noin 50 Mt), mutta se on tarpeetonta, jos ne ovat R2:ssa tai isännöijällä.

## Taustaa: suositus ennen päätöstä (7.12.2026)

Päätös oli lopulta RSS.com:n ilmainen taso (ks. [Päätökset](#päätökset)).

**Vaihtoehto A: Buzzsprout Audio + Video (25 $/kk).** Tätä suosittelen, jos video Spotifyssa
on tärkeä.

- Yksi rajapintalataus CI:stä vie videon Spotifyhin, Applelle ja YouTubeen. Ääni menee
  RSS:n kautta kaikkiin muihin.
- Tilastot sisältyvät hintaan, ja syötteen voi myöhemmin ohjata (301) muualle.
- Toteutus: `scripts/buzzsprout_publish.py` on vielä tekemättä. Työnkulku on luo jakso →
  lataus esiallekirjoitettuun osoitteeseen → complete → odota. Se lisätään, kun tili on
  olemassa ja API-avain on GitHub Secretsissä.

**Vaihtoehto B: maksuton.** Syöte tehdään GitHub Actionsilla ja mp3:t R2:een, video
ladataan YouTubeen Data API:lla ja Spotify-video tarvittaessa käsin.

- Kaikki muu on automaattista, ja vain Spotify-video on jaksokohtainen käsityö (noin 2 min).
- `scripts/build_feed.py` on jo valmis. Puuttuvat osat ovat R2-ämpäri ja oma verkkotunnus
  Cloudflaressa sekä YouTube-latausskripti.
- Tämä sopii, jos Spotifyn video ei ole ratkaiseva tai jos halutaan ensin katsoa, onko
  kuulijoita.

Kummassakin vaihtoehdossa klipit menevät Bufferiin (`scripts/buffer_post.py`) R2:ssa olevista
osoitteista, ja kokonainen jakso menee YouTubeen omana latauksenaan.

## Jakson julkaisu vaiheittain

Tahti (päätetty 8.12.2026): jaksot 1–3 julkaistaan kerralla tammikuun 2027 alussa, ja sen
jälkeen tulee yksi jakso kahden viikon välein.

**Jakso, julkaisupäivänä klo 7.00:**

| Alusta | Miten | Automaatio |
|---|---|---|
| YouTube | koko video, kuvaus `texts/jakso-NNN.md`, pikkukuva `episodes/NNN/pikkukuva.jpg`, podcast-soittolista "AIkamatka", luvut kuvauksesta | `scripts/youtube_upload.py N <video> --dry-run`, sitten ilman lippua molempien juontajien hyväksynnällä; ajastettu yksityinen lataus, joka julkaistaan itsestään (käyttöönotto: docs/youtube.md) |
| RSS.com | mp3, sama kuvaus, julkaisuaika | käsin (ilmaistasolla ei rajapintaa) |
| Spotify, Apple Podcasts, Amazon Music, Podimo, Pocket Casts, Overcast, Podcast Index | hakevat jakson RSS.com:n syötteestä itse | automaattinen sen jälkeen, kun syöte on lisätty kerran |
| Spotify-video (valinnainen) | jakson äänen korvaaminen videolla Spotify for Creatorsissa | käsin, noin 2 min |
| YouTube-yhteistyö | molempien juontajien kanavat kanssatekijöiksi videoon | käsin Studiossa, ks. alla |

**YouTube-yhteistyö (Collaborations).** Videoon voi kutsua enintään viisi kanavaa
kanssatekijöiksi. Kun kutsu on hyväksytty, video näkyy myös juontajien kanavilla, ja
katsojat näkevät jokaisen kanavan nimen ja tilauspainikkeen. Tulot menevät kanavalle, jolla
video on. Rajapintaa ominaisuudelle ei ole (tarkistettu 17.12.2026), joten:

1. Avaa video YouTube Studiossa (`youtube_upload.py` tulostaa osoitteen).
2. Yksityiskohdat → Yleisö → Näytä lisää → Yhteistyö → Kutsu yhteistyökumppani.
3. Kutsu juontajien kanavat `hosts.yml`:n järjestyksessä: ensin Santeri, sitten Lauri.
4. Tallenna. Kumpikin hyväksyy kutsun omalla kanavallaan kirjautuneena.

Sama tehdään jokaiselle Shortsille, kun Buffer on julkaissut sen.
Lähde: <https://support.google.com/youtube/answer/16554898>

**Klipit, jakson jälkeisinä päivinä** (`scripts/schedule_clips.py`):

- Tavallinen jakso: klipit 1, 5 ja 9 päivää jakson jälkeen, eli kaikki ennen seuraavaa
  jaksoa. Lauantaisin ei julkaista (`ei_paivina`).
- Avaus (jaksot 1–3): yhdeksän klippiä jaetaan tasaisesti kahdelle viikolle jaksoon 4 asti.
  Jaksot vuorottelevat, joten syötteessä aihe vaihtuu joka kerta.
- Sama klippi julkaistaan samana päivänä porrastettuna: TikTok klo 17.00, Instagram klo 18.30,
  YouTube Shorts klo 20.00 (`some.aikataulu.ajat`). Ajat säädetään alustojen
  analytiikan mukaan, kun dataa kertyy.
- Klipin kuvateksti, juontajien tägit ja ajastus menevät Bufferiin komennolla
  `scripts/buffer_post.py`. Instagramin collab-kutsut molemmille juontajille lähtevät
  postauksen mukana (`metadata.instagram.collaborators`), ja juontajat hyväksyvät ne.
  Shortsien YouTube-yhteistyö lisätään Studiossa käsin (ks. yllä).
- Klippien videot ovat Cloudflare R2:ssa (ämpäri `aikamatka-media`, osoite
  `https://aikamatka.lavanti.fi/klipit/NNN/<tiedosto>`, käytössä 9.12.2026 alkaen). Buffer
  hakee videon suorasta osoitteesta, joka ei saa ohjata eteenpäin ja jossa tiedosto on alle
  1 Gt. `scripts/upload_clips.py` lataa jakson klipit yksityisestä kansiosta, kirjaa
  `klipit[].video_url`:n ja tarkistaa jokaisen osoitteen HEAD-pyynnöllä (200, video/mp4, ei
  uudelleenohjausta, alle 1 Gt). Ilmaistaso (10 Gt, ilmainen siirto) riittää, sillä kolmen
  jakson klipit vievät noin 450 Mt. Asetukset ovat `podcast.yaml` → `klippimedia`.

```bash
python3 scripts/upload_clips.py 1 <klippikansio> --dry-run
python3 scripts/upload_clips.py 1 <klippikansio>
python3 scripts/schedule_clips.py launch 2027-01-05 1 2 3 --until 2027-01-19 --write
python3 scripts/buffer_post.py create 1 --dry-run
```

Klippien järjestys on Video-editorin oma: klippi 1 on jakson vahvin poiminta. Järjestystä voi
muuttaa siirtämällä klippejä `episode.yaml`:ssa ennen ajastusta.

## Nettisivut

Sivulle tarvitaan jaksolista, upotetut soittimet (YouTube ja Spotify), RSS-linkki,
juontajat ja somelinkit. Vaihtoehdot tarkistettiin 8.12.2026. Palvelun nimi on
**julkai.se**; osoite julkais.se ei ratkea.

| | GitHub Pages tästä reposta | julkai.se | RSS.com:n oma sivu |
|---|---|---|---|
| Hinta | 0 €, myös oma verkkotunnus | 0 € vesileimalla (5 Mt, ei omaa verkkotunnusta); 6,99 €/kk omalla verkkotunnuksella | 0 € |
| Miten sivu syntyy | skripti generoi sivun `episodes/*.yaml`:sta ja Actions julkaisee jokaisen pushin jälkeen | tekoälyagentti rakentaa sivun ja lataa sen MCP:n kautta; ei gitiä | automaattinen syötteestä |
| Päivittyykö uudesta jaksosta itse | kyllä, sama tieto kuin kuvauksissa ja syötteessä | ei, agentti pitää ajaa uudelleen | kyllä |
| Upotetut soittimet | kyllä | ei mainita ohjeissa (staattinen sivu, todennäköisesti onnistuu) | vain RSS.com:n oma soitin |
| Ulkoasu | brändin mukainen, samat fontit ja värit | vapaa | RSS.com:n pohja |
| Tieto Suomessa | ei (GitHub) | kyllä | ei |

Lähteet: <https://julkai.se/>, <https://julkai.se/ukk/>, <https://julkai.se/kayttoonotto/>,
<https://julkai.se/oma-verkkotunnus/>, <https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits>

**Suositus: GitHub Pages tästä reposta.** Sivu syntyy samoista tiedostoista kuin kuvaukset,
syöte ja somepostaukset. Uusi jakso päivittyy sivulle samalla commitilla, eikä sitä tarvitse
kirjoittaa toiseen paikkaan. Lisäksi se on ilmainen myös omalla verkkotunnuksella.
julkai.se on hyvä nopeaan erilliseen sivuun, esimerkiksi kertaluonteiseen tapahtumasivuun.
Jaksosivustolle se toisi kuitenkin toisen tietolähteen, joka pitää muistaa päivittää käsin.
RSS.com:n oma sivu käy väliaikaiseksi linkiksi siihen asti, että oma sivu on valmis.

**Toteutettu 8.12.2026.** `scripts/build_site.py` tekee sivun jaksoista, `podcast.yaml`:sta,
`hosts.yml`:stä ja `assets/`:sta. Työnkulku `.github/workflows/pages.yml` julkaisee sen
aina, kun CI menee läpi `main`-haarassa, ja joka aamu klo 7.15. GitHub sammuttaa ajastetut
työnkulut 60 päivän hiljaisuuden jälkeen: pitkän tauon jälkeen aja `pages` käsin Actions-
välilehdeltä. Jakso tulee sivulle itsestään, kun sen
`julkaistu`-päivä koittaa, ja YouTube- ja Spotify-soittimet upotetaan, kun
`youtube_id` ja `spotify_url` on kirjattu. Ennen ensimmäistä julkaisua sivulla lukee
"Ensimmäiset jaksot julkaistaan tammikuussa 2027".

Osoite on <https://aikamatkapodcast.fi/> (19.12.2026). Vanha osoite
`aikamatka.github.io/podcast/` ohjautuu siihen. Verkkotunnus ja syötteen oma osoite on
kuvattu ohjeessa [verkkotunnus.md](verkkotunnus.md).
