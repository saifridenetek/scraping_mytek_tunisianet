import requests
from bs4 import BeautifulSoup
import time
from urllib.parse import urljoin
from lib.logger import setup_logger
from lib.utils import random_delay, clean_text, clean_price, extract_currency_amount
from .config import BASE_URL, HEADERS, SELECTORS

logger = setup_logger('dev')

class MytekScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.base_url = "https://www.mytek.tn"
    
    def get_product_urls(self):
        """Récupère toutes les URLs des produits"""
        product_urls = []
        page = 1
        
        while True:
            url = f"{BASE_URL}?p={page}" if page > 1 else BASE_URL
            logger.info(f"📄 Scraping page {page}: {url}")
            
            try:
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Trouver les liens des produits
                product_links = soup.select(SELECTORS['product_links'])
                if not product_links:
                    logger.warning("Aucun produit trouvé sur la page")
                    break
                
                for link in product_links:
                    href = link.get('href')
                    if href:
                        full_url = urljoin(self.base_url, href)
                        product_urls.append(full_url)
                
                # Vérifier s'il y a une page suivante
                next_button = soup.find('a', {'title': 'Suivant'}) or soup.find('li', class_='next')
                if not next_button:
                    break
                
                page += 1
                random_delay(2, 4)
                
            except Exception as e:
                logger.error(f"Erreur page {page}: {e}")
                break
        
        return list(set(product_urls))  # Remove duplicates
    
    def scrape_product(self, url):
        """Scrape les détails d'un produit spécifique"""
        try:
            logger.debug(f"🔍 Scraping produit: {url}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extraction des données avec la nouvelle structure
            product_data = {
                'url': url,
                'title': self._extract_title(soup),
                'price': self._extract_prices(soup),  # Maintenant un dict avec les deux prix
                'images': self._extract_images(soup),
                'description': self._extract_description(soup),
                'brand': self._extract_brand(soup),
                'caracteristiques': self._extract_specs(soup)
            }
            
            return product_data
            
        except Exception as e:
            logger.error(f"❌ Erreur scraping {url}: {e}")
            return None
    
    def _extract_title(self, soup):
        """Extrait le titre du produit"""
        title_elem = soup.select_one(SELECTORS['product_title'])
        return clean_text(title_elem.get_text()) if title_elem else "Titre non disponible"
    
    def _extract_prices(self, soup):
        """Extrait les deux prix (avant remise et final)"""
        price_data = {}
        
        # Prix final
        final_price_elem = soup.select_one(SELECTORS['product_price'])
        if final_price_elem:
            price_data['final'] = clean_text(final_price_elem.get_text())
        
        # Prix avant remise (prix barré)
        old_price_elem = soup.select_one('.old-price, .price-before')
        if old_price_elem:
            price_data['before_discount'] = clean_text(old_price_elem.get_text())
        else:
            price_data['before_discount'] = None
        
        return price_data
    
    def _extract_images(self, soup):
        """Extrait les images"""
        images = []
        img_elems = soup.select(SELECTORS['product_images'])
        
        for img in img_elems:
            src = img.get('src') or img.get('data-src')
            if src and 'placeholder' not in src:
                full_url = urljoin(self.base_url, src)
                images.append(full_url)
        
        return images
    
    def _extract_description(self, soup):
        """Extrait la description"""
        desc_elem = soup.select_one(SELECTORS['product_description'])
        return clean_text(desc_elem.get_text()) if desc_elem else ""
    
    def _extract_brand(self, soup):
        """Extrait la marque"""
        brand_elem = soup.select_one(SELECTORS['product_brand'])
        return clean_text(brand_elem.get_text()) if brand_elem else None
    
    def _extract_specs(self, soup):
        """Extrait les caractéristiques"""
        specs = {}
        rows = soup.select(SELECTORS['product_specs'])
        
        for row in rows:
            th = row.find('th')
            td = row.find('td')
            if th and td:
                key = clean_text(th.get_text())
                value = clean_text(td.get_text())
                specs[key] = value
        
        return specs
    
    def scrape_all_products(self):
        """Scrape tous les produits"""
        logger.info("🚀 Début du scraping Mytek")
        
        urls = self.get_product_urls()
        logger.info(f"✅ {len(urls)} produits trouvés")
        
        products = []
        for i, url in enumerate(urls, 1):
            logger.info(f"📦 Produit {i}/{len(urls)}")
            product_data = self.scrape_product(url)
            if product_data:
                products.append(product_data)
            random_delay(1, 2)
        
        logger.info(f"🎉 Scraping Mytek terminé: {len(products)} produits")
        return products

# Fonction d'export pour le main
def scrape_mytek():
    scraper = MytekScraper()
    return scraper.scrape_all_products()

if __name__ == "__main__":
    # Test du scraper
    scraper = MytekScraper()
    test_products = scraper.scrape_all_products()
    print(f"Produits scrapés: {len(test_products)}")