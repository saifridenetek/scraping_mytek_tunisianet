import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime
import logging
import sys
import os

# Add parent directories to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
root_dir = os.path.dirname(parent_dir)
sys.path.extend([parent_dir, root_dir])

from base_scraper import BaseScraper

# Selenium imports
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


class MytekSeleniumScraper(BaseScraper):
    BASE_URL = "https://www.mytek.tn"
    SEARCH_URL = "https://www.mytek.tn/electromenager/climatisation/climatiseur.html"

    def __init__(self, delay=2, headless=True):
        super().__init__(delay)
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Mozilla/5.0'})
        
        # Setup Selenium
        self.driver = None
        self.headless = headless
        self.setup_driver()

    def setup_driver(self):
        """Setup Chrome WebDriver with optimized options"""
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("✅ Chrome WebDriver initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize WebDriver: {e}")
            raise

    def get_page_products(self, page=1):
        """Get product URLs from a specific page using requests (faster)"""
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
        """Extract product data using Selenium for price extraction"""
        try:
            # Use Selenium to load the page and wait for prices
            self.driver.get(url)
            
            # Wait for the price elements to load
            try:
                # Wait up to 10 seconds for price elements to be present
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.product-info-price"))
                )
                # Additional wait for JavaScript to populate prices
                time.sleep(2)
            except Exception as e:
                logger.warning(f"Prix non chargé dans les 10 secondes pour {url}: {e}")

            # Get page source after JavaScript execution
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            # Title
            title_elem = soup.select_one("h1.page-title")
            title = title_elem.get_text(strip=True) if title_elem else ""

            # Product ID from URL
            path = urlparse(url).path
            product_id = path.rstrip('/').split('/')[-1].replace('.html', '')

            # Extract price using multiple strategies
            final_price = self.extract_price_selenium(soup)
            
            if final_price == 0.0:
                logger.warning(f"Prix non trouvé pour {url}")
                return None

            # Old price
            old_price_elem = soup.select_one("div.product-info-price span.old-price span.price")
            if old_price_elem:
                old_price_text = old_price_elem.get_text(strip=True)
                price_before_discount = self._parse_price(old_price_text) if old_price_text else final_price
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

            logger.info(f"[Mytek] Produit scrapé: {title} - {final_price} TND")
            return product_data
            
        except Exception as e:
            logger.error(f"Erreur scraping {url}: {e}")
            return None

    def extract_price_selenium(self, soup):
        """Multiple strategies to extract price from Selenium-loaded page"""
        
        # Strategy 1: Look for populated price spans
        price_spans = soup.select("div.product-info-price span.price")
        for span in price_spans:
            text = span.get_text(strip=True)
            if text and any(char.isdigit() for char in text):
                try:
                    price = self._parse_price(text)
                    if price > 0:
                        logger.info(f"Prix trouvé (Strategy 1): {price}")
                        return price
                except:
                    continue

        # Strategy 2: Look in special-price class
        special_price = soup.select_one("span.special-price span.price")
        if special_price:
            text = special_price.get_text(strip=True)
            if text and any(char.isdigit() for char in text):
                try:
                    price = self._parse_price(text)
                    if price > 0:
                        logger.info(f"Prix trouvé (Strategy 2): {price}")
                        return price
                except:
                    pass

        # Strategy 3: Check if there's a visible price element with Selenium
        try:
            price_elements = self.driver.find_elements(By.CSS_SELECTOR, "span.price")
            for elem in price_elements:
                if elem.is_displayed() and elem.text.strip():
                    text = elem.text.strip()
                    if any(char.isdigit() for char in text):
                        try:
                            price = self._parse_price(text)
                            if price > 0:
                                logger.info(f"Prix trouvé (Strategy 3): {price}")
                                return price
                        except:
                            continue
        except Exception as e:
            logger.warning(f"Erreur Strategy 3: {e}")

        logger.warning("Aucun prix trouvé avec toutes les stratégies")
        return 0.0

    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
            logger.info("✅ WebDriver closed")

    def __del__(self):
        """Ensure driver is closed on object destruction"""
        self.close()

    def test_product(self, url):
        data = self.extract_product_data(url)
        if data:
            import json
            with open('mytek_selenium_test_product.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("✅ Données sauvegardées dans 'mytek_selenium_test_product.json'")
        self.close()
        return data


if __name__ == "__main__":
    scraper = MytekSeleniumScraper(headless=False)  # Set to False to see the browser
    try:
        # Get a product URL to test
        products = scraper.get_page_products(1)
        if products:
            test_url = products[0]
            logger.info(f"Testing with URL: {test_url}")
            scraper.test_product(test_url)
        else:
            logger.error("No products found to test")
    finally:
        scraper.close()
