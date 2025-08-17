import requests
from bs4 import BeautifulSoup
import time
import json

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.mytek.tn/',
}

def get_climatiseur_urls(base_url):
    """Récupère toutes les URLs des climatiseurs Mytek"""
    product_urls = []
    page = 1
    
    while True:
        url = f"{base_url}?p={page}" if page > 1 else base_url
        print(f"Scraping page {page}: {url}")
        
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        products = soup.find_all('a', class_='product-item-link')
        if not products:
            break
        
        for product in products:
            if 'href' in product.attrs:
                product_urls.append(product['href'])
        
        # Vérifie si une page suivante existe
        next_page = soup.find('a', class_='next') or soup.find('li', class_='pages-item-next')
        if not next_page:
            break
        
        page += 1
        time.sleep(2)
    
    return list(set(product_urls))  # supprime doublons


def scrap_product(url):
    """Récupère les détails d’un climatiseur donné"""
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # ---- Titre
        title = soup.find('h1', class_='page-title').get_text(strip=True) if soup.find('h1', class_='page-title') else None

        # ---- Prix
        price = None
        price_tag = soup.find('span', class_='price')
        if price_tag:
            price = price_tag.get_text(strip=True)

        # ---- Images (toutes les vignettes dans le carrousel produit)
        images = []
        img_tags = soup.select("div.product.media img")
        for img in img_tags:
            src = img.get("src")
            if src and "placeholder" not in src:
                images.append(src)
        # on met l’image principale à la fin comme demandé
        if images:
            images = images[1:] + [images[0]]

        # ---- Description
        description = None
        desc_tag = soup.find("div", {"id": "description"})
        if desc_tag:
            description = desc_tag.get_text(strip=True)

        # ---- Marque
        brand = None
        brand_tag = soup.find("td", {"data-th": "Marque"})
        if brand_tag:
            brand = brand_tag.get_text(strip=True)

        # ---- Caractéristiques
        caracteristiques = {}
        rows = soup.select("table.data.table.additional-attributes tr")
        for row in rows:
            th = row.find("th")
            td = row.find("td")
            if th and td:
                key = th.get_text(strip=True)
                val = td.get_text(strip=True)
                caracteristiques[key] = val

        return {
            "title": title,
            "price": price,
            "url": url,
            "images": images,
            "description": description,
            "brand": brand,
            "caracteristiques": caracteristiques,
        }

    except Exception as e:
        print(f"❌ Error scraping {url}: {e}")
        return None


if __name__ == "__main__":
    base_url = "https://www.mytek.tn/electromenager/climatisation/climatiseur.html"
    urls = get_climatiseur_urls(base_url)
    print(f"\n✅ Found {len(urls)} product URLs")

    results = []
    for i, url in enumerate(urls, 1):
        print(f"🔎 Scraping product {i}/{len(urls)}: {url}")
        data = scrap_product(url)
        if data:
            results.append(data)
        time.sleep(2)

    # Sauvegarde JSON
    with open("mytek_climatiseurs.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print("\n✅ Scraping terminé. Résultats sauvegardés dans mytek_climatiseurs.json")
