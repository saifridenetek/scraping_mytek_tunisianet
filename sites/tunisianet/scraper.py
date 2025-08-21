import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from lib.logger import setup_logger
from lib.utils import random_delay, clean_text, clean_price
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
            
            # Nouveaux sélecteurs pour Tunisianet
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
            
            return list(set(product_urls))[:20]  # Limiter pour les tests
            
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
            
            product_data = {
                'url': url,
                'title': self._extract_title(soup),
                'price': self._extract_price(soup),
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
        # Essayer plusieurs sélecteurs de titre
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
    
    def _extract_price(self, soup):
        """Extrait le prix avec plusieurs méthodes"""
        # Essayer plusieurs sélecteurs de prix
        price_selectors = [
            '.current-price',
            '.price',
            '.product-price',
            '.regular-price',
            '[itemprop="price"]',
            '.price-product',
            '.our_price_display'
        ]
        
        for selector in price_selectors:
            price_elem = soup.select_one(selector)
            if price_elem:
                price_text = clean_text(price_elem.get_text())
                price = clean_price(price_text)
                if price is not None:
                    return price
        
        # Fallback: chercher dans les meta données
        meta_selectors = [
            ('meta', {'property': 'product:price:amount'}),
            ('meta', {'itemprop': 'price'}),
            ('meta', {'name': 'twitter:data1'})
        ]
        
        for tag, attrs in meta_selectors:
            meta_elem = soup.find(tag, attrs)
            if meta_elem and meta_elem.get('content'):
                price = clean_price(meta_elem['content'])
                if price is not None:
                    return price
        
        # Dernier recours: chercher le prix dans tout le HTML
        price_pattern = r'(\d+[\s,]*\d+)[\s]*DT|(\d+[\s,]*\d+)[\s]*TND'
        matches = re.findall(price_pattern, soup.text)
        for match in matches:
            for group in match:
                if group:
                    price = clean_price(group)
                    if price is not None and price > 100:  # Prix plausible
                        return price
        
        logger.warning("❌ Prix non trouvé")
        return 0.0
    
    def _extract_images(self, soup):
        """Extrait les images"""
        images = []
        
        # Essayer plusieurs sélecteurs d'images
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
        # Essayer plusieurs sélecteurs de description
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
                if description and len(description) > 10:  # Description valide
                    return description
        
        return ""
    
    def _extract_brand(self, soup):
        """Extrait la marque"""
        # Chercher la marque dans plusieurs endroits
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
        
        # Chercher dans les caractéristiques
        specs = self._extract_specs(soup)
        for key, value in specs.items():
            if 'marque' in key.lower() or 'brand' in key.lower():
                return value
        
        # Deviner la marque depuis le titre
        title = self._extract_title(soup)
        brands = ['GREE', 'TCL', 'Samsung', 'LG', 'Hyundai', 'Biolux', 'SABA', 'COALA', 'IRIS']
        for brand in brands:
            if brand.lower() in title.lower():
                return brand
        
        return None
    
    def _extract_specs(self, soup):
        """Extrait les caractéristiques"""
        specs = {}
        
        # Essayer les tables de caractéristiques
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
        
        # Essayer les listes de caractéristiques
        lists = soup.select('ul.product-features, ul.product-attributes')
        for ul in lists:
            items = ul.find_all('li')
            for item in items:
                text = clean_text(item.get_text())
                if ':' in text:
                    key, value = text.split(':', 1)
                    specs[clean_text(key)] = clean_text(value)
        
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
                # Debug: afficher les données extraites
                logger.debug(f"📋 Données extraites: {product_data['title']} - {product_data['price']} DT")
                products.append(product_data)
            else:
                logger.warning(f"❌ Produit {i} non scrapé")
            random_delay(2, 4)  # Délai plus long pour Tunisianet
        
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
    for product in test_products:
        print(f"📦 {product['title']} - {product['price']} DT")