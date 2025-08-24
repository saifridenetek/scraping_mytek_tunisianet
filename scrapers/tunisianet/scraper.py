from pyexpat import features
import requests
from bs4 import BeautifulSoup
import re
import json
from datetime import datetime
from urllib.parse import urljoin
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TunisianetScraper:
    BASE_URL = "https://www.tunisianet.com.tn"
    SEARCH_URL = "https://www.tunisianet.com.tn/457-climatiseur-tunisie-chaud-froid"

    def __init__(self, delay=2):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})

    def _parse_price(self, text):
        """Parse a price string like '1 199,000 DT' or '1.199,00' into a float (1199.0).

        Handles spaces, non-breaking spaces, dots as thousand separators and commas as decimal separators.
        Returns 0.0 on failure.
        """
        if not text:
            return 0.0
        s = text.strip()
        # normalize non-breaking space
        s = s.replace('\xa0', ' ')
        # remove currency letters and anything except digits, dot, comma and space
        s = re.sub(r'[^\d.,\s]', '', s)

        # If both dot and comma present, assume dot is thousand separator and comma is decimal
        if '.' in s and ',' in s:
            s = s.replace('.', '').replace(',', '.')
        else:
            # If only comma present, assume comma is decimal separator
            if ',' in s:
                s = s.replace(' ', '').replace(',', '.')
            else:
                # No comma: remove spaces and dots (thousand separators)
                s = s.replace(' ', '').replace('.', '')

        try:
            return float(s)
        except Exception:
            return 0.0

    def get_page_products(self, page=1):
        """Récupère les URLs des produits d'une page spécifique"""
        url = f"{self.SEARCH_URL}?page={page}&order=product.price.asc"
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')
            links = [urljoin(self.BASE_URL, a['href'])
                     for a in soup.select('.product-miniature a[href]')]
            logger.info(f"Page {page} - {len(links)} produits trouvés")
            return links
        except Exception as e:
            logger.error(f"Erreur page {page}: {e}")
            return []

    @staticmethod
    def extract_brand_from_title(title: str) -> str:
        """
        Extrait la marque d'un titre de climatiseur Tunisianet
        """
        # Liste de marques connues (à compléter au fur et à mesure du scraping)
        known_brands = [
            "Samsung", "LG", "Condor", "Cristor", "By Condor", "Whirlpool",
            "Bosch", "Beko", "TCL", "Midea", "Gree", "Hisense"
        ]
        
        # Nettoyage du titre
        clean_title = title.strip()
        
        # Vérifie si une marque connue est présente
        for brand in known_brands:
            if brand.lower() in clean_title.lower():
                return brand
        
        # Sinon, heuristique : prendre les 2-3 premiers mots avant un chiffre (ex : 9000BTU)
        match = re.match(r"Climatiseur\s+([A-Za-z\s]+?)(?=\s*\d)", clean_title, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        return "Inconnu"

    def extract_product_data(self, url):
        """Extrait les informations complètes d'un produit"""
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')

            title = soup.select_one('h1[itemprop="name"]').get_text(strip=True) if soup.select_one('h1[itemprop="name"]') else ""
            ref = soup.select_one('.product-reference [itemprop="sku"]')
            reference_produit = ref.get_text(strip=True) if ref else title[:50]

            brand = self.extract_brand_from_title(title)

            # Prix
            final_price = float(re.sub(r'[^\d.]', '', soup.select_one('.current-price [itemprop="price"]').get('content', '0'))) \
                if soup.select_one('.current-price [itemprop="price"]') else 0.0

            # price before discount: parse the displayed regular price if present
            price_before_discount = final_price
            discount = soup.select_one('#main .resume .product-prices .product-discount span.regular-price')
            if discount:
                raw = discount.get_text(strip=True)
                price_before_discount = self._parse_price(raw)

            # Image principale
            images = [img.get('src') or img.get('data-src') for img in soup.select('.product-images .thumb-container img')]
            main_image_url = urljoin(self.BASE_URL, images[-1]) if images else ""

            # Description
            description_div = soup.select_one('div[id^="product-description-short-"].prodes')
            if description_div:
                description = description_div.get_text(strip=True)


           
            btu_match = re.search(r'(\d+)\s*BTU', title + " " + description, re.IGNORECASE)
            btu = int(btu_match.group(1)) if btu_match else None
            inverter = bool(re.search(r'Inverter', title + " " + description, re.IGNORECASE))
            cooling_mode = "Chaud & Froid" if 'chaud' in title.lower() and 'froid' in title.lower() else "Froid"

            # Garantie
            warranty_match = re.search(r'(\d+)\s*an[s]?', description, re.IGNORECASE)
            warranty_years = int(warranty_match.group(1)) if warranty_match else None

            # Couleur
            color_tag = soup.select_one("dt.name:-soup-contains('Couleur') + dd.value")
            color = color_tag.get_text(strip=True) if color_tag else None

            print("Couleur:", color)
            # Disponibilité
            avail_tag = soup.select_one('#stock_availability')
            disponibilite = 'En Stock' if avail_tag and 'en stock' in avail_tag.get_text(strip=True).lower() \
                else 'Sur Commande' if avail_tag and 'sur commande' in avail_tag.get_text(strip=True).lower() \
                else 'Epuisé'

            product_data = {
                "url": url,
                "source": "tunisianet",
                "scraping_date": datetime.now().isoformat(),
                "product_id": re.search(r'/(\d+)-', url).group(1) if re.search(r'/(\d+)-', url) else None,
                "title": title,
                "reference_produit": reference_produit,
                "final_price": final_price,
                "price_before_discount": price_before_discount,
                "main_image_url": main_image_url,
                "description": description,
                "brand": brand,
                "btu": btu,
                "cooling_mode": cooling_mode,
                "inverter": inverter,
                "warranty_years": warranty_years,
                "color": color,
                "disponibilite": disponibilite
            }

            logger.info(f"Produit scrapé: {title} - {final_price} TND")
            return product_data

        except Exception as e:
            logger.error(f"Erreur scraping {url}: {e}")
            return None

    def test_product(self, url):
        """Test du scraping pour un produit spécifique et sauvegarde JSON"""
        data = self.extract_product_data(url)
        if data:
            with open('tunisianet_test_product.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"Données sauvegardées dans 'tunisianet_test_product.json'")
        return data


if __name__ == "__main__":
    scraper = TunisianetScraper()
    test_url = "https://www.tunisianet.com.tn/climatiseur-tunisie-chaud-froid/85474-climatiseur-cristor-by-condor-9000btu-chaud-froid-tropicalise-inverter-t3-cristor-09k-inv.html"
    scraper.test_product(test_url)
