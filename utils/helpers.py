# utils/helpers.py
import re
from urllib.parse import urljoin

def clean_price(price_str):
    if not price_str:
        return None
    s = price_str.replace("\xa0", " ").replace("DT", "").replace(",", ".").strip()
    s = re.sub(r"[^\d\.]", "", s)  # keep digits and dot
    try:
        return float(s) if s else None
    except ValueError:
        return None

def clean_text(text):
    if not text:
        return ""
    return " ".join(text.split()).strip()

def join_url(base, url):
    if not url:
        return None
    return urljoin(base, url)

def extract_images_from_soup(soup, base_url=None, debug=False):
    """
    Tente plusieurs sélecteurs et attributs pour récupérer toutes les URLs d'images.
    Retourne une liste (ordre trouvé). Si base_url fourni, fait urljoin.
    """
    candidates = []
    selectors = [
        ".product-images img",
        ".product-thumbs img",
        "#thumbs_list img",
        ".thumbs img",
        ".images img",
        ".product-gallery img",
        ".product-cover img",
        "ul#thumbs_list img",
        ".image-additional img",
        ".product-image img",
    ]
    attrs = ("data-full-size-image-url", "data-large_image", "data-full",
             "data-zoom-image", "data-src", "data-original", "data-image",
             "data-srcset", "srcset", "src")

    for sel in selectors:
        for img in soup.select(sel):
            for a in attrs:
                val = img.get(a)
                if val:
                    # srcset/data-srcset -> take the last candidate (highest res)
                    if a in ("srcset", "data-srcset") and "," in val:
                        parts = [p.strip() for p in val.split(",") if p.strip()]
                        last = parts[-1].split()[0]
                        candidates.append(last)
                    else:
                        candidates.append(val)
                    break

    # fallback meta og:image
    if not candidates:
        meta = soup.find("meta", property="og:image") or soup.find("link", rel="image_src")
        if meta:
            candidates.append(meta.get("content") or meta.get("href"))

    # normalize (join relative URLs) and dedupe while preserving order
    seen = set()
    images = []
    for u in candidates:
        if not u:
            continue
        if base_url:
            u = urljoin(base_url, u)
        if u not in seen:
            seen.add(u)
            images.append(u)

    if debug:
        print(f"[debug] images found: {len(images)}")
    return images

def parse_characteristics(soup, debug=False):
    """
    Tente d'extraire une map key->value depuis tables, dl/dt/dd, ou liste <li>.
    """
    char = {}

    table_selectors = [
        ".product-features", ".product-attributes", ".technical-specs",
        ".product-specs", ".data-sheet", ".product-params", ".specs"
    ]
    for sel in table_selectors:
        tbl = soup.select_one(sel)
        if tbl:
            for row in tbl.select("tr"):
                cols = row.find_all(["td", "th"])
                if len(cols) >= 2:
                    k = clean_text(cols[0].get_text())
                    v = clean_text(cols[1].get_text())
                    if k:
                        char[k] = v
            if char:
                if debug: print(f"[debug] parsed characteristics from {sel}")
                return char

    # try generic tables
    for tbl in soup.select("table"):
        rows = tbl.select("tr")
        for row in rows:
            cols = row.find_all(["td", "th"])
            if len(cols) >= 2:
                k = clean_text(cols[0].get_text())
                v = clean_text(cols[1].get_text())
                if k:
                    char[k] = v
        if char:
            if debug: print("[debug] parsed characteristics from generic table")
            return char

    # try dl dt/dd
    for dl in soup.select("dl"):
        dts = dl.find_all("dt")
        dds = dl.find_all("dd")
        if len(dts) == len(dds) and dts:
            for k_el, v_el in zip(dts, dds):
                k = clean_text(k_el.get_text())
                v = clean_text(v_el.get_text())
                if k:
                    char[k] = v
            if char:
                if debug: print("[debug] parsed characteristics from dl")
                return char

    # try UL list items "key: value"
    for ul in soup.select("ul"):
        for li in ul.find_all("li"):
            txt = li.get_text(separator="|").strip()
            if ":" in txt or "|" in txt:
                parts = re.split(r"[:|]", txt, maxsplit=1)
                if len(parts) == 2:
                    k = clean_text(parts[0])
                    v = clean_text(parts[1])
                    if k:
                        char[k] = v
        if char:
            if debug: print("[debug] parsed characteristics from ul/li")
            return char

    if debug:
        print("[debug] no characteristics found")
    return char

def find_reference(soup, debug=False):
    """
    Cherche des occurrences de 'Référence', 'Réf', 'SKU', 'Code produit' et essaye d'extraire la valeur.
    """
    ref_elem = soup.select_one(".product-reference span")
    if ref_elem:
        return clean_text(ref_elem.get_text())
    if debug:
        print("[debug] reference not found")
    return None
