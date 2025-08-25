# main.py
#!/usr/bin/env python3
import argparse
import logging
import sys
import os
from datetime import datetime

from scrapers.tunisianet.scraper import TunisianetScraper
from scrapers.mytek.scraper import MytekScraper
from database.db_manager import DBManager

# Ensure logs folder exists
os.makedirs("logs", exist_ok=True)

# Configure logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f'logs/scraping_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8')
    ]
)
logger = logging.getLogger('main')


def scrape_tunisianet(db, max_pages=5):
    scraper = TunisianetScraper()
    saved = 0
    seen_urls = set()
    logger.info("Démarrage du scraping de Tunisianet")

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


def scrape_mytek(db, max_pages=5):
    scraper = MytekScraper()
    saved = 0
    seen_urls = set()
    logger.info("Démarrage du scraping de Mytek")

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


def run_scraper(site='all', pages=10):
    """Function to run scraping from external scripts (setup_cron.py, APScheduler, etc.)"""
    db = DBManager(
        host='localhost',
        port=55555,
        user='root',
        password='',
        database='climatiseurs_db'
    )
    total_saved = 0
    try:
        if site in ['tunisianet', 'all']:
            total_saved += scrape_tunisianet(db, pages)
        if site in ['mytek', 'all']:
            total_saved += scrape_mytek(db, pages)
        logger.info(f"Scraping terminé. Total de {total_saved} produits sauvegardés.")
    except Exception as e:
        logger.error(f"Erreur lors du scraping: {str(e)}")
    finally:
        db.close()

    return total_saved


def main():
    parser = argparse.ArgumentParser(description='Scraper de climatiseurs pour sites tunisiens')
    parser.add_argument('--site', choices=['tunisianet', 'mytek', 'all'], default='all')
    parser.add_argument('--pages', type=int, default=10)
    args = parser.parse_args()

    run_scraper(site=args.site, pages=args.pages)


if __name__ == "__main__":
    sys.exit(main())
