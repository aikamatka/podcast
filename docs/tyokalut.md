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
   tarkistetaan, syöte rakennetaan ja klipit ajastetaan.

Jaksokansio on omistajien yksityisessä tallennuksessa, eikä sen polkua kirjata tähän repoon.
Polku annetaan komennolle argumenttina.

## Komennot

| Komento | Mitä tekee |
|---|---|
| `scripts/fetch-fonts.sh` | hakee Red Hat Display -fontit (SIL OFL) kansioon `fonts/` |
| `python3 scripts/import_episode.py <kansio> <N>` | tuo jakson N metatiedot ja pikkukuvan |
| `python3 scripts/texts.py check` | tarkistaa kaikki tekstit rajoja ja keskeistä kuvausta vasten |
| `python3 scripts/texts.py render` | kirjoittaa liitettävät tekstit kansioon `texts/` |
| `python3 scripts/texts.py episode N` | tulostaa jakson N YouTube- ja RSS-kuvauksen |
| `python3 scripts/render_assets.py` | renderöi avatarit, kansikuvan, bannerin ja OG-kuvan |
| `python3 scripts/build_feed.py` | rakentaa `build/feed.xml`:n (vain oma isännöinti) |
| `python3 scripts/upload_clips.py N <klippikansio>` | lataa jakson N klipit R2:een, kirjaa `video_url`:t ja tarkistaa ne (`--dry-run`, `--verify`) |
| `python3 scripts/buffer_post.py create N --dry-run` | näyttää jakson N klippipostaukset |
| `python3 scripts/buffer_post.py create N` | ajastaa ne Bufferiin, lukee takaisin ja kirjaa id:t |
| `python3 scripts/youtube_upload.py N <video> --dry-run` | näyttää jakson N YouTube-latauksen; ilman lippua lataa, ajastaa ja kirjaa `youtube_id`:n (docs/youtube.md) |
| `python3 scripts/leak_scan.py` | estää yksityisten polkujen, sähköpostien ja avainten pääsyn julki |

Riippuvuudet ovat Python 3.11+, PyYAML, Pillow ja ffprobe (vain tuonnissa).
