import re
from urllib.parse import urljoin
import time
import random

def clean_price(price_str):
    """Nettoie et convertit un prix string en float"""
    if not price_str:
        return None
    try:
        # Supprimer espaces, DT, etc.
        cleaned = re.sub(r'[^\d,]', '', str(price_str))
        cleaned = cleaned.replace(',', '.')
        return float(cleaned) if cleaned else None
    except ValueError:
        return None

def clean_text(text):
    """Nettoie les textes des espaces superflus"""
    if not text:
        return ""
    return ' '.join(str(text).split()).strip()

def join_url(base, url):
    """Rejoint une URL relative avec la base"""
    if not url:
        return None
    return urljoin(base, url)

def random_delay(min_sec=1, max_sec=3):
    """Délai aléatoire entre les requêtes"""
    time.sleep(random.uniform(min_sec, max_sec))

def extract_number(text):
    """Extrait les nombres d'un texte"""
    if not text:
        return None
    numbers = re.findall(r'\d+', str(text))
    return int(numbers[0]) if numbers else None