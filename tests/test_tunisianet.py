import unittest
from scrapers.tunisianet.scraper import TunisianetScraper
import logging
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestTunisianetScraper(unittest.TestCase):

    def setUp(self):
        self.scraper = TunisianetScraper()

    def test_get_page_products(self):
        products = self.scraper.get_page_products(1)
        self.assertIsInstance(products, list)
        self.assertTrue(len(products) > 0)
        print("Products page 1:", products)

    def test_extract_product_data(self):
        test_url = "https://www.tunisianet.com.tn/climatiseur-tunisie-chaud-froid/83022-climatiseur-biolux-chaud-et-froid-tropical-smart-24-000-btu.html"
        data = self.scraper.extract_product_data(test_url)
        self.assertIsInstance(data, dict)
        self.assertIn("title", data)
        self.assertIn("final_price", data)

        # Call helper to save JSON
        self.save_product_data(test_url, data)

    def save_product_data(self, url, data):
        """Helper function to save product data into JSON file."""
        # Ensure json folder exists
        os.makedirs("tests/json", exist_ok=True)
        if data:
            with open('tests/json/tunisianet_test_product.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("✅ Données sauvegardées dans 'tests/json/tunisianet_product_test.json'")
        return data


if __name__ == "__main__":
    unittest.main()
