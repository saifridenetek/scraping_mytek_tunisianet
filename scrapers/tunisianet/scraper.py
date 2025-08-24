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

    def extract_product_data(self, url):
        """Extrait les informations complètes d'un produit"""
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')

            title = soup.select_one('h1[itemprop="name"]').get_text(strip=True) if soup.select_one('h1[itemprop="name"]') else ""
            ref = soup.select_one('.product-reference [itemprop="sku"]')
            reference_produit = ref.get_text(strip=True) if ref else title[:50]

            # Prix
            final_price = float(re.sub(r'[^\d.]', '', soup.select_one('.current-price [itemprop="price"]').get('content', '0'))) \
                if soup.select_one('.current-price [itemprop="price"]') else 0.0
            price_before_discount = 1.0
            discount = soup.select_one('[itemprop="name"] .resume .product-prices .product-discount .regular-price')
            if discount:
                match = re.search(r'[\d,]+', discount.get_text(strip=True).replace(' ', ''))
                if match:
                    price_before_discount = float(match.group().replace(',', '.'))

            # Image principale
            images = [img.get('src') or img.get('data-src') for img in soup.select('.product-images .thumb-container img')]
            main_image_url = urljoin(self.BASE_URL, images[-1]) if images else ""

            # Description
            description = ""
            for sel in ['#product-description-short', '#description']:
                desc_tag = soup.select_one(sel)
                if desc_tag:
                    description = desc_tag.get_text(strip=True)
                    break

            # Caractéristiques
            features = {}
            for li in soup.select('.product-features li'):
                text = li.get_text(strip=True)
                if ':' in text:
                    k, v = text.split(':', 1)
                    features[k.strip()] = v.strip()
                else:
                    features[text] = "Oui"

            brand = features.get('Marque', title.split()[0])
            btu_match = re.search(r'(\d+)\s*BTU', title + " " + description, re.IGNORECASE)
            btu = int(btu_match.group(1)) if btu_match else None
            inverter = bool(re.search(r'Inverter', title + " " + description, re.IGNORECASE))
            cooling_mode = "Chaud & Froid" if 'chaud' in title.lower() and 'froid' in title.lower() else "Froid"

            # Garantie
            warranty_match = re.search(r'(\d+)\s*an[s]?', description, re.IGNORECASE)
            warranty_years = int(warranty_match.group(1)) if warranty_match else None

            # Couleur
            color = features.get('Couleur', 'Non spécifié')

            # Disponibilité
            avail_tag = soup.select_one('#product-availability .label')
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
