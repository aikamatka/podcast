# Työkalut: mistä jakso syntyy

Jakso kulkee kahden repon läpi:

1. **Video-editori** (erillinen repo, Laurin työkalu) tekee raakatallenteista valmiin jakson.
   Se synkronoi kaksi kameraa, litteroi (Whisper, sanatason ajat), tunnistaa puhujan
   kameroiden äänitasoerosta, leikkaa hiljaisuudet ja väärät aloitukset deterministisillä
   säännöillä ja vaihtaa kuvaa puhujan mukaan. Santeri on aina vasemmalla tai ylhäällä,
   Lauri oikealla tai alhaalla. Lisäksi se lisää alkupalan, tunnarin, nimiplanssit ja
   luvut ja tekee pystyklipit tekstityksineen.
   Tuloksena syntyy jaksokansio, jossa ovat `ai-kamatka-NN.mp4`/`.mp3`, YouTube-kuvaus,
   pikkukuva ja `someklipit/`. Kielimallia ei käytetä leikkauspäätöksiin. Jokainen
   leikkaus kirjataan, ja tulos on toistettavissa lähdemediasta ja asetuksista.
2. **Tämä repo** julkaisee. `scripts/import_episode.py <jaksokansio> <N>` tuo kansiosta
   julkiset metatiedot ja pikkukuvan. Media jää repon ulkopuolelle. Sen jälkeen tekstit
   tarkistetaan, jakso ladataan YouTubeen, klipit R2:een ja ajastetaan Bufferiin, ja
   sivusto päivittyy. Jakson mp3 ladataan R2:een, ja oma RSS-syöte rakennetaan sivuston
   mukana (RSS.com:n tilalle 19.12.2026, ks. docs/julkaisu.md).

Jaksokansio on omistajien yksityisessä tallennuksessa, eikä sen polkua kirjata tähän repoon.
Polku annetaan komennolle argumenttina.

## Komennot

| Komento | Mitä tekee |
|---|---|
| `scripts/fetch-fonts.sh` | hakee Red Hat Display -fontit (SIL OFL) kansioon `fonts/` |
| `python3 scripts/import_episode.py <kansio> <N>` | tuo jakson N metatiedot ja pikkukuvan |
| `python3 scripts/texts.py check` | tarkistaa kaikki tekstit rajoja ja keskeistä kuvausta vasten |
| `python3 scripts/texts.py render` | kirjoittaa liitettävät tekstit kansioon `texts/` |
| `python3 scripts/texts.py episode N` | tulostaa jakson N YouTube- ja RSS-kuvauksen (`episode ennakko`: trailerin RSS-kuvaus) |
| `python3 scripts/render_assets.py` | renderöi avatarit, kansikuvan, bannerin ja OG-kuvan |
| `python3 scripts/contact_sheet.py` | kokoaa kaikki brändikuvat yhteen esikatselukuvaan `build/` |
| `python3 scripts/build_site.py [--now AIKA] [--today PVM]` | rakentaa sivuston `build/site/`; jakso näkyy `julkaistu`-päivän klo 7.00 alkaen kuten syötteessä (`--today PVM`: kaikki enintään sen päivän jaksot) |
| `python3 scripts/schedule_clips.py episode N PVM` / `launch PVM N… --until PVM` | suunnittelee jakson ja klippien päivät; `--write` tallentaa, `--force` siirtää jo päivätyn jakson |
| `python3 scripts/upload_clips.py N\|ennakko <klippikansio>` | lataa jakson N klipit (tai trailerin) R2:een, kirjaa `video_url`:t ja tarkistaa ne (`--dry-run`, `--verify`) |
| `python3 scripts/buffer_post.py channels` | listaa Buffer-kanavien id:t `podcast.yaml`:iin |
| `python3 scripts/buffer_post.py create N\|ennakko --dry-run` | näyttää jakson N klippipostaukset (tai ennakkopostaukset) ja sen, mitkä mahtuvat jonoon |
| `python3 scripts/buffer_post.py fill --dry-run` | kaikki lähteet aikajärjestyksessä jonorajaan (10/kanava) asti; työnkulku `buffer` ajaa tämän päivittäin |
| `python3 scripts/buffer_post.py create N` | ajastaa ne Bufferiin ja kirjaa id:t heti; käytä mieluummin työnkulkua `buffer` |
| `python3 scripts/buffer_post.py verify N\|ennakko\|all` | lukee kirjatut postaukset Bufferista ja vertaa ne repoon (teksti, kanssatekijät, ajankohta, poistettu tai epäonnistunut) sekä klipin R2:een (renderöity uudelleen ajastuksen jälkeen); työnkulku `buffer` ajaa `verify all`:n päivittäin |
| `python3 scripts/upload_episode.py N <jaksokansio>` | lataa jakson N mp3:n R2:een, kirjaa `audio_url`:n ja tarkistaa sen kuten Apple (`--dry-run`, `--verify`); `cover` lataa kansikuvan; `ennakko <kansio>` lataa trailerin mp3:n (`aikamatka-ennakko.mp3`) ja kirjaa sen `ennakko.yaml` → `traileri` |
| `python3 scripts/build_feed.py [--now AIKA] [--check]` | rakentaa syötteen `build/feed.xml`; jakso ja traileri (`ennakko.yaml` → `traileri`, "trailer"-jakso ilman numeroa) ovat mukana `julkaistu`-päivän klo 7.00 alkaen; `--check` tarkistaa Applen vaatimukset ja mediaosoitteet, `--planned --offline` toimii ennen latausta; epäonnistuu ja nimeää jakson, jos päivätyltä jaksolta puuttuu `audio_url` kolme päivää ennen julkaisupäivää tai sen jälkeen |
| `python3 scripts/check_live.py feed [--now AIKA] [--dry-run]` | hakee julkisen syötteen ja vertaa sitä repoon: jokainen jakso, jonka julkaisuaika on mennyt, on syötteessä oikealla mp3-osoitteella ja koolla (`--wait S` yrittää uudelleen S sekunnin ajan, `--feed URL\|TIEDOSTO` lukee muun syötteen); työnkulku `pages` ajaa tämän jokaisen julkaisun jälkeen |
| `python3 scripts/check_live.py media [--dry-run]` | tarkistaa ilman tunnuksia, että jokaisen päivätyn jakson ja trailerin mp3 vastaa R2:ssa kirjatulla koolla, kuten Apple sen hakee; ongelma lasketaan vasta, kun se toistuu kolmella katsomalla kymmenen sekunnin välein; työnkulku `live-check` ajaa molemmat tarkistukset päivittäin |
| `python3 -m unittest discover -s tests` | ajaa testit: ei verkkoa, keksityt jaksot ja mallisyöte `tests/fixtures/live-feed.xml` |
| `python3 scripts/youtube_upload.py N <video> --dry-run` | näyttää jakson N YouTube-latauksen; ilman lippua lataa, ajastaa ja kirjaa `youtube_id`:n (docs/youtube.md) |
| `python3 scripts/youtube_upload.py N <video> --replace` | jo ladatun jakson uusi renderöinti: lataa ja ajastaa uuden, sitten vanha yksityiseksi ilman ajastusta ja pois soittolistalta (ei poisteta) |
| `python3 scripts/youtube_upload.py update N --dry-run` | näyttää, miten jo ladatun jakson N YouTube-tiedot eroavat reposta; ilman lippua kirjoittaa ne reposta videoon |
| `python3 scripts/leak_scan.py` | estää yksityisten polkujen, sähköpostien ja avainten pääsyn julki |

