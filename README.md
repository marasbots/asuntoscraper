# AsuntoScraper

Kerää myynnissä olevat omistusasunnot Vantaalta, Espoosta ja Helsingistä Google Sheetsiin.

## Ominaisuudet

- ✅ Scrapeaa Etuovi.fi ja Vuokraovi.fi
- ✅ Tallentaa Google Sheetsiin (pilvi)
- ✅ Duplikaattitarkistus (osoite + hinta)
- ✅ Kerää kaikki tiedot: yhteisvastike, remontit, kunto, jne.
- ✅ Automaattinen päivitys (cron)
- ✅ Analyysivalmius

## Tietokentät

| Kenttä | Kuvaus |
|--------|--------|
| ID | Uniikki tunniste (osoite + hinta) |
| Osoite | Katuosoite |
| Kaupunki | Vantaa/Espoo/Helsinki |
| Alue | Kaupunginosa (Tikkurila, Leppävaara...) |
| Hinta € | Myyntihinta |
| Koko m² | Asunnon koko |
| Hinta/m² | Laskettu hinta per neliö |
| Huoneet | Huone määrä |
| Rakennusvuosi | Talon rakennusvuosi |
| Kunto | Hyvä/Tyydyttävä/Välttävä |
| Kerros | Kerros/kerroksia |
| Hissi | Kyllä/Ei |
| Lämmitys | Kauko/lämpöpumppu/sähkö |
| Yhteisvastike €/kk | Kuukausittainen vastike |
| Remontit | Tehdyt/remontoidut asiat |
| Myyntiaika | Milloin laitettu myyntiin |
| Lähde | Etuovi.fi / Vuokraovi.fi |
| Päivitetty | Viimeisin päivitysaika |

## Asennus

### 1. Riippuvuudet

```bash
pip install playwright gspread google-auth
playwright install chromium
```

### 2. Google Sheets API

1. Mene [Google Cloud Consoleen](https://console.cloud.google.com/)
2. Luo uusi projekti
3. Ota käyttöön Google Sheets API ja Google Drive API
4. Luo Service Account ja lataa credentials JSON
5. Jaa Google Sheet Service Accountin sähköpostille (view & edit)

### 3. Konfigurointi

Muokkaa `asuntoscraper.py`:

```python
SHEET_ID = "YOUR_GOOGLE_SHEET_ID_HERE"  # Google Sheet ID
CREDENTIALS_FILE = "/path/to/credentials.json"  # Service Account JSON
```

### 4. Käyttö

```bash
python asuntoscraper.py
```

### 5. Automaattinen ajo (Cron)

Ajetaan kerran päivässä klo 8:

```bash
0 8 * * * /usr/bin/python3 /path/to/asuntoscraper.py >> /var/log/asuntoscraper.log 2>&1
```

## Google Sheets linkki

🔗 [Asuntodata - Vantaa Espoo Helsinki](https://docs.google.com/spreadsheets/d/10W1pDeceZubwKS3amWlCzLn5TLc5v89HptFIWE-enJY/edit)

## Analyysi

Kun data on kerätty, voit analysoida:

- Hinnat alueittain (pivot-taulukko)
- Hinta/m² trendit (kaavio)
- Remonttien vaikutus hintaan
- Yhteisvastikkeen vaikutus
- Uudet vs. vanhat asunnot

## Kehitys

Tulevat ominaisuudet:
- [ ] Oikotie.fi tuki
- [ ] Tarkemmat tiedot (kunto, remontit)
- [ ] Hintavertailu historia
- [ ] Alertit (uudet asunnot tietyn hintaiset)
- [ ] Karttavisualisointi

## Lisenssi

MIT
