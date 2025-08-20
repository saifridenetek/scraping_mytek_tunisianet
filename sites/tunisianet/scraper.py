import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from lib.logger import setup_logger
from lib.utils import random_delay, clean_text, clean_price
from .config import BASE_URL, HEADERS, SELECTORS

logger = setup_logger('dev')

class TunisianetScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.base_url = "https://www.tunisianet.com.tn"
    
    def get_product_urls(self):
        """Récupère les URLs des produits"""
        product_urls = []
        
        try:
            logger.info(f"📄 Scraping page principale: {BASE_URL}")
            response = self.session.get(BASE_URL, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Trouver les liens des produits
            product_links = soup.select(SELECTORS['product_links'])
            logger.info(f"🔗 {len(product_links)} liens produits trouvés")
            
            for product in product_links:
                link_elem = product.select_one('a') or product
                href = link_elem.get('href')
                if href:
                    full_url = urljoin(self.base_url, href)
                    product_urls.append(full_url)
            
            return list(set(product_urls))
            
        except Exception as e:
            logger.error(f"❌ Erreur récupération URLs: {e}")
            return []
    
    def scrape_product(self, url):
        """Scrape les détails d'un produit"""
        try:
            logger.debug(f"🔍 Scraping produit: {url}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            product_data = {
                'url': url,
                'title': self._extract_title(soup),
                'price': self._extract_price(soup),
                'images': self._extract_images(soup, url),
                'description': self._extract_description(soup),
                'brand': self._extract_brand(soup),
                'characteristics': self._extract_specs(soup)
            }
            
            return product_data
            
        except Exception as e:
            logger.error(f"❌ Erreur scraping {url}: {e}")
            return None
    
    def _extract_title(self, soup):
        """Extrait le titre"""
        title_elem = soup.select_one(SELECTORS['product_title'])
        return clean_text(title_elem.get_text()) if title_elem else "Titre non disponible"
        
    def _extract_price(self, soup):
        """Extrait le prix avec plusieurs méthodes"""
        # Essayer plusieurs sélecteurs de prix
        price_selectors = [
            '.current-price',
            '.price',
            '.product-price',
            '.regular-price',
            '[itemprop="price"]'
        ]
        
        for selector in price_selectors:
            price_elem = soup.select_one(selector)
            if price_elem:
                price_text = clean_text(price_elem.get_text())
                price = clean_price(price_text)
                if price is not None:
                    return price
        
        # Fallback: chercher dans les meta données
        meta_price = soup.find('meta', {'property': 'product:price:amount'})
        if meta_price and meta_price.get('content'):
            return clean_price(meta_price['content'])
        
        logger.warning(f"❌ Prix non trouvé pour le produit")
        return None
    
    def _extract_images(self, soup, base_url):
        """Extrait les images"""
        images = []
        img_elems = soup.select(SELECTORS['product_images'])
        
        for img in img_elems:
            src = img.get('src') or img.get('data-src') or img.get('data-original')
            if src and 'placeholder' not in src:
                full_url = urljoin(base_url, src)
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
        
        # Essayer différentes méthodes d'extraction
        spec_tables = soup.select(SELECTORS['product_specs'])
        
        for table in spec_tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    key = clean_text(cells[0].get_text()).rstrip(':')
                    value = clean_text(cells[1].get_text())
                    if key:
                        specs[key] = value
        
        return specs
    
    def scrape_all_products(self):
        """Scrape tous les produits"""
        logger.info("🚀 Début du scraping Tunisianet")
        
        urls = self.get_product_urls()
        logger.info(f"✅ {len(urls)} produits trouvés")
        
        products = []
        for i, url in enumerate(urls, 1):
            logger.info(f"📦 Produit {i}/{len(urls)}")
            product_data = self.scrape_product(url)
            if product_data:
                products.append(product_data)
            random_delay(1, 2)
        
        logger.info(f"🎉 Scraping Tunisianet terminé: {len(products)} produits")
        return products

# Fonction d'export pour le main
def scrape_tunisianet():
    scraper = TunisianetScraper()
    return scraper.scrape_all_products()

if __name__ == "__main__":
    # Test du scraper
    scraper = TunisianetScraper()
    test_products = scraper.scrape_all_products()
    print(f"Produits scrapés: {len(test_products)}")