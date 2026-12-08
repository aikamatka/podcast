# AIkamatka

![AIkamatka](assets/yleiskuva-1200x630.png)

AIkamatka on podcast yhteiskunnasta ja siitä, miten teknologia ja tekoäly vaikuttavat Suomen
tulevaisuuteen. Juontajina ovat Santeri Leinonen, turvallisuuspolitiikan asiantuntija,
sekä Lauri Lavanti, johtava ohjelmistokehittäjä ja tekoälyasiantuntija. Podcastissa pureudutaan
erityisesti tekoälyyn ja sen vaikutuksiin yhteiskunnan eri osa-alueisiin.

- YouTube: [@aikamatka](https://www.youtube.com/@aikamatka)
- Instagram: [@aikamatkapodcast](https://www.instagram.com/aikamatkapodcast/)
- TikTok: [@aikamatkapodcast](https://www.tiktok.com/@aikamatkapodcast)

Tässä repossa ovat podcastin julkaisun työkalut, jaksojen metatiedot ja brändiaineisto.
Tekstit, kuvat ja tarkistukset ovat avoimia, jotta jokainen jakso julkaistaan samalla
tavalla.

## Sisältö

| Polku | Mitä |
|---|---|
| [`podcast.yaml`](podcast.yaml) | **keskeinen kuvaus** ja kaikki siitä johdetut tekstit, kanavat ja asetukset |
| [`episodes/`](episodes/) | jaksojen otsikot, kuvaukset, luvut, klipit ja pikkukuvat |
| [`assets/`](assets/) | avatarit, kansikuva (3000×3000) ja YouTube-banneri |
| [`texts/`](texts/) | generoidut profiili- ja jaksotekstit, valmiina liitettäviksi |
| [`scripts/`](scripts/) | tarkistukset, renderöinti, RSS-syöte, Buffer-ajastus, vuototarkistus |
| [`docs/`](docs/) | [julkaisuvaihtoehdot](docs/julkaisu.md), [tunnusmusiikki](docs/tunnusmusiikki.md), [tarkistuslista](docs/ennen-julkaisua.md), [työkalut](docs/tyokalut.md) |
| [`AGENTS.md`](AGENTS.md), [`.claude/skills/`](.claude/skills/) | ohjeet koodausagenteille |

## Jaksot

| # | Otsikko |
|---|---|
| 1 | Miksi tekoäly on iso juttu? |
| 2 | Tekoäly ja osallisuus: helpottaako agentti asiointia? |
| 3 | Digitaalinen itsenäisyys ja USA:n tekoälyrajoitukset |

## Pikaohje

```bash
pip install -r requirements.txt
scripts/fetch-fonts.sh
python3 scripts/texts.py check
python3 scripts/render_assets.py
```

Videot ja äänitiedostot eivät ole gitissä. Ne julkaistaan alustoille, ks.
[docs/julkaisu.md](docs/julkaisu.md).

## Lisenssit

- **Koodi** (`scripts/`, `.github/`) on MIT-lisensoitu ([LICENSE](LICENSE)).
- **Tekstit ja kuvat** (logo, `assets/`, `texts/`, `episodes/`, `podcast.yaml`, `docs/`) ovat
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) -lisensoituja
  ([LICENSE-CONTENT](LICENSE-CONTENT)). Merkitse lähteeksi "AIkamatka / Santeri Leinonen ja
  Lauri Lavanti".
- **Fontti** Red Hat Display on SIL Open Font License 1.1 -lisensoitu (Red Hat).
- **Tunnusmusiikki** on kolmannen osapuolen musiikkia, eikä se kuulu tämän repon
  lisenssiin. Sen kredit on jokaisen jakson kuvauksessa.
