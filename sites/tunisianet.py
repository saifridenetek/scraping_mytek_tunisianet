import requests
from bs4 import BeautifulSoup
from utils.helpers import clean_price, clean_text

# URL d'exemple pour les climatiseurs
BASE_URL = "https://www.tunisianet.com.tn/457-climatiseur-tunisie-chaud-froid"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36"
}

def scrape_tunisianet():
    products = []
    try:
        response = requests.get(BASE_URL, headers=HEADERS, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Erreur lors de la récupération de la page: {e}")
        return products

    soup = BeautifulSoup(response.text, "html.parser")
    
    # Les produits sont dans la classe .product-miniature
    items = soup.select(".product-miniature")
    
    for item in items:
        title_elem = item.select_one(".product-title a")
        price_elem = item.select_one(".price")
        img_elem = item.select_one(".product-thumbnail img")

        title = clean_text(title_elem.text) if title_elem else "Sans titre"
        price = clean_price(price_elem.text) if price_elem else None
        link = title_elem["href"] if title_elem else None
        image = img_elem["data-full-size-image-url"] if img_elem else None

        product = {
            "title": title,
            "price": price,
            "link": link,
            "image": image,
            "description": None  # Description détaillée à voir plus tard
        }
        products.append(product)
    
    return products

if __name__ == "__main__":
    results = scrape_tunisianet()
    for idx, prod in enumerate(results, start=1):
        print(f"{idx}. {prod['title']} - {prod['price']} DT")
        print(f"   Lien: {prod['link']}")
        print(f"   Image: {prod['image']}")
        print("-" * 50)