Riippuvuudet ovat Python 3.11+, PyYAML ja Pillow (versiot lukittu `requirements.txt`:ssä,
Dependabot ehdottaa päivitykset kuukausittain) sekä ffprobe (vain tuonnissa).

## CI

- `ci` ajaa jokaisessa pull requestissa ja `main`-pushissa testit, vuototarkistuksen (myös
  koko historian), tekstien ja jaksodatan tarkistuksen, generoitujen tekstien ja kuvien
  ajantasaisuuden, sivuston ja syötteen rakennuksen, klippien ja jaksojen mp3:ien osoitteet
  R2:ssa ja Buffer-suunnitelman.
- `pages` julkaisee sivuston ja syötteen, kun `ci` menee läpi `main`-haarassa. Se on myös
  ajastettu joka aamulle 7.00 ja 7.20 Suomen aikaa (UTC-ajastus kattaa kesä- ja talviajan),
  mutta GitHub on käynnistänyt ajastetut ajot noin 5–20 tuntia myöhässä, joten
  julkaisuaamuna se käynnistetään käsin (docs/julkaisu.md, "Julkaisuaamu"). Julkaisun
  jälkeen työ `verify` vertaa julkista syötettä repoon (`check_live.py feed`).
- `live-check` tarkistaa kerran päivässä ilman tunnuksia, että päivättyjen jaksojen mp3:t
  vastaavat R2:ssa ja että julkisessa syötteessä on jokainen jakso, jonka julkaisuaika on
  mennyt (`check_live.py media` ja `feed`). Sekin on ajastettu ajo, joten se ei hälytä
  tiettyyn kellonaikaan.
- `buffer` ajastaa klipit käsin käynnistettynä. Kuivaharjoitus ei tarvitse hyväksyntää;
  oikea ajo odottaa `buffer`-ympäristössä toisen juontajan hyväksyntää. Kun
  `BUFFER_AUTO` on `true`, se täydentää jonon myös joka aamu (`fill`,
  ympäristö `buffer-auto`, ks. docs/julkaisu.md).
- Actionit on lukittu commit-SHA:han ja fontit commitiin ja tarkistussummiin.
