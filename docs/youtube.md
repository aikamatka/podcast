# YouTube-lataus rajapinnan kautta: käyttöönotto

`scripts/youtube_upload.py` lataa kokonaisen jakson kanavalle @aikamatka YouTube Data API
v3:lla. Video menee yksityisenä ja ajastettuna (`julkaistu` + `some.aikataulu.jakso_klo`),
ja YouTube julkaisee sen itse sovittuna hetkenä. Skripti asettaa myös pikkukuvan, lisää
videon podcast-soittolistaan ja kirjaa `julkaisu.youtube_id`:n tiedostoon `episode.yaml`.

Tämä ohje tehdään kerran. Avaimia ei liitetä chattiin eikä kirjoiteta tähän repoon.

## 1. Google Cloud -projekti

1. Kirjaudu <https://console.cloud.google.com/> tilillä, joka omistaa kanavan @aikamatka
   (tai on sen brändätyn tilin omistaja).
2. Luo uusi projekti, nimi esimerkiksi `aikamatka-julkaisu`.
3. **APIs & Services → Library** → hae "YouTube Data API v3" → **Enable**.

## 2. Suostumusnäyttö (OAuth consent screen)

1. **Google Auth Platform → Branding**: sovelluksen nimi "AIkamatka julkaisu", tukiosoitteeksi
   podcastin yhteinen sähköposti. **Älä lataa logoa**: logo vaatii Googlen verifioinnin.
   - Application home page: `https://aikamatka.github.io/podcast/`
   - Application privacy policy link: `https://aikamatka.github.io/podcast/tietosuoja.html`
     (`scripts/build_site.py` tekee sivun)
   - Terms of Service: tyhjä.
   - Authorised domains: `aikamatka.github.io`.
   Ilman kotisivua ja tietosuojasivua sovellusta ei voi siirtää tilaan "In production".
   Sivusto on nykyään osoitteessa `aikamatkapodcast.fi`, mutta nämä github.io-osoitteet
   jätettiin tarkoituksella ennalleen, koska ne ohjautuvat uuteen domainiin
   (ks. [verkkotunnus.md](verkkotunnus.md), kohta 8).
2. **Audience**: käyttäjätyyppi **External**.
3. **Data Access → Add or remove scopes**: lisää `https://www.googleapis.com/auth/youtube`.
   Yksi scope riittää latauksiin, pikkukuviin ja soittolistaan.
4. **Audience → Publishing status → Publish app**, jolloin tila on **In production**.
   Tämä on tärkein kohta: tilassa "Testing" refresh token vanhenee 7 päivässä, ja lataus
   lakkaa toimimasta seuraavalla jaksolla.
   Sovellusta ei tarvitse lähettää Googlen verifiointiin. Ilman sitä kirjautuessa näkyy
   varoitus "Google hasn't verified this app": valitse **Advanced → Go to … (unsafe)**. Se
   on turvallista, koska sovellus on omamme. Marraskuusta 2026 lähtien myös verifioimattoman
   projektin lataukset voivat olla julkisia (aiemmin ne lukittiin yksityisiksi).

Lähteet: <https://developers.google.com/identity/protocols/oauth2#expiration>,
<https://developers.google.com/youtube/v3/revision_history>

## 3. OAuth-asiakas

1. **Google Auth Platform → Clients → Create client**, tyyppi **Desktop app**, nimi
   esimerkiksi "youtube_upload.py".
2. Kopioi Client ID ja Client secret suoraan repon juuren `.env`-tiedostoon (git ei seuraa
   sitä). Rivit ovat muotoa `YOUTUBE_CLIENT_ID=…` ja `YOUTUBE_CLIENT_SECRET=…`.

## 4. Refresh token, kerran omalla koneella

```bash
python3 scripts/youtube_upload.py auth | sed 's/^/YOUTUBE_REFRESH_TOKEN=/' >> .env
```

Komento avaa selaimen. Kirjaudu kanavan omistajana, valitse kanava @aikamatka, jos Google
kysyy, ja hyväksy. Skripti tulostaa refresh tokenin vain vakiotulosteeseen, joten se menee
suoraan `.env`:iin eikä näy ruudulla. Jokainen `auth`-ajo tekee uuden tokenin; jos ajat sen
uudelleen, poista vanha `YOUTUBE_REFRESH_TOKEN=`-rivi `.env`:stä.

## 5. Arvot GitHubiin

