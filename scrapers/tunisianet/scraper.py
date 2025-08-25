import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime
import logging
from ..base_scraper import BaseScraper
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TunisianetScraper(BaseScraper):
    BASE_URL = "https://www.tunisianet.com.tn"
    SEARCH_URL = "https://www.tunisianet.com.tn/457-climatiseur-tunisie-chaud-froid"

    def __init__(self, delay=2):
        super().__init__(delay)
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Mozilla/5.0'})

    def get_page_products(self, page=1):
        url = f"{self.SEARCH_URL}?page={page}&order=product.price.asc"
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')
            # debug this expressin 
            
            links = [
                urljoin(self.BASE_URL, a['href'])
                for a in soup.select('h2[itemprop="name"] a[href]')
            ]
            logger.info(f"Page {page} - {len(links)} produits trouvés")
            return links
        except Exception as e:
            logger.error(f"Erreur page {page}: {e}")
            return []

    def extract_product_data(self, url):
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')

            title = soup.select_one('h1[itemprop="name"]').get_text(strip=True) if soup.select_one('h1[itemprop="name"]') else ""
            ref_elem = soup.select_one('.product-reference [itemprop="sku"]')
            reference_produit = ref_elem.get_text(strip=True) if ref_elem else title[:50]

            # Prix
            price_elem = soup.select_one('.current-price [itemprop="price"]')
            final_price = float(re.sub(r'[^\d.]', '', price_elem.get('content', '0'))) if price_elem else 0.0

            # Ancien prix
            discount_elem = soup.select_one('#main .resume .product-prices .product-discount span.regular-price')
            price_before_discount = self._parse_price(discount_elem.get_text(strip=True)) if discount_elem else final_price

            # Image
            images = [img.get('src') or img.get('data-src') for img in soup.select('.product-images .thumb-container img')]
            main_image_url = urljoin(self.BASE_URL, images[-1]) if images else ""

            # Description
            desc_elem = soup.select_one('div[id^="product-description-short-"].prodes')
            description = desc_elem.get_text(strip=True) if desc_elem else ""

            # Couleur & Disponibilité
            color_tag = soup.select_one("dt.name:-soup-contains('Couleur') + dd.value")
            color = color_tag.get_text(strip=True) if color_tag else "Non spécifié"

            avail_tag = soup.select_one('#stock_availability')
            disponibilite = self.normalize_disponibilite(avail_tag.get_text(strip=True) if avail_tag else "")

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
                "brand": self.extract_brand_from_title(title),
                "btu": self.extract_btu(title, description),
                "cooling_mode": self.normalize_cooling_mode(title),
                "inverter": bool(re.search(r'Inverter', title + " " + description, re.IGNORECASE)),
                "warranty_years": self.extract_warranty(description),
                "color": color,
                "disponibilite": disponibilite
            }

            # logger.info(f"Produit scrapé: {title} - {final_price} TND")
            return product_data
        except Exception as e:
            logger.error(f"Erreur scraping {url}: {e}")
            return None

    def test_product(self, url):
        data = self.extract_product_data(url)
        if data:
            import json
            with open('tunisianet_test_product.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("✅ Données sauvegardées dans 'tunisianet_test_product.json'")
        return data


if __name__ == "__main__":
    scraper = TunisianetScraper()
    test_url = "https://www.tunisianet.com.tn/climatiseur-tunisie-chaud-froid/85474-climatiseur-cristor-by-condor-9000btu-chaud-froid-tropicalise-inverter-t3-cristor-09k-inv.html"
    scraper.test_product(test_url)
