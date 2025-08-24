import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from lib.logger import setup_logger
from lib.utils import random_delay, clean_text, clean_price, extract_currency_amount
import re

logger = setup_logger('dev')

class TunisianetScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"
        })
        self.base_url = "https://www.tunisianet.com.tn"
    
    def get_product_urls(self):
        """Récupère les URLs des produits"""
        product_urls = []
        
        try:
            logger.info(f"📄 Scraping page principale: {self.base_url}")
            response = self.session.get("https://www.tunisianet.com.tn/457-climatiseur-tunisie-chaud-froid", timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Sélecteurs améliorés pour Tunisianet
            product_links = soup.select('.product-title a, .product-miniature a, a.product-name')
            
            if not product_links:
                # Fallback: chercher tous les liens de produits
                all_links = soup.find_all('a', href=True)
                product_links = [link for link in all_links if '/climatiseur' in link['href'].lower() or '/produit' in link['href'].lower()]
            
            logger.info(f"🔗 {len(product_links)} liens produits trouvés")
            
            for link in product_links:
                href = link.get('href')
                if href:
                    full_url = urljoin(self.base_url, href)
                    # Filtrer seulement les URLs de produits
                    if '/climatiseur' in full_url or '/produit' in full_url or '/p/' in full_url:
                        product_urls.append(full_url)
            
            return list(set(product_urls))
            
        except Exception as e:
            logger.error(f"❌ Erreur récupération URLs: {e}")
            return []
    
    def scrape_product(self, url):
        """Scrape les détails d'un produit"""
        try:
            logger.debug(f"🔍 Scraping produit: {url}")
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extraction des prix avec la nouvelle structure
            price_before, final_price = self._extract_prices(soup)
            
            product_data = {
                'url': url,
                'title': self._extract_title(soup),
                'price': {  # Dict avec les deux prix
                    'before_discount': price_before,
                    'final': final_price
                },
                'images': self._extract_images(soup),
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
        title_selectors = [
            'h1.product-title',
            'h1.page-title',
            'h1[itemprop="name"]',
            '.product-name',
            'h1'
        ]
        
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                title = clean_text(title_elem.get_text())
                if title and title != "Tunisianet":
                    return title
        
        return "Titre non disponible"
    
    def _extract_prices(self, soup):
        """Extrait les deux prix (avant remise et final)"""
        # Prix final
        final_price = None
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
                final_price = clean_price(price_text)
                if final_price is not None:
                    break
        
        # Prix avant remise
        price_before = None
        old_price_selectors = [
            '.old-price',
            '.regular-price',
            '.price-before-discount'
        ]
        
        for selector in old_price_selectors:
            old_price_elem = soup.select_one(selector)
            if old_price_elem:
                old_price_text = clean_text(old_price_elem.get_text())
                price_before = clean_price(old_price_text)
                if price_before is not None:
                    break
        
        return price_before, final_price or 0.0
    
    def _extract_images(self, soup):
        """Extrait les images"""
        images = []
        img_selectors = [
            '.product-image img',
            '#thumbs_list img',
            '.product-images img',
            '.image-additional img',
            '[itemprop="image"]'
        ]
        
        for selector in img_selectors:
            img_elems = soup.select(selector)
            for img in img_elems:
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and 'placeholder' not in src and 'default' not in src:
                    if not src.startswith('http'):
                        src = urljoin(self.base_url, src)
                    images.append(src)
        
        return images
    
    def _extract_description(self, soup):
        """Extrait la description"""
        desc_selectors = [
            '#description',
            '.product-description',
            '[itemprop="description"]',
            '.rte',
            '.short-description'
        ]
        
        for selector in desc_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                description = clean_text(desc_elem.get_text())
                if description and len(description) > 10:
                    return description
        
        return ""
    
    def _extract_brand(self, soup):
        """Extrait la marque"""
        brand_selectors = [
            '.manufacturer a',
            '.product-manufacturer',
            '[itemprop="brand"]',
            '.marque'
        ]
        
        for selector in brand_selectors:
            brand_elem = soup.select_one(selector)
            if brand_elem:
                brand = clean_text(brand_elem.get_text())
                if brand and brand != "Marque":
                    return brand
        
        return None
    
    def _extract_specs(self, soup):
        """Extrait les caractéristiques"""
        specs = {}
        
        # Tables de caractéristiques
        tables = soup.select('table.data-sheet, table.table-data-sheet, .product-features, .product-attributes')
        
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 2:
                    key = clean_text(cells[0].get_text()).rstrip(':')
                    value = clean_text(cells[1].get_text())
                    if key and value:
                        specs[key] = value
        
        return specs
    
    def scrape_all_products(self):
        """Scrape tous les produits"""
        logger.info("🚀 Début du scraping Tunisianet")
        
        urls = self.get_product_urls()
        logger.info(f"✅ {len(urls)} produits trouvés")
        
        products = []
        for i, url in enumerate(urls, 1):
            logger.info(f"📦 Produit {i}/{len(urls)}: {url}")
            product_data = self.scrape_product(url)
            if product_data:
                products.append(product_data)
            else:
                logger.warning(f"❌ Produit {i} non scrapé")
            random_delay(2, 4)
        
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