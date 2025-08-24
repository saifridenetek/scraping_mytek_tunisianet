import requests
from bs4 import BeautifulSoup
import re
import json
from datetime import datetime
from urllib.parse import urljoin
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MytekScraper:
    BASE_URL = "https://www.mytek.tn"
    SEARCH_URL = "https://www.mytek.tn/electromenager/climatisation/climatiseur.html"

    def __init__(self, delay=2):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})

    def _parse_price(self, text: str) -> float:
        """Convertit un prix '1 099,000 TND' en float."""
        if not text:
            return 0.0
        s = text.strip().replace('\xa0', ' ')
        s = re.sub(r'[^\d.,]', '', s)
        if '.' in s and ',' in s:
            s = s.replace('.', '').replace(',', '.')
        elif ',' in s:
            s = s.replace(',', '.')
        else:
            s = s.replace('.', '')
        try:
            return float(s)
        except:
            return 0.0

    def get_page_products(self, page=1):
        url = f"{self.SEARCH_URL}?p={page}"
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')
            # ✅ Correct selector for Mytek
            links = [urljoin(self.BASE_URL, a['href']) for a in soup.select('.product-item-info a.product-item-link')]
            logger.info(f"Page {page} - {len(links)} produits trouvés (Mytek)")
            return links
        except Exception as e:
            logger.error(f"Erreur page {page}: {e}")
            return []

    @staticmethod
    def extract_brand_from_title(title: str) -> str:
        known_brands = [
            "Samsung", "LG", "Condor", "Cristor", "Whirlpool",
            "Bosch", "Beko", "TCL", "Midea", "Gree", "Hisense", "Fresh"
        ]
        clean_title = title.strip()
        for brand in known_brands:
            if brand.lower() in clean_title.lower():
                return brand
        match = re.match(r"Climatiseur\s+([A-Za-z\s]+?)(?=\s*\d)", clean_title, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return "Inconnu"

    @staticmethod
    def extract_btu_from_title(title: str):
        match = re.search(r'(\d{3,5})\s*BTU', title, re.IGNORECASE)
        return int(match.group(1)) if match else None

    @staticmethod
    def extract_warranty(text: str):
        match = re.search(r'(\d+)\s*an', text, re.IGNORECASE)
        return int(match.group(1)) if match else None

    def extract_product_data(self, url):
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, 'html.parser')

            # Titre
            title_elem = soup.select_one("h1.page-title")
            title = title_elem.get_text(strip=True) if title_elem else ""

            # Prix
            price_span = soup.find("span", {"data-price-type": "finalPrice"})
            if price_span:
                final_price = float(price_span.get("data-price-amount", 0))
            else:
                final_price = 0.0

            # Ancien prix
            old_price_elem = soup.select_one("span.old-price")
            price_before_discount = self._parse_price(old_price_elem.get_text()) if old_price_elem else final_price

            # Référence
            ref_elem = soup.select_one(".product-info-stock-sku [itemprop='sku']")
            reference_produit = ref_elem.get_text(strip=True).replace("Réf:", "").strip() if ref_elem else ""

            # Image
            image_elem = soup.select_one("img#productimg")
            main_image_url = image_elem["src"] if image_elem else ""

            # Description
            desc_elem = soup.select_one("div[itemprop='description']")
            description = desc_elem.get_text(" ", strip=True) if desc_elem else ""

            # Dispo
            dispo_td = soup.find("td", {"data-th": "DISPONIBILITÉ"})
            disponibilite = dispo_td.get_text(strip=True) if dispo_td else "Non spécifié"

            # Couleur
            color_td = soup.find("td", {"data-th": "Couleur"})
            color = color_td.get_text(strip=True) if color_td else "Non spécifié"

            print("Disponibilité:", disponibilite)
            print("Couleur:", color)

            product_data = {
                "url": url,
                "source": "mytek",
                "scraping_date": datetime.now().isoformat(),
                "product_id": None,
                "title": title,
                "reference_produit": reference_produit,
                "final_price": final_price,
                "price_before_discount": price_before_discount,
                "main_image_url": main_image_url,
                "description": description,
                "brand": self.extract_brand_from_title(title),
                "btu": self.extract_btu_from_title(title),
                "cooling_mode": "Froid" if "froid" in title.lower() else "Froid/Chaud",
                "inverter": "inverter" in title.lower(),
                "warranty_years": self.extract_warranty(description),
                "color": color,
                "disponibilite": disponibilite
            }

            logger.info(f"[Mytek] Produit scrapé: {title} - {final_price} TND")
            return product_data

        except Exception as e:
            logger.error(f"Erreur scraping {url}: {e}")
            return None

    def test_product(self, url):
        data = self.extract_product_data(url)
        if data:
            with open('mytek_test_product.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("✅ Données sauvegardées dans 'mytek_test_product.json'")
        return data


if __name__ == "__main__":
    scraper = MytekScraper()
    test_url = "https://www.mytek.tn/climatiseur-fresh-12000-btu-froid-garantie-3-ans.html"
    scraper.test_product(test_url)
