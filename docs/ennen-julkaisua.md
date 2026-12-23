# Ennen ensimmäistä julkaisua

Rasti ruutuun, kun kohta on tehty. Kohdat, jotka vaativat omistajien päätöstä, on merkitty
**P**.

## Päätökset

- [x] **P** Nimen kirjoitusasu on **AIkamatka** (päätetty 8.12.2026). `texts.py check`
      hylkää muodon "AI-kamatka". Puhuttu intro voi jäädä ennalleen, koska nimi äännetään
      samoin.
- [x] **P** Isännöinti: **oma syöte** (päätetty 19.12.2026, molemmat juontajat; aiemmin
      RSS.com:n ilmainen taso 8.12.2026), ks. [julkaisu.md](julkaisu.md#päätökset). Siirron
      vaiheet: [verkkotunnus.md](verkkotunnus.md#siirto-omaan-syötteeseen).
- [x] **P** RSS.com:n jaksot 1–3 poistettu 21.12.2026 (molemmat juontajat hyväksyivät).
      RSS.com:n syötteessä ei ole jaksoja.
- [ ] **P** RSS.com:n tili: poistetaanko? Mietitään vielä. Tili jättää paluutien auki.
      Poisto on peruuttamaton, joten se vaatii molempien hyväksynnän. Katso ennen poistoa
      RSS.com:n asetuksista, onko se lähettänyt syötteensä itse hakemistoihin.
- [x] **P** Tunnusmusiikki (päätetty 11.12.2026): **"Background Music", JonasBlakewood
      (Pixabay)**, ks. [tunnusmusiikki.md](tunnusmusiikki.md). Jaksot 1–3 on
      renderöity uudelleen uudella tunnarilla 16.12.2026.
- [x] **P** Julkaisutahti (päätetty 8.12.2026): **jaksot 1–3 kaikki kerralla tammikuun 2027
      alussa**, sen jälkeen yksi uusi jakso kahden viikon välein. Jaksojen 1–3 yhdeksän
      klippiä jaetaan ensimmäisille viikoille, jotta somessa on jatkuvasti sisältöä ennen
      jaksoa 4.
- [x] **P** Tarkka julkaisupäivä: **tiistai 12.1.2027 klo 7.00**, ensimmäinen tiistai
      loppiaisen jälkeen. Klipit 13.–25.1., jakso 4 26.1.2027 (ajastettu 16.12.2026,
      `schedule_clips.py launch 2027-01-12 1 2 3 --until 2027-01-26`).
- [x] **P** Sisällön lisenssi (päätetty 8.12.2026): koodi MIT (`LICENSE`), tekstit ja kuvat
      CC BY 4.0 (`LICENSE-CONTENT`).
- [ ] **P** Molempien juontajien hyväksyntä jaksojen 1–3 lopullisille versioille ja
      somekuvateksteille.
- [ ] **P** Mikä käynnistää `pages`-ajon julkaisuaamuna kello 7.00? GitHubin ajastus ei
      siihen riitä: 9.–23.12.2026 jokainen ajastettu ajo alkoi noin 5–20 tuntia myöhässä, ja
      myöhästynyt ajo on vihreä (mittaus:
      [julkaisu.md](julkaisu.md#jakson-julkaisu-vaiheittain), "Julkaisuaamu"). Ilman muuta
      käynnistystä traileri ja jaksot 1–3 tulisivat syötteeseen ja sivulle tunteja myöhässä
      (17.–23.12. ajastetut ajot alkoivat noin kello 12–14). Kunnes tämä on päätetty, 7.1.
      ja 12.1. toimitaan vaihtoehdon 1 mukaan. Vaihtoehdot:
  1. Juontaja käynnistää ajon käsin kello 7.01 (ohje julkaisu.md:ssä). Tämä
     toimii jo nyt eikä tarvitse uusia tunnuksia, mutta jonkun pitää olla paikalla joka
     julkaisuaamu.
  2. Ajastin GitHubin ulkopuolella käynnistää ajon (`gh workflow run` tai rajapinnan
     `workflow_dispatch`). Juontajan omalla koneella se käyttää koneen omaa
     `gh`-kirjautumista, mutta koneen pitää olla päällä kello 7. Pilvipalvelussa se
     tarvitsee GitHubin käyttöoikeustunnuksen (token), jolla on tämän repon
     Actions-kirjoitusoikeus ja joka säilytetään GitHubin ulkopuolella. Se olisi poikkeus
     AGENTS.md:n sääntöön 2.

## Tilit ja asetukset

- [x] Podcastille yhteinen sähköposti, jota molemmat lukevat (16.12.2026). Sitä
      tarvitaan RSS-syötteen omistajaosoitteeksi, joka on julkinen, sekä tilien palautukseen.
      Se on RSS.com-tilin sähköposti (tarkistettu 18.12.2026), jota RSS.com käyttää syötteen
      omistajaosoitteena. Erillistä kenttää ei ole. Syötteessä ei vielä ollut osoitetta
      ennen ensimmäistä jaksoa; tarkista `<itunes:email>` ennen Spotify-vahvistusta. Omassa
      syötteessä osoite on `podcast.yaml` → `syote.omistaja_sahkoposti` (19.12.2026).
- [ ] Kaksivaiheinen tunnistautuminen kaikilla tileillä (YouTube, Instagram, TikTok,
      Buffer, GitHub-organisaatio). Toinen omistaja varalle jokaiseen, jos alusta sen sallii.
- [x] YouTube: kanavan banneri, kuvaus (`youtube_kanava`) ja kahva @aikamatka ovat livenä
      (8.12.2026). Kuvauksen kaksi kirjoitusvirhettä korjataan käsin.
- [x] YouTube: kanavan oletusasetukset: kieli suomi, kategoria Tiede ja tekniikka, "ei
      lapsille suunnattu", maa Suomi ja avainsanat (`youtube_avainsanat`), asetettu
      Studiossa 17.12.2026. Jaksojen lataus asettaa nämä jokaiselle videolle itse, mutta
      Bufferin Shorts-klipit nojaavat kanavan oletuksiin.
- [x] YouTube: podcast-soittolista "AIkamatka" luotu (10.12.2026, YouTube Studio → Luo →
      Uusi podcast), id `podcast.yaml` → `kanavat.youtube.soittolista`.
- [x] YouTube: puhelinvahvistus tehty (rajapinta: pitkät videot sallittu, 10.12.2026).
- [x] Instagram- ja TikTok-biot ovat livenä (8.12.2026, `instagram_bio`, `tiktok_bio`).
- [x] Instagram @aikamatkapodcast: ammattilaistili (Buffer hyväksyi tilin) ja bion linkki
      sivustolle <https://aikamatkapodcast.fi/> (17.12.2026, osoite vaihdettu 22.12.2026).
- [ ] LinkedIn-sivu AIkamatka (linkedin.com/company/setup/new, tyyppi "Yritys", toimiala
      Online Audio and Video Media, koko 0–1, verkkosivusto
      <https://aikamatkapodcast.fi/>). Logo `assets/avatar.png`, kansikuva
      `assets/linkedin-kansi.png`, iskulause ja Tietoja-teksti `texts/profiilit.md` →
      `linkedin_iskulause` ja `linkedin_tietoja`. Molemmat juontajat sivun ylläpitäjiksi ja
      omiin kokemuksiin "Juontaja, AIkamatka". Kirjaa osoite `podcast.yaml` →
      `kanavat.linkedin`. Ei Bufferia: jaksot jaetaan käsin juontajien omilta profiileilta
      omalla näkökulmalla, ja sivu jakaa ne edelleen.
- [ ] TikTok @aikamatkapodcast: bion linkki vaatii yritystilin tai 1000 seuraajaa.
- [ ] Juontajien tilit ovat tiedostossa `hosts.yml`. Klippien kuvateksteihin tulevat
      automaattisesti @-maininnat (Instagram, TikTok) ja kanavalinkit (YouTube). Instagramin
      collab-kutsu lähtee klipissä puhuville juontajille postauksen mukana
      (`buffer_post.py`, päätetty 18.12.2026). YouTuben yhteistyökutsut lisätään Studiossa
      käsin (ks. [julkaisu.md](julkaisu.md)). Juontajan pitää hyväksyä kutsu, jotta
      postaus näkyy myös hänen profiilissaan.
- [x] Päivittäinen Buffer-täydennys (`fill`, docs/julkaisu.md) päällä 21.12.2026:
      `BUFFER_AUTO` = `true`, ympäristö `buffer-auto` ajetaan vain `main`-haarasta. Lauri:
      repoon ei yhdistetä julkaisuja ilman hyväksyntää, joten kaiken repossa olevan voi
      julkaista.
- [x] Buffer: Instagram, TikTok ja YouTube liitetty podcastin Buffer-organisaatioon, id:t
      `podcast.yaml` → `some.buffer` (17.12.2026).
- [x] `BUFFER_API_KEY` on asetettu (9.12.2026) organisaation salaisuudeksi. Arvoja ei
      liitetä chattiin. Oikea ajo `buffer.yml`:llä odottaa `buffer`-ympäristössä sen
      juontajan hyväksyntää, joka ei käynnistänyt ajoa (AGENTS.md sääntö 4). Kun
      organisaatioon tulee muita repoja, rajaa avain tähän repoon:

      ```bash
      gh secret set BUFFER_API_KEY --org aikamatka --repos podcast
      ```
- [ ] Santeri hyväksyy repokutsun (maintain). Lisää hänet sen jälkeen `buffer`-ympäristön
      hyväksyjäksi: Settings → Environments → buffer → Required reviewers. Siihen asti
      Lauri hyväksyy omat ajonsa ylläpitäjän ohituksella.
- [ ] Klippien ja jaksojen R2-lataus (`scripts/upload_clips.py`, `scripts/upload_episode.py`)
      tarvitsee R2-avaimen, joka on rajattu
      ämpäriin `aikamatka-media` (Object Read & Write, Cloudflaressa R2 → Manage API
      tokens). Samat arvot menevät myös paikalliseen `.env`-tiedostoon:

      ```bash
      gh secret set R2_ACCOUNT_ID --org aikamatka --repos podcast
      gh secret set R2_ACCESS_KEY_ID --org aikamatka --repos podcast
      gh secret set R2_SECRET_ACCESS_KEY --org aikamatka --repos podcast
      ```
- [x] YouTube-lataus rajapinnan kautta (10.12.2026): Google Cloud -projekti, suostumusnäyttö
      "In production", `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` ja
      `YOUTUBE_REFRESH_TOKEN` organisaation salaisuuksina ja paikallisessa `.env`:ssä,
      soittolistan id `podcast.yaml`:ssa. Ohje: docs/youtube.md.
- [x] RSS.com:n syöte on livenä (`podcast.yaml` → `kanavat.rss`).
- [x] Jaksot 1–3 ladattu RSS.com:iin (18.12.2026). Jakso 1 on ajastettu 12.1.2027 klo 7.00.
      Jaksot 2 ja 3 ovat luonnoksina, koska ilmaistasolla voi olla ajastettuna vain yksi
      jakso kerrallaan (toinen ajastus ohjaa maksulliseen tilaukseen).
- [x] RSS.com → Episodes → jakso 1 → Unschedule (21.12.2026): jaksot 1–3 ovat kaikki
      luonnoksia, eikä RSS.com julkaise mitään omaan syötteeseensä, jolla on sama
      `podcast:guid` kuin omalla syötteellä. Jaksot poistettiin samana päivänä, ks.
      Päätökset yllä.
- [x] Oma syöte: kansikuva (19.12.2026) ja jaksojen 1–3 lopulliset mp3:t (20.12.2026) R2:ssa
      (`scripts/upload_episode.py`), `audio_url`:t commitattu ja `feed.aikamatkapodcast.fi`
      ohjattu omaan syötteeseen 20.12.2026, ks. [verkkotunnus.md](verkkotunnus.md#siirto-omaan-syötteeseen).
- [ ] Julkaisuketjun vartijat (toteutettu 23.12.2026) ovat `main`-haarassa ja niiden
      ensimmäiset ajot ovat vihreitä: `pages`-ajon työ `verify` vertaa julkista syötettä
      repoon jokaisen julkaisun jälkeen, `live-check` tarkistaa mp3:t ja syötteen päivittäin,
      ja `build_feed.py` epäonnistuu, jos jaksolta puuttuu `audio_url` kolme päivää ennen
      julkaisua tai sen jälkeen. Ks. [julkaisu.md](julkaisu.md#jakson-julkaisu-vaiheittain).
- [ ] **12.1.2027 klo 7.01:** käynnistä `pages` käsin (Actions → pages → Run workflow tai
      `gh workflow run pages --repo aikamatka/podcast`), koska ajastettu ajo on ollut tunteja
      myöhässä. Ei ennen seitsemää. Ajon työ `verify` on vihreä. Sama omalta koneelta:
      `python3 scripts/check_live.py feed` näyttää `ok` jaksoille 3, 2 ja 1 sekä
      trailerille. Jos jakso puuttuu, käynnistä uusi `pages`-ajo.
- [x] Oma verkkotunnus `aikamatkapodcast.fi` ja syötteen osoite
      `https://feed.aikamatkapodcast.fi/` (19.12.2026, ohje: [verkkotunnus.md](verkkotunnus.md)).
      Hakemistoihin annetaan syötteen osoitteeksi tämä eikä RSS.com:n osoite.
- [x] Verkkotunnuksen jälkityöt (22.12.2026, ohjeen kohta 8): Enforce HTTPS päällä,
      Instagramin bion linkki vaihdettu. Google Cloudin suostumusnäyttö jätettiin
      tarkoituksella ennalleen. RSS.com:n verkkosivukenttä on tarpeeton, koska syöte on oma.
- [x] YouTube-kanavan linkki sivustolle (Studio → Mukauttaminen → Profiili → Linkit):
      "Kaikki jaksot" `https://aikamatkapodcast.fi/` (22.12.2026).
- [x] Traileri omaan syötteeseen (päätetty 21.12.2026, molemmat juontajat): mp3
      `jaksot/ennakko/aikamatka-ennakko.mp3` R2:ssa (`upload_episode.py ennakko <kansio>`) ja
      `ennakko.yaml` → `traileri.julkaisu.audio_url` commitattu `main`iin ennen 7.1.2027.
      Syöte näyttää sen 7.1.2027 klo 7.00 alkaen, ks. [julkaisu.md](julkaisu.md#traileri-syötteessä).
- [ ] **7.1.2027 klo 7.01: traileri syötteeseen.** Käynnistä `pages` käsin (Actions →
      pages → Run workflow tai `gh workflow run pages --repo aikamatka/podcast`), koska
      ajastettu ajo on ollut tunteja myöhässä. Ei ennen seitsemää. Ajon työ `verify` on
      vihreä. Tämä on samalla 12.1. julkaisun kenraaliharjoitus.
- [ ] **7.1.2027 klo 7.30 jälkeen: syöte hakemistoihin.** Juontajat tekevät tämän käsin
      (ei skriptiä, ei rajapintaa):
  1. Tarkista syöte: `python3 scripts/check_live.py feed` näyttää rivin `ok   trailer` eikä
     yhtään `FAIL`-riviä. Tarkistus vertaa julkista syötettä repoon: syötteessä pitää olla
     traileri "Uusi podcast tekoälystä ja Suomen turvallisuudesta" eikä vielä jaksoja 1–3.
     `pages` ajaa saman tarkistuksen jokaisen julkaisun lopuksi (työ `verify`). Jos traileri
     puuttuu, käynnistä `pages` uudelleen ja tarkista sen jälkeen.
  2. Lisää osoite `https://feed.aikamatkapodcast.fi/` (aina tämä, ei `feed.xml`-osoitetta
     eikä RSS.com:n osoitetta) näihin:
     - **Spotify for Creators** (creators.spotify.com → olemassa oleva ohjelma, RSS).
       Omistus vahvistetaan koodilla, joka tulee syötteen omistajaosoitteeseen
       `aikamatka-podcast@proton.me`.
     - **Apple Podcasts Connect** (podcastsconnect.apple.com → uusi ohjelma → RSS-syöte).
       Apple validoi syötteen ja tarkistaa ohjelman käsin, mikä voi kestää päiviä.
     - **Amazon Music for Podcasters** (podcasters.amazon.com), vahvistus samaan osoitteeseen.
     - **Podimo** (podimo.com, podcastereille: RSS-syötteen lisäys).
     - **Pocket Casts** (pocketcasts.com/submit).
     - **Podcast Index** (podcastindex.org/add). Tarkista ensin hausta, onko ohjelma jo
       siellä RSS.com:n vanhalla osoitteella; jos on, päivitä osoite, älä lisää toista.
  3. Kirjaa hyväksytyt ohjelmasivut `podcast.yaml` → `kanavat` (ja jaksoille
     `spotify_url`/`apple_url`, kun ne näkyvät).
  4. Jos hakemisto hylkää syötteen, koska siinä on vain traileri (Applen ohje sallii
     trailerin jaksotyyppinä; Spotify ja muut eivät kerro), lisää syöte siihen uudelleen
     12.1.2027 klo 7.30 jälkeen, kun jaksot 1–3 ovat syötteessä.

## Sisältö

- [x] Klippien isännöinti Bufferia varten: R2-ämpäri `aikamatka-media` osoitteessa
      `https://aikamatka.lavanti.fi` (9.12.2026), ks. [julkaisu.md](julkaisu.md).
- [x] Klipit ladattu (`scripts/upload_clips.py N <klippikansio>`) ja `video_url`:t
      kirjattu jaksoille 1–3 (9.12.2026). Klipit ovat julkisesti ladattavissa heti, kun osoitteet
      ovat repossa.
- [x] Jaksot 1–3 ladattu YouTubeen ja ajastettu 12.1.2027 klo 7.00 (17.12.2026).
- [ ] YouTube-yhteistyökutsut jaksoihin 1–3 molempien juontajien kanaville ja kutsujen
      hyväksyntä, ks. [julkaisu.md](julkaisu.md).
- [ ] Jakson 1 video on 2,6 Gt. Se on YouTubeen ja Spotifyhin sopiva, mutta Bufferiin vain
      klipit (alle 1 Gt).
- [ ] Pikkukuvat ovat 1280×720 (YouTube). Tarkista tekstin luettavuus mobiilikoossa.
- [ ] Jakson kuvauksen loppuun linkit Instagramiin, TikTokiin ja podcast-sovelluksiin heti,
      kun osoitteet ovat tiedossa (`podcast.yaml` → `kanavat`).
- [ ] Tekstitykset YouTubeen. Video-editorin litterointi tuottaa sanatason ajat, joista
      saa .srt-tiedoston. Tekstitys parantaa saavutettavuutta ja hakunäkyvyyttä.
- [x] Traileri (54 s) ajastettu somessa 7.1.2027 (`ennakko.yaml`, 20.12.2026).
- [ ] Tiiseri (37 s) somessa 3.1.2027 ennen traileria (`ennakko.yaml`, Lauri 21.12.2026):
      tekstin hyväksyntä, sitten `buffer_post.py create ennakko`. Jakson 3 klippi 3 (25.1.)
      otettiin jonosta tilalle; päivittäinen täydennys ajastaa sen uudelleen.
- [ ] Spotifyyn ja Applelle sama ääni "trailer"-jaksona omassa syötteessä 7.1.2027 (ks.
      Tilit ja asetukset).
- [x] Jaksojen 1–3 klipit uudella kansifreimillä, yhteisellä outrolla ja pikkukuvat
      luettavammalla tekstillä (Video-editori 20.12.2026); R2:ssa ja Bufferissa.
- [ ] Jaksojen 1–3 YouTube-videot vaihdettu 20.12. renderöinteihin
      (`youtube_upload.py N <video> --replace`, 21.12.2026). Vanhat videot ovat yksityisiä
      ilman ajastusta (`julkaisu.youtube_korvattu`); poisto Studiossa molempien
      hyväksynnällä. Yhteistyökutsut uusille videoille Studiossa käsin.
- [ ] Kanavatraileri YouTubeen tilaamattomille katsojille.
- [ ] Julkaisupostaus omistajien omilla tileillä samana päivänä (Santeri ja Lauri), ja
      podcastin tili mainittuna.

## Julkinen repo

- [x] `python3 scripts/leak_scan.py` ei löydä mitään (CI ajaa sen jokaisessa pushissa ja
      käy läpi myös kaikki historiassa lisätyt rivit). GitHubin salaisuuksien tunnistus ja
      push protection ovat päällä (9.12.2026).
- [ ] Repon kuvaus on `texts/profiilit.md` → `lyhyt`, ja aiheet podcast, tekoäly, suomi.
- [ ] Santeri on organisaation jäsen (on) ja hyväksyy, että hänen nimensä ja titteliään
      käytetään julkisessa repossa.
