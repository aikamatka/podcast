# Ennen ensimmäistä julkaisua

Rasti ruutuun, kun kohta on tehty. Kohdat, jotka vaativat omistajien päätöstä, on merkitty
**P**.

## Päätökset

- [ ] **P** Nimen kirjoitusasu on joko "AIkamatka" (keskeinen kuvaus ja logo) tai
      "AI-kamatka" (jaksojen 1–3 kuvaukset ja intron puhuttu teksti). `texts.py check`
      varoittaa eroista. Valinnan jälkeen kuvaukset korjataan, ja tarvittaessa
      `podcast.yaml` → `nimi` muutetaan.
- [ ] **P** Isännöinti: Buzzsprout (A) vai oma RSS ja R2 (B), ks. [julkaisu.md](julkaisu.md).
- [ ] **P** Tunnusmusiikki, ks. [tunnusmusiikki.md](tunnusmusiikki.md). Jos tunnari vaihtuu,
      jaksot 1–3 renderöidään uudelleen.
- [ ] **P** Julkaisutahti ja ensimmäinen päivä. Suositus: jaksot 1–3 kerralla julkaisupäivänä,
      jotta uusi kuulija löytää heti useamman jakson. Sen jälkeen jakso joka toinen viikko,
      klipit 2–3 päivän välein jaksojen välissä.
- [ ] **P** Sisällön lisenssi julkisessa repossa. Ehdotus: koodi MIT (`LICENSE`), tekstit ja
      kuvat "kaikki oikeudet pidätetään" tai CC BY 4.0.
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

      Myöhemmin valinnan mukaan `BUZZSPROUT_API_TOKEN` (A) tai `R2_ACCESS_KEY_ID`,
      `R2_SECRET_ACCESS_KEY` ja `R2_ACCOUNT_ID` (B), sekä `YOUTUBE_CLIENT_ID`,
      `YOUTUBE_CLIENT_SECRET` ja `YOUTUBE_REFRESH_TOKEN`.
- [ ] Spotify for Creators: ohjelman omistuksen vahvistus RSS:n kautta. Apple Podcasts
      Connect: syötteen lisäys. Lisäksi Amazon Music, Podimo, Pocket Casts ja Podcast Index.

## Sisältö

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
