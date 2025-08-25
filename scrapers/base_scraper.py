import re
from datetime import datetime


class BaseScraper:
    """Base class with common utilities for price parsing and brand extraction."""
    def __init__(self, delay=2):
        self.delay = delay

    @staticmethod
    def _parse_price(text: str) -> float:
        """Convert a price string to float."""
        if not text:
            return 0.0
        s = text.strip().replace('\xa0', ' ')
        s = re.sub(r'[^\d.,]', '', s)
        if '.' in s and ',' in s:
            s = s.replace('.', '').replace(',', '.')
        elif ',' in s:
            s = s.replace(',', '.')
        else:
            s = s.replace('.', '')
        try:
            return float(s)
        except ValueError:
            return 0.0

    @staticmethod
    def extract_brand_from_title(title: str, known_brands=None) -> str:
        known_brands = known_brands or [
            "Samsung", "LG", "Condor", "Cristor", "Whirlpool",
            "Bosch", "Beko", "TCL", "Midea", "Gree", "Hisense", "Fresh",
            "Biolux","Westpoint","Hyundai","Coala","Sharp","Unionaire","IRIS"
        ]
        for brand in known_brands:
            if brand.lower() in title.lower():
                return brand
        match = re.match(r"Climatiseur\s+([A-Za-z\s]+?)(?=\s*\d)", title, re.IGNORECASE)
        return match.group(1).strip() if match else "Inconnu"

    @staticmethod
    def extract_btu(title: str, description: str = "") -> int | None:
        match = re.search(r'(\d{3,5})\s*BTU', title + " " + description, re.IGNORECASE)
        return int(match.group(1)) if match else None

    @staticmethod
    def extract_warranty(text: str) -> int | None:
        match = re.search(r'(\d+)\s*an', text, re.IGNORECASE)
        return int(match.group(1)) if match else None

    @staticmethod
    def normalize_disponibilite(text: str) -> str:
        text = text.lower() if text else ""
        if "en stock" in text:
            return "En Stock"
        elif "sur commande" in text:
            return "Sur Commande"
        else:
            return "Epuisé"

    @staticmethod
    def normalize_cooling_mode(title: str) -> str:
        title_lower = title.lower()
        if 'chaud' in title_lower and 'froid' in title_lower:
            return "Chaud & Froid"
        return "Froid"
