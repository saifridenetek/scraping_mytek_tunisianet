import unittest
from scrapers.mytek.scraper import MytekScraper
import logging
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestMytekScraper(unittest.TestCase):

    def setUp(self):
        self.scraper = MytekScraper()

    def test_get_page_products(self):
        products = self.scraper.get_page_products(1)
        self.assertIsInstance(products, list)
        self.assertTrue(len(products) > 0)
        #print("Products page 1:", products)

    def test_extract_product_data(self):
        test_url = "https://www.mytek.tn/climatiseur-iris-azao-12000-btu-inverter-tropicalise-chaud-froid-garantie-3-ans.html"
        data = self.scraper.extract_product_data(test_url)
        self.assertIsInstance(data, dict)
        self.assertIn("title", data)
        self.assertIn("final_price", data)

        # Save JSON for inspection
        self.save_product_data(test_url, data)

    def save_product_data(self, url, data):
        """Helper function to save product data into JSON file."""
         # Ensure json folder exists
        os.makedirs("tests/json", exist_ok=True)
        if data:
            with open('tests/json/mytek_test_product.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("✅ Données sauvegardées dans 'tests/json/mytek_test_product.json'")
        return data


if __name__ == "__main__":
    unittest.main()
