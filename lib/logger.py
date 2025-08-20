import logging
import sys
from pathlib import Path
import os

def setup_logger(env='dev'):
    """Configure le système de logging"""
    logger = logging.getLogger('climatiseur_scraper')
    
    # Reset handlers if any
    if logger.hasHandlers():
        logger.handlers.clear()
    
    if env == 'prod':
        logger.setLevel(logging.INFO)
        # Créer le dossier logs s'il n'existe pas
        log_dir = Path(__file__).parent.parent / 'logs'
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / 'scraping.log'
        handlers = [
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    else:  # dev/debug
        logger.setLevel(logging.DEBUG)
        handlers = [logging.StreamHandler(sys.stdout)]
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    for handler in handlers:
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger

# Exemple d'utilisation
if __name__ == "__main__":
    logger = setup_logger('dev')
    logger.info("Logger configuré avec succès!")
    logger.debug("Message de debug")