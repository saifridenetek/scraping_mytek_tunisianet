import re
from urllib.parse import urljoin
import time
import random

def clean_price(price_str):
    """Nettoie et convertit un prix string en float"""
    if not price_str:
        return None
    
    if isinstance(price_str, (int, float)):
        return float(price_str)
    
    try:
        # Supprimer espaces, DT, etc. et convertir , en .
        cleaned = re.sub(r'[^\d,]', '', str(price_str))
        cleaned = cleaned.replace(',', '.')
        
        # Gérer les cas comme "1.200.50" -> "1200.50"
        if cleaned.count('.') > 1:
            parts = cleaned.split('.')
            integer_part = ''.join(parts[:-1])
            decimal_part = parts[-1]
            cleaned = f"{integer_part}.{decimal_part}"
        
        return float(cleaned) if cleaned else None
    except ValueError:
        return None

def clean_text(text):
    """Nettoie les textes des espaces superflus"""
    if not text:
        return ""
    
    # Convertir en string et nettoyer
    text_str = str(text).strip()
    text_str = re.sub(r'\s+', ' ', text_str)  # Remplacer multiples espaces
    text_str = re.sub(r'\n+', ' ', text_str)  # Remplacer sauts de ligne
    text_str = text_str.strip()
    
    return text_str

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
    
    # Chercher le premier nombre dans le texte
    numbers = re.findall(r'\d+', str(text))
    return int(numbers[0]) if numbers else None

def extract_currency_amount(text, currency='DT'):
    """Extrait un montant avec devise"""
    if not text:
        return None
    
    patterns = [
        rf'(\d+[\s,]*\d*\.?\d*)\s*{currency}',
        rf'{currency}\s*(\d+[\s,]*\d*\.?\d*)'
    ]
    
    for pattern in patterns:
        matches = re.search(pattern, str(text), re.IGNORECASE)
        if matches:
            amount_str = matches.group(1).replace(' ', '').replace(',', '.')
            try:
                return float(amount_str)
            except ValueError:
                continue
    
    return None