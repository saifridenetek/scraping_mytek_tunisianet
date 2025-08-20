# Configuration spécifique à Mytek
BASE_URL = "https://www.mytek.tn/electromenager/climatisation/climatiseur.html"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept-Language': 'fr-FR,fr;q=0.9',
    'Referer': 'https://www.mytek.tn/',
}

# Sélecteurs CSS pour le scraping
SELECTORS = {
    'product_links': 'a.product-item-link',
    'product_title': 'h1.page-title',
    'product_price': 'span.price',
    'product_images': 'div.product.media img',
    'product_description': 'div#description',
    'product_brand': 'td[data-th="Marque"]',
    'product_specs': 'table.data.table.additional-attributes tr'
}