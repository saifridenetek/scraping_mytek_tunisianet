import json
import re
from datetime import datetime
from lib.utils import clean_text, clean_price, extract_number

def normalize_product(raw_product, source):
    """Normalise les données d'un produit"""
    # Extraction de l'ID unique du produit depuis l'URL
    product_id = extract_product_id(raw_product.get('url', ''), source)
    
    # Gestion du prix - valeur par défaut si None
    raw_price = raw_product.get('price')
    if raw_price is None:
        price = 0.0  # Valeur par défaut
    else:
        price = clean_price(raw_price)
        if price is None:  # Si clean_price retourne None
            price = 0.0
    
    normalized = {
        'source': source,
        'product_id': product_id,
        'title': clean_text(raw_product.get('title')) or "Titre non disponible",
        'price': price,  # ← Utilisation du prix corrigé
        'url': raw_product.get('url') or raw_product.get('link', ''),
        'image': get_main_image(raw_product),
        'brand': clean_text(raw_product.get('brand')),
        'description': clean_text(raw_product.get('description')) or "",
        'btu': extract_btu(raw_product),
        'inverter': is_inverter(raw_product),
        'type_climatiseur': extract_type(raw_product),
        'raw_specs': json.dumps(raw_product.get('caracteristiques', {}) 
                               or raw_product.get('characteristics', {})),
        'scraping_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    return normalized

def extract_product_id(url, source):
    """Extrait un ID unique depuis l'URL"""
    if not url:
        return f"unknown_{datetime.now().timestamp()}"
    
    if 'mytek' in source.lower():
        # Ex: https://www.mytek.tn/climatiseur-split-12000-btu.html
        return url.split('/')[-1].split('.')[0]
    elif 'tunisianet' in source.lower():
        # Ex: https://www.tunisianet.com.tn/12345-climatiseur.html
        parts = url.split('/')
        for part in parts:
            if part.isdigit():
                return part
    return f"extracted_{hash(url) % 10000}"

def get_main_image(product):
    """Récupère l'image principale"""
    images = product.get('images', [])
    return images[-1] if images else None

def extract_btu(product):
    """Extrait les BTU des caractéristiques"""
    specs = product.get('caracteristiques', {}) or product.get('characteristics', {})
    for key, value in specs.items():
        if 'btu' in key.lower():
            return extract_number(value)
    return None

def is_inverter(product):
    """Détecte si c'est un climatiseur inverter"""
    specs = product.get('caracteristiques', {}) or product.get('characteristics', {})
    title = product.get('title', '').lower()
    description = product.get('description', '').lower()
    
    search_text = f"{title} {description} {json.dumps(specs)}".lower()
    return 'inverter' in search_text

def extract_type(product):
    """Détecte le type de climatiseur"""
    title = product.get('title', '').lower()
    if 'split' in title:
        return 'split'
    elif 'mobile' in title or 'portable' in title:
        return 'mobile'
    elif 'fixe' in title or 'mur' in title:
        return 'mur'
    return 'autre'