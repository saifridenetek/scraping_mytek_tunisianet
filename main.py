#!/usr/bin/env python3
import argparse
import logging
import sys
from datetime import datetime

from scrapers.tunisianet.scraper import TunisianetScraper
from scrapers.mytek.scraper import MytekScraper
from database.models.product_db import ProductDatabase

# Configuration du logger principal
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f'scraping_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    ]
)

logger = logging.getLogger('main')

def scrape_tunisianet(db, max_pages=5):
    """Scrape les produits de Tunisianet et les sauvegarde dans la base de données"""
    logger.info("Démarrage du scraping de Tunisianet")
    scraper = TunisianetScraper()
    products = scraper.scrape_all_products(max_pages=max_pages)
    
    if products:
        saved_count = db.save_products(products)
        logger.info(f"Tunisianet: {saved_count}/{len(products)} produits sauvegardés")
        return saved_count
    else:
        logger.warning("Aucun produit trouvé sur Tunisianet")
        return 0

def scrape_mytek(db, max_pages=5, use_selenium=True):
    """Scrape les produits de Mytek et les sauvegarde dans la base de données"""
    logger.info("Démarrage du scraping de Mytek")
    
    if use_selenium:
        # Utiliser le scraper Selenium pour contourner les protections anti-scraping
        from scrapers.mytek.selenium_scraper import MytekSeleniumScraper
        scraper = MytekSeleniumScraper(category_url="/electromenager/climatisation/climatiseur.html")
    else:
        # Utiliser le scraper standard (peut ne pas fonctionner si le site a des protections)
        scraper = MytekScraper(category_url="/electromenager/climatisation/climatiseur.html")
    
    products = scraper.scrape_all_products(max_pages=max_pages)
    
    if products:
        saved_count = db.save_products(products)
        logger.info(f"Mytek: {saved_count}/{len(products)} produits sauvegardés")
        return saved_count
    else:
        logger.warning("Aucun produit trouvé sur Mytek")
        return 0

def main():
    parser = argparse.ArgumentParser(description='Scraper de climatiseurs pour sites tunisiens')
    parser.add_argument('--site', choices=['tunisianet', 'mytek', 'all'], default='all',
                        help='Site à scraper (tunisianet, mytek ou all pour les deux)')
    parser.add_argument('--pages', type=int, default=5,
                        help='Nombre maximum de pages à scraper par site')
    parser.add_argument('--host', default='localhost',
                        help='Hôte MySQL')
    parser.add_argument('--port', type=int, default=55555,
                        help='Port MySQL')
    parser.add_argument('--user', default='root',
                        help='Utilisateur MySQL')
    parser.add_argument('--password', default='',
                        help='Mot de passe MySQL')
    parser.add_argument('--database', default='climatiseurs_db',
                        help='Nom de la base de données')
    parser.add_argument('--no-selenium', action='store_true',
                        help='Désactiver l\'utilisation de Selenium pour Mytek')
    
    args = parser.parse_args()
    
    # Initialisation de la base de données
    db = ProductDatabase(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database
    )
    
    if not db.connect():
        logger.error("Impossible de se connecter à la base de données. Arrêt du programme.")
        return 1
    
    total_saved = 0
    
    try:
        # Exécution des scrapers selon les arguments
        if args.site in ['tunisianet', 'all']:
            total_saved += scrape_tunisianet(db, args.pages)
        
        if args.site in ['mytek', 'all']:
            total_saved += scrape_mytek(db, args.pages, use_selenium=not args.no_selenium)
        
        logger.info(f"Scraping terminé. Total de {total_saved} produits sauvegardés.")
        
    except Exception as e:
        logger.error(f"Erreur lors du scraping: {str(e)}")
        return 1
    finally:
        db.disconnect()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())