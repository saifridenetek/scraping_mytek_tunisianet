#!/usr/bin/env python3
import argparse
import logging
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from main import run_scraper  

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

def schedule_scraper(hour: int, minute: int, site: str = "all", pages: int = 10):
    """
    Schedule the scraper daily at specified hour and minute.
    """
    scheduler = BlockingScheduler()

    def job():
        logger.info(f"Starting scraper job for site={site}, pages={pages}")
        run_scraper(site=site, pages=pages)
        logger.info("Scraper job finished.")

    scheduler.add_job(job, 'cron', hour=hour, minute=minute)
    logger.info(f"Scheduler configured to run daily at {hour:02d}:{minute:02d}")
    scheduler.start()


def main():
    parser = argparse.ArgumentParser(description="Schedule the climatiseur scraper daily")
    parser.add_argument('--hour', type=int, default=0, help='Hour of execution (0-23)')
    parser.add_argument('--minute', type=int, default=0, help='Minute of execution (0-59)')
    parser.add_argument('--site', type=str, default='all', help='Site to scrape (mytek, tunisianet, all)')
    parser.add_argument('--pages', type=int, default=10, help='Number of pages to scrape per site')
    
    args = parser.parse_args()

    # Validate hour and minute
    if not (0 <= args.hour <= 23):
        logger.error("Hour must be between 0 and 23")
        return 1
    if not (0 <= args.minute <= 59):
        logger.error("Minute must be between 0 and 59")
        return 1

    schedule_scraper(args.hour, args.minute, args.site, args.pages)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
