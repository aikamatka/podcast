# Ennen ensimmäistä julkaisua

Rasti ruutuun, kun kohta on tehty. Kohdat, jotka vaativat omistajien päätöstä, on merkitty
**P**.

## Päätökset

- [x] **P** Nimen kirjoitusasu on **AIkamatka** (päätetty 8.12.2026). `texts.py check`
      hylkää muodon "AI-kamatka". Puhuttu intro voi jäädä ennalleen, koska nimi äännetään
      samoin.
- [x] **P** Isännöinti: **RSS.com, ilmainen taso** (päätetty 8.12.2026), ks. [julkaisu.md](julkaisu.md).
- [ ] **P** Tunnusmusiikki, ks. [tunnusmusiikki.md](tunnusmusiikki.md). Jos tunnari vaihtuu,
      jaksot 1–3 renderöidään uudelleen.
- [x] **P** Julkaisutahti (päätetty 8.12.2026): **jaksot 1–3 kaikki kerralla tammikuun 2027
      alussa**, sen jälkeen yksi uusi jakso kahden viikon välein. Jaksojen 1–3 yhdeksän
      klippiä jaetaan ensimmäisille viikoille, jotta somessa on jatkuvasti sisältöä ennen
      jaksoa 4.
- [ ] **P** Tarkka julkaisupäivä tammikuun alussa.
- [x] **P** Sisällön lisenssi (päätetty 8.12.2026): koodi MIT (`LICENSE`), tekstit ja kuvat
      CC BY 4.0 (`LICENSE-CONTENT`).
- [ ] **P** Molempien juontajien hyväksyntä jaksojen 1–3 lopullisille versioille ja
      somekuvateksteille.

## Tilit ja asetukset

- [ ] Podcastille yhteinen sähköposti, esim. alias, jota molemmat lukevat. Sitä tarvitaan
      RSS-syötteen omistajaosoitteeksi, joka on julkinen, sekä tilien palautukseen.
- [ ] Kaksivaiheinen tunnistautuminen kaikilla tileillä (YouTube, Instagram, TikTok,
      Buffer, GitHub-organisaatio). Toinen omistaja varalle jokaiseen, jos alusta sen sallii.
- [ ] YouTube: kanavan avatar (`assets/avatar.png`) ja banneri (`assets/youtube-banneri.png`),
      kuvaus `texts/profiilit.md` → `youtube_kanava`, kahva @aikamatka. Lisäksi kanavan
      oletusasetukset: kieli suomi, kategoria Tiede ja tekniikka, "ei lapsille suunnattu".
- [ ] YouTube: luo soittolista "AIkamatka – kaikki jaksot" ja merkitse se podcastiksi
      (YouTube Studio → Sisältö → Podcastit).
- [ ] YouTube: puhelinvahvistus, jotta pidempien videoiden ja omien pikkukuvien lataus toimii.
- [ ] Instagram @aikamatkapodcast: ammattilaistili (Creator), avatar, bio `instagram_bio`,
      linkki YouTubeen tai linkkisivulle.
- [ ] TikTok @aikamatkapodcast: avatar ja bio `tiktok_bio`. Bion linkki vaatii yritystilin
      tai 1000 seuraajaa.
- [ ] Juontajien tilit ovat tiedostossa `hosts.yml`. Klippien kuvateksteihin tulevat
      automaattisesti @-maininnat (Instagram, TikTok) ja kanavalinkit (YouTube). Instagramin
      collab-kutsut molemmille juontajille lisätään Bufferissa käsin ennen julkaisua, koska
      Bufferin rajapinnassa ei ole niille kenttää. `buffer_post.py` tulostaa listan.
      Juontajien pitää hyväksyä kutsu, jotta postaus näkyy myös heidän profiilissaan.
- [ ] Buffer: liitä Instagram, TikTok ja YouTube podcastin Buffer-organisaatioon. Aja
      `python3 scripts/buffer_post.py channels` ja kirjaa id:t `podcast.yaml`:iin.
- [ ] GitHub Secrets (organisaatio aikamatka), aseta komentoriviltä, älä liitä arvoja
      chattiin:

      ```bash
      gh secret set BUFFER_API_KEY --org aikamatka --visibility all
      ```

      Klippien R2-lataus (`scripts/upload_clips.py`) tarvitsee R2-avaimen, joka on rajattu
      ämpäriin `aikamatka-media` (Object Read & Write, Cloudflaressa R2 → Manage API
      tokens). Samat arvot menevät myös paikalliseen `.env`-tiedostoon:

      ```bash
      gh secret set R2_ACCOUNT_ID --org aikamatka --repos podcast
      gh secret set R2_ACCESS_KEY_ID --org aikamatka --repos podcast
      gh secret set R2_SECRET_ACCESS_KEY --org aikamatka --repos podcast
      ```
- [ ] YouTube-lataus rajapinnan kautta: Google Cloud -projekti, suostumusnäyttö tilaan
      "In production", `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` ja
      `YOUTUBE_REFRESH_TOKEN` sekä soittolistan id `podcast.yaml`:iin. Ohje: docs/youtube.md.
- [ ] Spotify for Creators: ohjelman omistuksen vahvistus RSS:n kautta. Apple Podcasts
      Connect: syötteen lisäys. Lisäksi Amazon Music, Podimo, Pocket Casts ja Podcast Index.

## Sisältö

- [x] Klippien isännöinti Bufferia varten: R2-ämpäri `aikamatka-media` osoitteessa
      `https://aikamatka.lavanti.fi` (9.12.2026), ks. [julkaisu.md](julkaisu.md).
- [ ] Klipit ladattu (`scripts/upload_clips.py N <klippikansio>`) ja `video_url`:t
      kirjattu jaksoille 1–3. Klipit ovat julkisesti ladattavissa heti, kun osoitteet
      ovat repossa.
- [ ] Jakson 1 video on 2,6 Gt. Se on YouTubeen ja Spotifyhin sopiva, mutta Bufferiin vain
      klipit (alle 1 Gt).
- [ ] Pikkukuvat ovat 1280×720 (YouTube). Tarkista tekstin luettavuus mobiilikoossa.
- [ ] Jakson kuvauksen loppuun linkit Instagramiin, TikTokiin ja podcast-sovelluksiin heti,
      kun osoitteet ovat tiedossa (`podcast.yaml` → `kanavat`).
- [ ] Tekstitykset YouTubeen. Video-editorin litterointi tuottaa sanatason ajat, joista
      saa .srt-tiedoston. Tekstitys parantaa saavutettavuutta ja hakunäkyvyyttä.
- [ ] Traileri, noin 60 s, esim. kolmesta parhaasta klipistä, sekä Spotifyyn ja Applelle
      "trailer"-jakso.
- [ ] Kanavatraileri YouTubeen tilaamattomille katsojille.
- [ ] Julkaisupostaus omistajien omilla tileillä samana päivänä (Santeri ja Lauri), ja
      podcastin tili mainittuna.

## Julkinen repo

- [ ] `python3 scripts/leak_scan.py` ei löydä mitään (CI ajaa sen jokaisessa pushissa).
- [ ] Repon kuvaus on `texts/profiilit.md` → `lyhyt`, ja aiheet podcast, tekoäly, suomi.
- [ ] Santeri on organisaation jäsen ja hyväksyy, että hänen nimensä ja titteliään
      käytetään julkisessa repossa.
