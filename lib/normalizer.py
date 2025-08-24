import json
import re
from datetime import datetime
from lib.utils import clean_text, clean_price, extract_number

def normalize_product(raw_product, source):
    """Normalise les données d'un produit pour la nouvelle structure DB"""
    # Extraction de l'ID unique du produit depuis l'URL
    product_id = extract_product_id(raw_product.get('url', ''), source)
    
    # Extraction des prix
    price_before, final_price = extract_prices(raw_product, source)
    
    # Extraction des caractéristiques supplémentaires
    specs = raw_product.get('caracteristiques', {}) or raw_product.get('characteristics', {})
    
    normalized = {
        'source': source,
        'product_id': product_id,
        'reference_produit': extract_reference(raw_product, specs),
        'title': clean_text(raw_product.get('title')) or "Titre non disponible",
        'price_before_discount': price_before,
        'final_price': final_price,
        'url': raw_product.get('url') or raw_product.get('link', ''),
        'brand': extract_brand(raw_product, specs),
        'description': clean_text(raw_product.get('description')) or "",
        'btu': extract_btu(specs),
        'inverter': is_inverter(raw_product, specs),
        'type_climatiseur': extract_type(raw_product, specs),
        'cooling_mode': extract_cooling_mode(raw_product, specs),
        'warranty_info': extract_warranty(raw_product, specs),
        'color': extract_color(raw_product, specs),
        'images': raw_product.get('images', []),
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
            if part.isdigit() and len(part) > 3:
                return part
    return f"extracted_{hash(url) % 10000}"

def extract_prices(raw_product, source):
    """Extrait le prix avant remise et le prix final"""
    raw_price = raw_product.get('price')
    
    if isinstance(raw_price, dict):
        # Si le prix est déjà un dictionnaire avec les deux valeurs
        price_before = clean_price(raw_price.get('before_discount'))
        final_price = clean_price(raw_price.get('final')) or clean_price(raw_price.get('price'))
    elif isinstance(raw_price, (int, float)):
        # Si c'est un nombre simple
        price_before = None
        final_price = float(raw_price)
    else:
        # Si c'est une string, essayer d'extraire les deux prix
        price_text = str(raw_price)
        price_before = extract_price_before_discount(price_text)
        final_price = clean_price(price_text) or 0.0
    
    return price_before, final_price

def extract_price_before_discount(price_text):
    """Extrait le prix avant remise d'un texte"""
    if not price_text:
        return None
    
    # Patterns pour détecter les prix barrés/anciens prix
    patterns = [
        r'(\d+[\s,]*\d+)[\s]*DT.*?(\d+[\s,]*\d+)[\s]*DT',  # Deux prix côte à côte
        r'<s>(\d+[\s,]*\d+)</s>',  # Prix barré HTML
        r'~~(\d+[\s,]*\d+)~~',     # Prix barré avec ~~
        r'ancien prix.*?(\d+[\s,]*\d+)',  # "ancien prix XXXX DT"
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, price_text, re.IGNORECASE)
        if matches:
            for match in matches:
                if isinstance(match, tuple):
                    price_str = match[0]  # Premier groupe de capture
                else:
                    price_str = match
                price = clean_price(price_str)
                if price:
                    return price
    
    return None

def extract_reference(raw_product, specs):
    """Extrait la référence du produit"""
    # Chercher dans les caractéristiques
    for key, value in specs.items():
        if any(term in key.lower() for term in ['référence', 'reference', 'ref', 'modèle', 'model']):
            return clean_text(value)
    
    # Chercher dans le titre ou l'URL
    title = raw_product.get('title', '').lower()
    url = raw_product.get('url', '').lower()
    
    # Patterns pour trouver des références
    patterns = [r'[A-Z]{2,}-\d+', r'[A-Z]{2,}\d+', r'\d{4,}[A-Z]*']
    
    for pattern in patterns:
        matches = re.findall(pattern, title + ' ' + url)
        if matches:
            return matches[0]
    
    return None

def extract_brand(raw_product, specs):
    """Extrait la marque"""
    # D'abord chercher dans les caractéristiques
    for key, value in specs.items():
        if any(term in key.lower() for term in ['marque', 'brand', 'fabricant']):
            return clean_text(value)
    
    # Chercher dans le titre
    title = raw_product.get('title', '').lower()
    brands = ['gree', 'tcl', 'samsung', 'lg', 'hyundai', 'biolux', 'saba', 'coala', 'iris', 
              'westpoint', 'bosch', 'condor', 'maxwell', 'newstar', 'fresh']
    
    for brand in brands:
        if brand in title:
            return brand.upper()
    
    return None

def extract_btu(specs):
    """Extrait les BTU des caractéristiques"""
    for key, value in specs.items():
        if 'btu' in key.lower():
            return extract_number(value)
    return None

def is_inverter(raw_product, specs):
    """Détecte si c'est un climatiseur inverter"""
    title = raw_product.get('title', '').lower()
    description = raw_product.get('description', '').lower()
    
    # Vérifier dans le titre et la description
    search_text = f"{title} {description}".lower()
    if 'inverter' in search_text:
        return True
    
    # Vérifier dans les caractéristiques
    for key, value in specs.items():
        if 'inverter' in key.lower() or 'inverter' in value.lower():
            return True
    
    return False

def extract_type(raw_product, specs):
    """Détecte le type de climatiseur"""
    title = raw_product.get('title', '').lower()
    
    type_mapping = {
        'split': ['split', 'mur', 'mural'],
        'mobile': ['mobile', 'portable', 'sur roulettes'],
        'window': ['window', 'fenêtre'],
        'cassette': ['cassette', 'plafond'],
        'multi-split': ['multi', 'multi-split']
    }
    
    for type_name, keywords in type_mapping.items():
        for keyword in keywords:
            if keyword in title:
                return type_name
    
    return 'autre'

def extract_cooling_mode(raw_product, specs):
    """Extrait le mode de refroidissement"""
    title = raw_product.get('title', '').lower()
    description = raw_product.get('description', '').lower()
    
    search_text = f"{title} {description}".lower()
    
    if 'chaud' in search_text and 'froid' in search_text:
        return 'Chaud & Froid'
    elif 'chaud' in search_text:
        return 'Chaud & Froid'  # Par défaut si chauffage est mentionné
    else:
        return 'Froid'

def extract_warranty(raw_product, specs):
    """Extrait les informations de garantie"""
    title = raw_product.get('title', '').lower()
    description = raw_product.get('description', '').lower()
    
    search_text = f"{title} {description}".lower()
    
    # Chercher des patterns de garantie
    patterns = [
        r'garantie.*?(\d+)\s*ans',
        r'(\d+)\s*ans.*?garantie',
        r'warranty.*?(\d+)\s*years',
        r'(\d+)\s*years.*?warranty'
    ]
    
    for pattern in patterns:
        matches = re.search(pattern, search_text, re.IGNORECASE)
        if matches:
            years = matches.group(1)
            return f"Garantie {years} ans"
    
    return None

def extract_color(raw_product, specs):
    """Extrait la couleur du produit"""
    title = raw_product.get('title', '').lower()
    
    colors = ['blanc', 'noir', 'gris', 'argent', 'bleu', 'rouge', 'argenté', 'graphite']
    
    for color in colors:
        if color in title:
            return color.capitalize()
    
    return None