#!/usr/bin/env python3
"""
Asuntoscraper - Kerää myynnissä olevat omistusasunnot Vantaa, Espoo, Helsinki
Tallentaa Google Sheetsiin, tarkistaa duplikaatit
"""

import json
import re
import time
from datetime import datetime
from typing import Optional, Dict, List
import hashlib

# Selenium/Playwright for scraping
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Asenna playwright: pip install playwright && playwright install")
    raise

# Google Sheets API
try:
    import gspread
    from google.oauth2.service_account import Credentials
except ImportError:
    print("Asenna gspread: pip install gspread")
    raise


class AsuntoScraper:
    def __init__(self, sheet_id: str, credentials_file: str):
        """
        Alustaa scraperin
        
        Args:
            sheet_id: Google Sheets tiedoston ID
            credentials_file: Google Service Account credentials JSON
        """
        self.sheet_id = sheet_id
        self.credentials_file = credentials_file
        self.sheet = self._init_sheets()
        self.existing_ids = self._load_existing_ids()
        
    def _init_sheets(self):
        """Alustaa Google Sheets yhteyden"""
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        creds = Credentials.from_service_account_file(
            self.credentials_file, scopes=scopes
        )
        client = gspread.authorize(creds)
        return client.open_by_key(self.sheet_id).sheet1
    
    def _load_existing_ids(self) -> set:
        """Lataa olemassa olevat asunto-ID:t duplikaattitarkistusta varten"""
        try:
            records = self.sheet.get_all_records()
            ids = set()
            for row in records:
                # ID = osoite + hinta (hash)
                addr = str(row.get('Osoite', '')).strip()
                price = str(row.get('Hinta €', '')).strip()
                if addr and price:
                    id_str = f"{addr}_{price}"
                    ids.add(hashlib.md5(id_str.encode()).hexdigest())
            return ids
        except Exception as e:
            print(f"Varoitus: ID:iden lataus epäonnistui: {e}")
            return set()
    
    def generate_id(self, address: str, price: str) -> str:
        """Generoi uniikki ID osoitteesta ja hinnasta"""
        id_str = f"{address.strip()}_{price.strip()}"
        return hashlib.md5(id_str.encode()).hexdigest()
    
    def is_duplicate(self, address: str, price: str) -> bool:
        """Tarkistaa onko asunto jo tietokannassa"""
        return self.generate_id(address, price) in self.existing_ids
    
    def scrape_etuovi(self, city: str, pages: int = 3) -> List[Dict]:
        """
        Scrapeaa asuntoja Etuovi.fi:stä
        
        Args:
            city: Kaupunki (vantaa, espoo, helsinki)
            pages: Kuinka monta sivua scrapataan
        """
        apartments = []
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
            page = context.new_page()
            
            for page_num in range(1, pages + 1):
                url = f"https://www.etuovi.com/myytavat-asunnot/{city}?page={page_num}"
                print(f"Haetaan: {url}")
                
                try:
                    page.goto(url, wait_until='networkidle')
                    time.sleep(2)  # Odota JS-latausta
                    
                    # Etsi asuntolistaukset
                    listings = page.query_selector_all('[data-testid="listing-card"]')
                    
                    for listing in listings:
                        try:
                            apt = self._parse_etuovi_listing(listing, city)
                            if apt and not self.is_duplicate(apt['osoite'], apt['hinta']):
                                apartments.append(apt)
                                self.existing_ids.add(self.generate_id(apt['osoite'], apt['hinta']))
                        except Exception as e:
                            print(f"Virhe parsiessa listaa: {e}")
                            continue
                            
                except Exception as e:
                    print(f"Virhe sivua {page_num} ladatessa: {e}")
                    continue
            
            browser.close()
        
        return apartments
    
    def _parse_etuovi_listing(self, listing, city: str) -> Optional[Dict]:
        """Parsii yhden asunnon tiedot Etuovi-listauksesta"""
        try:
            # Osoite
            address_elem = listing.query_selector('[data-testid="address"]')
            address = address_elem.inner_text() if address_elem else ""
            
            # Hinta
            price_elem = listing.query_selector('[data-testid="price"]')
            price_text = price_elem.inner_text() if price_elem else ""
            price = self._parse_price(price_text)
            
            # Koko
            size_elem = listing.query_selector('[data-testid="size"]')
            size_text = size_elem.inner_text() if size_elem else ""
            size = self._parse_size(size_text)
            
            # Huoneet
            rooms_elem = listing.query_selector('[data-testid="rooms"]')
            rooms = rooms_elem.inner_text() if rooms_elem else ""
            
            # Alue/kaupunginosa
            area_elem = listing.query_selector('[data-testid="area"]')
            area = area_elem.inner_text() if area_elem else ""
            
            return {
                'id': self.generate_id(address, price),
                'osoite': address,
                'kaupunki': city.capitalize(),
                'alue': area,
                'hinta': price,
                'koko': size,
                'hinta_m2': self._calculate_price_m2(price, size),
                'huoneet': rooms,
                'rakennusvuosi': '',  # Vaatii tarkemman haun
                'kunto': '',  # Vaatii tarkemman haun
                'kerros': '',  # Vaatii tarkemman haun
                'hissi': '',  # Vaatii tarkemman haun
                'lammitys': '',  # Vaatii tarkemman haun
                'yhteisvastike': '',  # Vaatii tarkemman haun
                'remontit': '',  # Vaatii tarkemman haun
                'myyntiaika': datetime.now().strftime('%Y-%m-%d'),
                'lahde': 'Etuovi.fi',
                'paivitetty': datetime.now().strftime('%Y-%m-%d %H:%M')
            }
        except Exception as e:
            print(f"Virhe parsiessa: {e}")
            return None
    
    def _parse_price(self, price_text: str) -> str:
        """Parsii hinnan tekstistä"""
        # Poista välit ja yksiköt, jätä vain numero
        price = re.sub(r'[^\d]', '', price_text)
        return price
    
    def _parse_size(self, size_text: str) -> str:
        """Parsii neliömäärän tekstistä"""
        match = re.search(r'(\d+[,.]?\d*)', size_text.replace(',', '.'))
        if match:
            return match.group(1).replace(',', '.')
        return ""
    
    def _calculate_price_m2(self, price: str, size: str) -> str:
        """Laskee hinta/m²"""
        try:
            if price and size:
                p = float(price)
                s = float(size)
                return str(round(p / s, 2))
        except:
            pass
        return ""
    
    def save_to_sheets(self, apartments: List[Dict]):
        """Tallentaa asunnot Google Sheetsiin"""
        if not apartments:
            print("Ei uusia asuntoja tallennettavaksi")
            return
        
        # Muunna rivimuotoon
        rows = []
        for apt in apartments:
            row = [
                apt['id'],
                apt['osoite'],
                apt['kaupunki'],
                apt['alue'],
                apt['hinta'],
                apt['koko'],
                apt['hinta_m2'],
                apt['huoneet'],
                apt['rakennusvuosi'],
                apt['kunto'],
                apt['kerros'],
                apt['hissi'],
                apt['lammitys'],
                apt['yhteisvastike'],
                apt['remontit'],
                apt['myyntiaika'],
                apt['lahde'],
                apt['paivitetty']
            ]
            rows.append(row)
        
        # Lisää rivit
        self.sheet.append_rows(rows)
        print(f"Tallennettu {len(rows)} uutta asuntoa")
    
    def run(self, cities: List[str] = None, pages: int = 3):
        """
        Suorittaa täyden scrapen
        
        Args:
            cities: Lista kaupungeista (default: ['vantaa', 'espoo', 'helsinki'])
            pages: Kuinka monta sivua per kaupunki
        """
        if cities is None:
            cities = ['vantaa', 'espoo', 'helsinki']
        
        all_apartments = []
        
        for city in cities:
            print(f"\n=== Scrapeataan {city.capitalize()} ===")
            apartments = self.scrape_etuovi(city, pages)
            all_apartments.extend(apartments)
            print(f"Löydetty {len(apartments)} uutta asuntoa {city.capitalize()}:sta")
        
        print(f"\n=== Yhteensä {len(all_apartments)} uutta asuntoa ===")
        self.save_to_sheets(all_apartments)


def main():
    """Pääohjelma"""
    # Konfiguraatio
    SHEET_ID = "YOUR_GOOGLE_SHEET_ID_HERE"  # Korvaa oikealla ID:llä
    CREDENTIALS_FILE = "/path/to/credentials.json"  # Google Service Account
    
    scraper = AsuntoScraper(SHEET_ID, CREDENTIALS_FILE)
    
    # Scrapeaa kaikki kolme kaupunkia, 3 sivua per kaupunki
    scraper.run(cities=['vantaa', 'espoo', 'helsinki'], pages=3)


if __name__ == "__main__":
    main()