Kaikki kolme arvoa luetaan `.env`:stä ja ohjataan `gh`:lle, joten ne eivät näy ruudulla
eivätkä jää komentohistoriaan:

```bash
for k in YOUTUBE_CLIENT_ID YOUTUBE_CLIENT_SECRET YOUTUBE_REFRESH_TOKEN; do grep "^$k=" .env | cut -d= -f2- | gh secret set "$k" --org aikamatka --visibility all; done
```

`--visibility all` tarvitaan, koska organisaation salaisuudet näkyvät oletuksena vain
yksityisille repoille, ja tämä repo on julkinen. Tarkista lopuksi nimet (arvoja ei näytetä):

```bash
gh secret list --org aikamatka
```

## 6. Soittolista ja tarkistus

```bash
python3 scripts/youtube_upload.py playlists
```

Podcast-soittolista luodaan YouTube Studiossa (Luo → Uusi podcast, nimi "AIkamatka").
Kopioi sen id (alkaa `PL`) kohtaan `podcast.yaml` →
`kanavat.youtube.soittolista`. Id ei ole salaisuus. Jos komento toimii, tunnukset ovat
kunnossa.

Kanavan pitää olla puhelinvahvistettu, muuten oma pikkukuva ja yli 15 minuutin videot eivät
onnistu (docs/ennen-julkaisua.md).

## Käyttö

Molempien juontajien hyväksyntä tarvitaan ennen oikeaa latausta (AGENTS.md, sääntö 4).
Näytä ensin kuivaharjoitus:

```bash
python3 scripts/youtube_upload.py 4 <polku/ai-kamatka-04.mp4> --dry-run
```

Se tulostaa otsikon, julkaisuajan, pikkukuvan, soittolistan ja koko pyynnön sekä
estävät puutteet (`julkaistu` puuttuu, aika on mennyt, soittolista puuttuu, tiedoston koko
ei vastaa `episode.yaml`:ia). Mitään ei lähetetä. Hyväksynnän jälkeen sama komento ilman
`--dry-run`-lippua lataa videon ja kirjoittaa `youtube_id`:n. Commitoi `episode.yaml` sen
jälkeen.

- Videotiedoston polku annetaan argumenttina, eikä sitä kirjata mihinkään.
- Jos lataus katkeaa, skripti yrittää uudelleen samaan istuntoon. Jos ajo kaatuu
  kokonaan ennen kuin id on kirjattu, aja se uudelleen alusta.
- Jos `youtube_id` on jo kirjattu, uusi ajo ei lataa videota uudelleen. Se asettaa vain
  pikkukuvan ja lisää videon soittolistaan, jos se puuttuu sieltä.
- `--private` tekee testilatauksen: yksityinen, ei ajastusta eikä soittolistaa, eikä
  mitään kirjata tiedostoon. Poista testivideo YouTube Studiosta heti tarkistuksen jälkeen.

Tunnisteet ovat kanavan avainsanat (`podcast.yaml` → `johdetut.youtube_avainsanat`, enintään
500 merkkiä). Kysymykseen "Muokattu sisältö" skripti vastaa "ei". Jos jaksossa joskus on
aidolta näyttävää tekoälyllä tehtyä tai muokattua ääntä, kuvaa tai tapahtumaa, muuta
`containsSyntheticMedia` skriptissä ennen latausta.

### Jo ladatun videon tiedot

```bash
python3 scripts/youtube_upload.py update 4 --dry-run
```

Kuivaharjoitus näyttää, mitkä kentät eroavat repon ja YouTuben välillä. Ilman lippua komento
kirjoittaa otsikon, kuvauksen, tunnisteet, kategorian, kielen ja tilan reposta videoon. Studiossa
käsin muutettu otsikko tai kuvaus korvautuu siis repon versiolla. Näkyvyyteen ja ajastukseen
komento ei koske, eivätkä Studiossa tehdyt yhteistyökutsut, loppunäytöt tai kortit muutu. Tee tekstimuutokset siksi
repoon (`episode.yaml`, sitten `texts.py check`). Tämä on peruttava muutos, joten siihen riittää
toisen juontajan hyväksyntä (AGENTS.md, sääntö 4).

Kiintiö: lataus maksaa 1 yksikön omasta latauskiintiöstään (100 päivässä), pikkukuva ja
soittolista 50 yksikköä kumpikin tavallisesta 10 000 yksikön päiväkiintiöstä.
