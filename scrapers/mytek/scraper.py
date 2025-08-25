import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime
import logging
from ..base_scraper import BaseScraper


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MytekScraper(BaseScraper):
    BASE_URL = "https://www.mytek.tn"
    SEARCH_URL = "https://www.mytek.tn/electromenager/climatisation/climatiseur.html"

    def __init__(self, delay=2):
        super().__init__(delay)
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Mozilla/5.0'})

    def get_page_products(self, page=1):
        url = f"{self.SEARCH_URL}?p={page}"
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')
            links = [urljoin(self.BASE_URL, a['href'])
                     for a in soup.select('a.product-item-link')]

            logger.info(f"Page {page} - {len(links)} produits trouvés (Mytek)")
            return links
        except Exception as e:
            logger.error(f"Erreur page {page}: {e}")
            return []

    def extract_product_data(self, url):
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')

            # Title
            title_elem = soup.select_one("h1.page-title")
            title = title_elem.get_text(strip=True) if title_elem else ""

            # Product ID from URL
            path = urlparse(url).path
            product_id = path.rstrip('/').split('/')[-1].replace('.html', '')

            # Price
            price_span = soup.select_one(
                "div.product-info-price div.price-final_price span.price-wrapper[data-price-type='finalPrice'] > span.price"
            )
            if price_span:
                final_price = float(price_span.parent.get("data-price-amount", 0))
            else:
                final_price = 0.0

          # Old price
            old_price_elem = soup.select_one("div.product-info-price span.old-price span.price-wrapper[data-price-type='oldPrice'] > span.price")
            if old_price_elem:
                price_before_discount = self._parse_price(old_price_elem.get_text())
            else:
                price_before_discount = final_price

            # Reference
            ref_elem = soup.select_one(".product-info-stock-sku [itemprop='sku']")
            reference_produit = ref_elem.get_text(strip=True).replace("Réf:", "").strip() if ref_elem else ""

            # Image
            image_elem = soup.select_one("img#productimg")
            main_image_url = image_elem["src"] if image_elem else ""

            # Description
            desc_elem = soup.select_one("div[itemprop='description']")
            description = desc_elem.get_text(" ", strip=True) if desc_elem else ""

            # Attributes
            dispo_td = soup.find("td", {"data-th": "DISPONIBILITÉ"})
            disponibilite = self.normalize_disponibilite(dispo_td.get_text(strip=True) if dispo_td else "")

            color_td = soup.find("td", {"data-th": "Couleur"})
            color = color_td.get_text(strip=True) if color_td else "Non spécifié"

            product_data = {
                "url": url,
                "source": "mytek",
                "scraping_date": datetime.now().isoformat(),
                "product_id": product_id,
                "title": title,
                "reference_produit": reference_produit,
                "final_price": final_price,
                "price_before_discount": price_before_discount,
                "main_image_url": main_image_url,
                "description": description,
                "brand": self.extract_brand_from_title(title),
                "btu": self.extract_btu(title, description),
                "cooling_mode": self.normalize_cooling_mode(title),
                "inverter": "inverter" in title.lower(),
                "warranty_years": self.extract_warranty(description),
                "color": color,
                "disponibilite": disponibilite
            }

            # logger.info(f"[Mytek] Produit scrapé: {title} - {final_price} TND")
            return product_data
        except Exception as e:
            logger.error(f"Erreur scraping {url}: {e}")
            return None

    def test_product(self, url):
        data = self.extract_product_data(url)
        if data:
            import json
            with open('mytek_test_product.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("✅ Données sauvegardées dans 'mytek_test_product.json'")
        return data


if __name__ == "__main__":
    scraper = MytekScraper()
    test_url = "https://www.mytek.tn/climatiseur-fresh-12000-btu-froid-garantie-3-ans.html"
    scraper.test_product(test_url)
