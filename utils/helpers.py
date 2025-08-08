from bs4 import BeautifulSoup

def clean_price(price_str):
    """
    Nettoie le prix récupéré en enlevant les espaces, 'DT', etc.
    et le convertit en float.
    """
    if not price_str:
        return None
    price_str = price_str.replace("\xa0", "").replace("DT", "").replace(",", ".").strip()
    try:
        return float(price_str)
    except ValueError:
        return None

def clean_text(text):
    """
    Supprime les espaces et caractères inutiles autour d'un texte.
    """
    if not text:
        return ""
    return " ".join(text.split())
