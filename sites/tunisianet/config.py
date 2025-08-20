# Configuration spécifique à Tunisianet
BASE_URL = "https://www.tunisianet.com.tn/457-climatiseur-tunisie-chaud-froid"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
}

SELECTORS = {
    'product_links': '.product-miniature, .product-item',
    'product_title': 'h1.product-title',
    'product_price': '.current-price',
    'product_images': '.product-images img',
    'product_description': '#description, .product-description',
    'product_brand': '.manufacturer, .brand',
    'product_specs': '.product-features, .product-attributes'
}