#!/usr/bin/env python3
import argparse
import logging
import sys
from datetime import datetime

from scrapers.tunisianet.scraper import TunisianetScraper
from scrapers.mytek.scraper import MytekScraper
from database.db_manager import DBManager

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
    saved = 0
    seen_urls = set()

    for page in range(1, max_pages + 1):
        links = scraper.get_page_products(page)
        if not links:
            break
        for url in links:
            if url in seen_urls:
                continue
            seen_urls.add(url)
            data = scraper.extract_product_data(url)
            if data:
                db_id = db.save_scraped_product(data)
                if db_id:
                    saved += 1

    logger.info(f"Tunisianet: {saved} produits sauvegardés")
    return saved

def scrape_mytek(db, max_pages=5, use_selenium=True):
    """Scrape les produits de Mytek et les sauvegarde dans la base de données"""
    logger.info("Démarrage du scraping de Mytek")
    # Note: using non-selenium scraper available in project
    scraper = MytekScraper()
    saved = 0
    seen_urls = set()

    for page in range(1, max_pages + 1):
        links = scraper.get_page_products(page)
        if not links:
            break
        for url in links:
            if url in seen_urls:
                continue
            seen_urls.add(url)
            data = scraper.extract_product_data(url)
            if data:
                db_id = db.save_scraped_product(data)
                if db_id:
                    saved += 1

    logger.info(f"Mytek: {saved} produits sauvegardés")
    return saved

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

    # Initialize DBManager
    db = DBManager(
        host='localhost',
        port=55555,
        user='root',
        password='',
        database='climatiseurs_db'
    )

    total_saved = 0
    try:
        if args.site in ['tunisianet', 'all']:
            total_saved += scrape_tunisianet(db, args.pages)

        if args.site in ['mytek', 'all']:
            total_saved += scrape_mytek(db, args.pages, use_selenium=not args.no_selenium)

        logger.info(f"Scraping terminé. Total de {total_saved} produits sauvegardés.")
    except Exception as e:
        logger.error(f"Erreur lors du scraping: {str(e)}")
        return 1
    finally:
        db.close()

    return 0

if __name__ == "__main__":
    sys.exit(main())