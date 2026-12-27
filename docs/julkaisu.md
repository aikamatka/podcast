# Jaksojen julkaisu: vaihtoehdot ja suositus

Tarkistettu 7.12.2026 virallisista lähteistä (linkit kunkin kohdan perässä). Hinnat ja ehdot
muuttuvat, joten tarkista ne uudelleen ennen kuin maksat mitään.

## Päätökset

- **Ääni ja syöte: oma syöte** (päätetty 19.12.2026, molemmat juontajat; kumoaa yhteisen
  8.12. päätöksen RSS.com:sta). Syy: RSS.com:n
  ilmaistasolla mp3 ladataan käsin selaimessa, eikä siinä voi ajastaa kuin yhden jakson
  kerrallaan. Oma syöte maksaa 0 € ja julkaisee jakson itse oikeaan aikaan.
  - Syöte rakennetaan reposta (`scripts/build_feed.py`) ja julkaistaan nettisivun mukana
    GitHub Pagesissa osoitteessa `https://aikamatkapodcast.fi/feed.xml`. Hakemistoille
    annetaan sama oma osoite kuin ennenkin, `https://feed.aikamatkapodcast.fi/`, joka ohjaa
    tiedostoon 302:lla (ks. [verkkotunnus.md](verkkotunnus.md)).
  - Jakso tulee syötteeseen, kun sen `julkaistu`-päivän kellonaika `some.aikataulu.jakso_klo`
    (7.00) on mennyt ja työnkulku `pages` ajetaan sen jälkeen. `pages` on ajastettu joka
    aamulle 7.00 ja 7.20 Suomen aikaa, mutta GitHub on käynnistänyt ajastetut ajot noin 5–20
    tuntia myöhässä (mitattu 9.–23.12.2026). Julkaisuaamuna `pages` käynnistetään siksi
    käsin, ks. "Julkaisuaamu" kohdassa [Jakson julkaisu vaiheittain](#jakson-julkaisu-vaiheittain).
    Samana päivänä julkaistavat jaksot saavat sekunnin välein peräkkäiset ajat, jotta suurin
    numero on sovelluksissa uusin.
  - mp3 ja kansikuva ovat Cloudflare R2:ssa (ämpäri `aikamatka-media`, osoite
    `https://media.aikamatkapodcast.fi/`). `scripts/upload_episode.py` lataa ne. Ämpäri on
    julkinen, joten mp3 on ladattavissa jo ennen julkaisua, jos osoitteen löytää reposta.
    Tämä on hyväksytty (Lauri 19.12.2026). Syöte ja nettisivu odottavat julkaisuaikaa.
  - Latausmäärät: [OP3](https://op3.dev) (avoin, ilmainen, ei rekisteröitymistä).
    Syötteen jokainen mp3-osoite kulkee OP3:n kautta (`syote.tilastot_etuliite`), ja OP3
    ohjaa kuuntelijan R2:een 302:lla. OP3 tallentaa IP-osoitteet vain tiivisteinä, joiden
    avain vaihtuu kuukausittain. Tilastot: <https://op3.dev/show/3614e347-bdfb-500a-b843-8843d3694a3d>.
  - Ohjelman GUID (`podcast:guid`) on sama kuin RSS.com:n syötteessä, joten Podcast Index
    ja OP3 tunnistavat ohjelman samaksi.
  - Video menee YouTubeen (`scripts/youtube_upload.py`). Spotifyyn sen voi halutessaan
    ladata käsin Spotify for Creatorsissa (reitti 3 alla).
  - Syötteen omistajasähköposti on podcastin yhteinen osoite `aikamatka-podcast@proton.me`.
    Se on syötteessä julkinen, ja Apple ja Spotify lähettävät omistuksen vahvistuskoodit
    siihen.
- **Traileri syötteeseen 7.1.2027** (päätetty 21.12.2026, molemmat juontajat): trailerin ääni on
  syötteessä "trailer"-jaksona 7.1.2027 klo 7.00 alkaen, jotta syötteen voi lisätä
  hakemistoihin jo 7.1. eikä vasta 12.1. Ks. [Traileri syötteessä](#traileri-syötteessä).
- **Aiempi päätös: RSS.com, ilmainen taso** (8.12.2026–19.12.2026). Jaksot 1–3 ladattiin
  sinne 18.12.2026; mitä niille tehdään, ks. [ennen-julkaisua.md](ennen-julkaisua.md).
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

Päätös oli ensin RSS.com:n ilmainen taso ja 19.12.2026 alkaen vaihtoehto B, oma syöte
(ks. [Päätökset](#päätökset)).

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
| Oma syöte | mp3 R2:een, kuvaus `texts/jakso-NNN.md`, julkaisuaika `julkaistu` + 7.00 | `scripts/upload_episode.py N <jaksokansio> --dry-run`, sitten ilman lippua ja commit; työnkulku `pages` lisää jakson syötteeseen, kun se ajetaan julkaisuajan jälkeen (ks. "Julkaisuaamu" alla) |
| Spotify, Apple Podcasts, Amazon Music, Podimo, Pocket Casts, Overcast, Podcast Index | hakevat jakson omasta syötteestä itse | automaattinen sen jälkeen, kun syöte on lisätty kerran |
| Spotify-video (valinnainen) | jakson äänen korvaaminen videolla Spotify for Creatorsissa | käsin, noin 2 min |
| YouTube-yhteistyö | molempien juontajien kanavat kanssatekijöiksi videoon | käsin Studiossa, ks. alla |

**Jakson ääni omaan syötteeseen.** Tee tämä viimeistään neljä päivää ennen julkaisupäivää,
kun jakso on tuotu (`import_episode.py`) ja sille on päivä (`julkaistu`). Kolme päivää ennen
julkaisupäivää `build_feed.py` alkaa epäonnistua, jos päivätyltä jaksolta puuttuu
`audio_url`. Silloin `pages` on punainen eikä julkaise sivua eikä syötettä, kunnes mp3 on
ladattu tai päivää on siirretty.

1. Kuivaharjoitus: `python3 scripts/upload_episode.py N <jaksokansio> --dry-run`. Se
   näyttää kohdeosoitteen ja tarkistaa, että mp3:n koko on sama kuin `episode.yaml`:ssa.
   Jos koko eroaa, jakso on renderöity uudelleen tuonnin jälkeen: tuo se uudelleen ensin.
2. Lataus: sama ilman `--dry-run`. Skripti lataa mp3:n R2:een, kirjaa
   `julkaisu.audio_url`:n ja tarkistaa osoitteen kuten Apple (HEAD, koko, tyyppi,
   byte-range).
3. Tarkista syöte julkaisuhetkellä:
   `python3 scripts/build_feed.py --now <PVM>T07:00:59 --check`. Tulosteessa pitää
   näkyä jakso N, ja ennen sitä (`--now <PVM>T06:59`) ei.
4. `python3 scripts/leak_scan.py`, commit (`episodes: jakso N audio R2:ssa`) ja push
   `main`iin. Push ajastaa jakson julkaisun, joten se tarvitsee molempien juontajien
   hyväksynnän jakson julkaisulle (AGENTS.md sääntö 4), kuten YouTube-ajastuskin.

**Julkaisuaamu.** `pages` lisää jakson syötteeseen ja sivulle, kun se ajetaan kello 7.00
jälkeen. Ajastettuun ajoon ei voi luottaa. GitHub käynnisti 9.–23.12.2026 jokaisen
ajastetun `pages`-ajon vähintään 4 t 39 min ja enimmillään 19 t 53 min ajastetun ajan
jälkeen. 17.–23.12. ajot alkoivat noin kello 12–14 Suomen aikaa, ja 20.–22.12. neljästä
ajastetusta ajosta käynnistyi päivässä kaksi. Myöhässä alkanut ajo on vihreä, joten
myöhästymisestä ei tule ilmoitusta. Mittauksen voi toistaa:

```bash
gh run list --repo aikamatka/podcast --workflow pages --event schedule --limit 20
```

Käynnistä siksi `pages` julkaisuaamuna käsin kello 7.01 tai sen jälkeen, Actions-välilehdeltä
(pages → Run workflow) tai komennolla:

```bash
gh workflow run pages --repo aikamatka/podcast
```

Älä käynnistä ajoa ennen seitsemää: sellainen ajo ei julkaise jaksoa, vaikka se on vihreä.
Kello 7.01 on varma, koska samana päivänä julkaistavien jaksojen ajat ovat sekunnin välein
(7.00.00, 7.00.01, 7.00.02). Jos jonkin jakson aika menee vasta ajon aikana, `verify`
päättyy punaisena ja kehottaa käynnistämään uuden ajon. Silloin tarvitaan uusi ajo (Run
workflow tai Re-run all jobs): pelkkä epäonnistuneen työn uudelleenajo (Re-run failed jobs)
ei rakenna syötettä uudelleen. Luotettavampi käynnistys on juontajien päätettävä asia, ks.
[ennen-julkaisua.md](ennen-julkaisua.md#päätökset).

Syötettä ei tarvitse tarkistaa `curl`illa: jokaisen julkaisun jälkeen työ `verify` hakee
julkisen syötteen ja vertaa sitä repoon (`scripts/check_live.py feed`). Jokaisen jakson,
jonka julkaisuaika on mennyt, pitää olla syötteessä oikealla mp3-osoitteella ja koolla. Jos
jokin puuttuu, ajo on punainen. Saman tarkistuksen voi ajaa omalta koneelta:

```bash
python3 scripts/check_live.py feed
```

Jos jakso puuttuu, käynnistä uusi `pages`-ajo.

Syötteen ja mp3:ien mekaaniset tarkistukset (23.12.2026):

| Milloin | Mitä tarkistetaan |
|---|---|
| Jokainen PR ja `main`-push (CI) | päivättyjen jaksojen ja trailerin mp3 vastaa R2:ssa kuten Apple sen hakee ja on `episode.yaml`:iin kirjatun kokoinen (`check_live.py media`); syöte rakentuu ja täyttää Applen vaatimukset; testit (`tests/`) |
| Jokainen `pages`-ajo, ennen julkaisua (`build_feed.py`) | jaksolla, jonka päivä on tänään, mennyt tai enintään kolmen päivän päässä, on `audio_url`; muuten ajo epäonnistuu ja nimeää jakson. Syötteessä olevien jaksojen mp3:t ja kansikuva vastaavat |
| Jokainen `pages`-ajo, julkaisun jälkeen (`verify`) | julkisessa syötteessä on jokainen jakso, jonka julkaisuaika on mennyt, oikealla mp3-osoitteella ja koolla, eikä siinä ole jaksoa, jota repo ei vielä julkaise |
| Päivittäin (`live-check`) | samat ilman julkaisua: mp3:t R2:ssa, myös päivättyjen mutta vielä julkaisemattomien jaksojen, ja julkinen syöte |

Epäonnistunut ajo näkyy punaisena Actions-välilehdellä. GitHub lähettää siitä ilmoituksen
vain yhdelle henkilölle: ajon käynnistäjälle, ja ajastetusta ajosta sille, joka loi
työnkulun tai muutti viimeksi sen ajastusta. Toinen juontaja ei siis saa ilmoitusta.
Lähde: <https://docs.github.com/en/actions/monitoring-and-troubleshooting-workflows/monitoring-workflows/notifications-for-workflow-runs>

Koneellisesti ei tarkisteta, että mp3:n sisältö on oikea jakso: latauksen jälkeen verrataan
vain kokoa ja tyyppiä. OP3:n ohjaustakaan ei tarkisteta, sillä tarkistukset hakevat mp3:n
suoraan R2:sta, jotta ne eivät näy latauksina.

Kansikuva ladataan vain, kun `assets/kansikuva-3000.jpg` muuttuu:
`python3 scripts/upload_episode.py cover --dry-run`, sitten ilman lippua ja commit. Uusi
kuva saa uuden osoitteen, jotta sovellukset hakevat sen.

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
  Jaksot vuorottelevat, joten syötteessä aihe vaihtuu joka kerta. Poikkeus (Lauri,
  27.12.2026): jakson 1 klippi 1 siirrettiin käsin julkaisupäivän iltaan 12.1.2027.
- Sama klippi julkaistaan samana päivänä porrastettuna: TikTok klo 17.00, Instagram klo 18.30,
  YouTube Shorts klo 20.00 (`some.aikataulu.ajat`). Ajat säädetään alustojen
  analytiikan mukaan, kun dataa kertyy.
- Klipin kuvateksti, juontajien tägit ja ajastus menevät Bufferiin komennolla
  `scripts/buffer_post.py`. Instagramissa klipissä puhuvat juontajat (`klipit[].puhujat`)
  kutsutaan kanssatekijöiksi postauksen mukana (`metadata.instagram.collaborators`,
  päätetty 18.12.2026), ja he hyväksyvät kutsun. Shortsien YouTube-yhteistyö lisätään
  Studiossa käsin (ks. yllä).
- Klipin ensimmäinen freimi on kansikuva: puhuja terävänä, logo ja jakson numero sekä iso
  otsikko tummalla pohjalla, jotta teksti erottuu kaikesta kuvasta (Video-editori, päätetty
  18.12.2026). Instagram ja TikTok saavat kannen freimistä `some.kansifreimi_ms` (0).
  YouTube Shortsissa kantta ei voi valita rajapinnasta.
- Ennakkopostaukset (`ennakko.yaml`): tiiseri 3.1.2027 ja traileri 7.1.2027, samoin
  porrastettuna. Ne ladataan komennolla `upload_clips.py ennakko <kansio>`.
- **Jonoraja ja päivittäinen täydennys.** Bufferin ilmaistasolla jonossa voi olla enintään
  10 ajastettua postausta kanavaa kohden (`some.buffer.jonoraja`). `buffer_post.py fill`
  käy läpi kaikki jaksot ja ennakkopostaukset ja ajastaa aikaisimmat, jotka mahtuvat
  jonoon. `buffer`-työnkulku ajaa sen joka aamu klo 7.15, kun repomuuttuja `BUFFER_AUTO`
  on `true`. Silloin päivät, tekstit ja klipit hyväksytään kerran, kun ne yhdistetään
  `main`-haaraan, eikä jokaista täydennystä erikseen. Päällä 21.12.2026 alkaen (Lauri:
  repoon ei yhdistetä julkaisuja ilman hyväksyntää). Ympäristö `buffer-auto` ajetaan
  vain `main`-haarasta.
- Buffer hakee klipin omaan mediakirjastoonsa kerran (`buffer_asset`: id ja ETag), ja
  postaus viittaa siihen id:llä. Jos klippi renderöidään uudelleen samalla nimellä,
  `upload_clips.py` vertaa sisältöä (MD5) ja lataa sen uudelleen. Buffer hakee uuden
  version, kun ETag muuttuu. Postaukseen jo liitetty video ei vaihdu itsestään.
- Klippien videot ovat Cloudflare R2:ssa (ämpäri `aikamatka-media`, osoite
  `https://media.aikamatkapodcast.fi/klipit/NNN/<tiedosto>` 20.12.2026 alkaen; sama ämpäri
  vastaa yhä myös vanhassa osoitteessa `aikamatka.lavanti.fi`). Buffer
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
python3 scripts/buffer_post.py fill --dry-run
```

Klippien järjestys on Video-editorin oma: klippi 1 on jakson vahvin poiminta. Järjestystä voi
muuttaa siirtämällä klippejä `episode.yaml`:ssa ennen ajastusta.

Mekaaniset tarkistukset (20.12.2026):

| Milloin | Mitä tarkistetaan |
|---|---|
| Jokainen PR (`texts.py check`) | `video_url` on täsmälleen `klippimedia.julkinen_osoite/klipit/<NNN\|ennakko>/<tiedosto>` (oikea klippi, oikea jakso, oikea osoite); klipin `ajastus` on jakson julkaisun (`julkaistu` + `jakso_klo`) jälkeen; puhujat, otsikon pituus, kirjoitusasu |
| Jokainen PR (CI) | jokainen kirjattu klippiosoite vastaa R2:ssa: 200 ilman uudelleenohjausta, video/mp4, alle 1 Gt |
| Ennen ajastusta (`buffer_post.py`) | samat kentät, ajankohta tulevaisuudessa eikä ennen jaksoa, media kuten Buffer sen hakee; ajastuksen jälkeen postaus luetaan takaisin ja verrataan |
| Päivittäin (`verify all`) | ajastettu postaus vastaa yhä repoa (teksti, kanssatekijät, ajankohta) eikä ole poistettu tai epäonnistunut; klippiä ei ole renderöity uudelleen ajastuksen jälkeen. Virhe näkyy epäonnistuneena ajona ja sähköpostina |

Koneellisesti ei tarkisteta, vastaako klipin sisältö otsikkoa (Video-editorin paritus ja
juontajan silmä) eikä sitä, ovatko juontajat hyväksyneet Instagramin kanssatekijäkutsut.

## Traileri syötteessä

Ennakkotraileri (sama video kuin somessa 7.1.2027) on syötteessä omana kohteenaan:
`<itunes:episodeType>trailer</itunes:episodeType>`, ei jakson numeroa, GUID
`aikamatka-ennakko` (pysyvä, älä muuta), julkaisuaika 7.1.2027 klo 7.00 samalla
julkaisuaikaportilla kuin jaksot. Tiedot ovat `ennakko.yaml` → `traileri` (otsikko,
kuvaus, `julkaistu`, koko ja kesto), ja RSS-kuvaus on `texts/ennakko.md` (trailerin oma
teksti, ohjelman kuvaus, juontajat ja tunnusmusiikin kredit).

- Ääni: trailerivideon ääni mp3:ksi kuten jaksot (mono, 48 kHz, 160 kbit/s, äänekkyys
  jakson 1 tasolle, noin −16,4 LUFS). Somevideo on −14 LUFS, joten vain äänenvoimakkuutta
  lasketaan, esimerkiksi
  `ffmpeg -i aikamatka-traileri.mp4 -vn -map_metadata -1 -af volume=-1.9dB -ac 1 -ar 48000 -c:a libmp3lame -b:a 160k aikamatka-ennakko.mp3`.
  Jos traileri renderöidään uudelleen, kirjaa uuden mp3:n koko (`koko_tavua`) ja kesto
  `ennakko.yaml`:iin ennen latausta.
- Lataus: `python3 scripts/upload_episode.py ennakko <kansio> --dry-run`, sitten ilman
  lippua, ja commit. Osoite on
  `https://media.aikamatkapodcast.fi/jaksot/ennakko/aikamatka-ennakko.mp3`.
- Tarkistus: `python3 scripts/build_feed.py --now 2027-01-07T06:59 --check` ei näytä
  kohteita, `--now 2027-01-07T07:00:30 --check` näyttää vain trailerin ja
  `--now 2027-01-12T07:00:59 --check` jaksot 3, 2, 1 ja trailerin.
- Hakemistot: Applen vaatimus on "vähintään yksi jakso", ja Applen ohje luettelee
  trailerin yhdeksi jaksotyypiksi (Full, Trailer, Bonus), joten trailerin pitäisi riittää.
  Spotify, Amazon, Pocket Casts ja Podcast Index eivät kerro ohjeissaan, kelpaako pelkkä
  traileri (tarkistettu 21.12.2026). Varasuunnitelma: jos jokin hylkää syötteen 7.1.,
  se lisätään uudelleen 12.1.2027 klo 7.30 jälkeen. 7.1. tehtävälista:
  [ennen-julkaisua.md](ennen-julkaisua.md#tilit-ja-asetukset).
  Lähteet: <https://podcasters.apple.com/support/823-podcast-requirements>,
  <https://podcasters.apple.com/support/825-how-to-create-an-episode>,
  ja Spotifyn RSS-ohje (koskee Spotifyssa isännöityjä ohjelmia eikä kerro ulkoisen
  syötteen vähimmäisjaksoista) <https://support.spotify.com/us/creators/article/your-rss-feed/>.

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
aina, kun CI menee läpi `main`-haarassa. Lisäksi se on ajastettu joka aamulle klo 7.00 ja
7.20, mutta GitHub on käynnistänyt ajastetut ajot tunteja myöhässä (ks. "Julkaisuaamu"
kohdassa [Jakson julkaisu vaiheittain](#jakson-julkaisu-vaiheittain)). GitHub sammuttaa ajastetut
työnkulut 60 päivän hiljaisuuden jälkeen: pitkän tauon jälkeen aja `pages` käsin Actions-
välilehdeltä. Jakso tulee sivulle samalla ajolla kuin syötteeseen, kun `pages` ajetaan
`julkaistu`-päivänä klo 7.00 jälkeen (`some.aikataulu.jakso_klo`; 21.12.2026 asti sivu
näytti jakson jo keskiyöstä),
ja YouTube- ja Spotify-soittimet upotetaan, kun
`youtube_id` ja `spotify_url` on kirjattu. Ennen ensimmäistä julkaisua sivulla lukee
"Ensimmäiset jaksot julkaistaan tammikuussa 2027".

Osoite on <https://aikamatkapodcast.fi/> (19.12.2026). Vanha osoite
`aikamatka.github.io/podcast/` ohjautuu siihen. Verkkotunnus ja syötteen oma osoite on
kuvattu ohjeessa [verkkotunnus.md](verkkotunnus.md).
