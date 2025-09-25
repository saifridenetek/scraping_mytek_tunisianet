import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime
import logging
from ..base_scraper import BaseScraper

# Selenium imports for price extraction
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MytekScraper(BaseScraper):
    BASE_URL = "https://www.mytek.tn"
    SEARCH_URL = "https://www.mytek.tn/electromenager/climatisation/climatiseur.html"

    def __init__(self, delay=2):
        super().__init__(delay)
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Mozilla/5.0'})
        
        # Setup Selenium driver for price extraction (lazy initialization)
        self.driver = None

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

            # Price - Use Selenium for dynamic price extraction
            final_price = self.extract_price_with_selenium(url)
            if final_price == 0.0:
                logger.warning(f"Prix non trouvé pour {url}")
                return None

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

    def setup_selenium_driver(self):
        """Setup Chrome WebDriver for price extraction (lazy initialization)"""
        if self.driver is None:
            try:
                chrome_options = Options()
                chrome_options.add_argument('--headless')
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                chrome_options.add_argument('--disable-gpu')
                chrome_options.add_argument('--window-size=1920,1080')
                chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
                
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
                logger.info("✅ Chrome WebDriver initialized for price extraction")
            except Exception as e:
                logger.error(f"❌ Failed to initialize WebDriver: {e}")
                raise

    def extract_price_with_selenium(self, url):
        """Extract price using Selenium to handle dynamic content"""
        try:
            # Setup driver if not already done
            self.setup_selenium_driver()
            
            # Load page with Selenium
            self.driver.get(url)
            
            # Wait for price elements to load
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.product-info-price"))
                )
                time.sleep(2)  # Additional wait for JS to populate prices
            except Exception as e:
                logger.warning(f"Prix non chargé dans les 10 secondes pour {url}: {e}")

            # Get page source after JavaScript execution
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Multiple strategies to extract price
            # Strategy 1: Look for populated price spans
            price_spans = soup.select("div.product-info-price span.price")
            for span in price_spans:
                text = span.get_text(strip=True)
                if text and any(char.isdigit() for char in text):
                    try:
                        price = self._parse_price(text)
                        if price > 0:
                            return price
                    except:
                        continue

            # Strategy 2: Check if there's a visible price element with Selenium
            try:
                price_elements = self.driver.find_elements(By.CSS_SELECTOR, "span.price")
                for elem in price_elements:
                    if elem.is_displayed() and elem.text.strip():
                        text = elem.text.strip()
                        if any(char.isdigit() for char in text):
                            try:
                                price = self._parse_price(text)
                                if price > 0:
                                    return price
                            except:
                                continue
            except Exception as e:
                logger.warning(f"Erreur Strategy 2: {e}")

            return 0.0
            
        except Exception as e:
            logger.error(f"Erreur extraction prix Selenium pour {url}: {e}")
            return 0.0

    def close_driver(self):
        """Clean up Selenium resources"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("✅ WebDriver closed")

    def __del__(self):
        """Ensure driver is closed on object destruction"""
        self.close_driver()

    def test_product(self, url):
        data = self.extract_product_data(url)
        if data:
            import json
            with open('mytek_test_product.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("✅ Données sauvegardées dans 'mytek_test_product.json'")
        self.close_driver()  # Clean up after test
        return data


if __name__ == "__main__":
    scraper = MytekScraper()
    test_url = "https://www.mytek.tn/climatiseur-fresh-12000-btu-froid-garantie-3-ans.html"
    scraper.test_product(test_url)
