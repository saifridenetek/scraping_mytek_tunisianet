# sites/tunisianet.py
import requests, json, argparse, os
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from utils.helpers import (
    clean_price, clean_text, extract_images_from_soup,
    parse_characteristics, find_reference, join_url
)

BASE_URL = "https://www.tunisianet.com.tn/457-climatiseur-tunisie-chaud-froid"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36"
}

session = requests.Session()
session.headers.update(HEADERS)

def get_soup(url, timeout=10):
    r = session.get(url, timeout=timeout)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser"), r.text

def get_product_details(url, debug=False):
    details = {
        "reference": None,
        "description": None,
        "images": [],
        "brand": None,
        "characteristics": {}
    }
    try:
        soup, raw = get_soup(url)
    except Exception as e:
        print(f"Erreur fetching {url}: {e}")
        return details

    base = "{uri.scheme}://{uri.netloc}".format(uri=urlparse(url))

    # DESCRIPTION - essayer plusieurs sélecteurs puis meta
    desc_selectors = [
        "#tab-description", "#description", ".product-description",
        ".description", ".short-description", ".product-detail .description",
        ".product-desc"
    ]
    for sel in desc_selectors:
        el = soup.select_one(sel)
        if el:
            details["description"] = clean_text(el.get_text(separator=" ", strip=True))
            if debug: print(f"[debug] desc matched {sel}")
            break
    if not details["description"]:
        meta = soup.find("meta", {"name": "description"}) or soup.find("meta", property="og:description")
        if meta and meta.get("content"):
            details["description"] = clean_text(meta.get("content"))

    # IMAGES - utilise helpers qui check plusieurs attributs
    imgs = extract_images_from_soup(soup, base_url=base, debug=debug)
    details["images"] = imgs
    # main image priority: selon ta remarque "image prioritaire va etre la derniere image",
    # on garde l'ordre trouvé et considère la dernière comme prioritaire.
    if details["images"]:
        details["main_image_prioritary"] = details["images"][-1]
    else:
        details["main_image_prioritary"] = None

    # MARQUE - plusieurs sélecteurs
    brand_selectors = [".product-manufacturer a", ".brand", ".product-brand", ".manufacturer a"]
    for sel in brand_selectors:
        b = soup.select_one(sel)
        if b:
            details["brand"] = clean_text(b.get_text())
            if debug: print(f"[debug] brand matched {sel}")
            break
    # try meta property
    if not details["brand"]:
        meta_brand = soup.find("meta", {"name": "brand"})
        if meta_brand and meta_brand.get("content"):
            details["brand"] = clean_text(meta_brand["content"])

    # REFERENCE
    details["reference"] = find_reference(soup, debug=debug)

    # CARACTERISTIQUES
    details["characteristics"] = parse_characteristics(soup, debug=debug)

    # Tentative d'extraction ciblée (normaliser certaines clefs)
    # Cherche BTU, Inverter, Type (Chaud/Froid) dans characteristics
    def find_in_char(key_patterns):
        for k,v in details["characteristics"].items():
            for p in key_patterns:
                if p.lower() in k.lower() or p.lower() in v.lower():
                    return k, v
        return None, None

    k_btu, v_btu = find_in_char(["BTU", "Btu", "Puissance", "Puissance frigorifique"])
    k_inverter, v_inverter = find_in_char(["Inverter", "invertor"])
    k_type, v_type = find_in_char(["Chaud", "Froid", "Type", "Mode"])

    details["parsed"] = {
        "BTU": v_btu,
        "Inverter": v_inverter,
        "Type": v_type
    }

    return details

def scrape_tunisianet(page_limit=1, debug=False):
    """
    Scrape la page list (une ou plusieurs pages) et pour chaque produit appelle get_product_details.
    page_limit: nombre de pages de catalogue à parcourir (1 = 1 page)
    """
    results = []
    try:
        soup, _ = get_soup(BASE_URL)
    except Exception as e:
        print("Erreur en recuperant la page list:", e)
        return results

    items = soup.select(".product-miniature, .product-item, .product-list .product")
    if not items:
        # fallback: trouver liens produits dans la page
        items = []
        for a in soup.select("a"):
            href = a.get("href","")
            if "/products/" in href or "/produit/" in href or "/p/" in href:
                items.append(a)

    for item in items:
        if item.name == "a":
            title_elem = item
        else:
            title_elem = item.select_one(".product-title a") or item.select_one("a")
        link = title_elem["href"] if title_elem and title_elem.get("href") else None
        title = clean_text(title_elem.get_text()) if title_elem else "Sans titre"
        price_elem = item.select_one(".price") if hasattr(item, "select_one") else None
        price = clean_price(price_elem.get_text()) if price_elem else None

        details = get_product_details(link, debug=debug) if link else {}
        product = {
            "title": title,
            "link": link,
            "price": price,
            **details
        }
        results.append(product)

    return results

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scraper Tunisianet - debug friendly")
    parser.add_argument("--url", help="URL d'une page produit à déboguer (optionnel)")
    parser.add_argument("--debug", action="store_true", help="Mode debug (prints)")
    args = parser.parse_args()

    if args.url:
        print("Debug fetch:", args.url)
        details = get_product_details(args.url, debug=args.debug)
        print(json.dumps(details, indent=2, ensure_ascii=False))
        # sauver HTML pour inspection
        try:
            soup, raw = get_soup(args.url)
            os.makedirs("debug_html", exist_ok=True)
            fname = os.path.join("debug_html", "product_debug.html")
            with open(fname, "w", encoding="utf-8") as f:
                f.write(raw)
            print("HTML enregistré dans debug_html/product_debug.html")
        except Exception as e:
            print("Impossible d'enregistrer HTML:", e)
    else:
        results = scrape_tunisianet(page_limit=1, debug=args.debug)
        print(json.dumps(results, indent=2, ensure_ascii=False))
