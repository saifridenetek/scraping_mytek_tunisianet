import unittest
from scrapers.mytek.scraper import MytekScraper

class TestMytekScraper(unittest.TestCase):

    def setUp(self):
        self.scraper = MytekScraper()

    def test_get_page_products(self):
        products = self.scraper.get_page_products(1)
       # print("Products page 1:", products)
        self.assertIsInstance(products, list)
        self.assertTrue(len(products) > 0)
        #print("Products page 1:", products[:3])

    def test_extract_product_data(self):
        test_url = "https://www.mytek.tn/climatiseur-fresh-12000-btu-froid-garantie-3-ans.html"
        data = self.scraper.extract_product_data(test_url)
        self.assertIsInstance(data, dict)
        self.assertIn("title", data)
        self.assertIn("final_price", data)
        #print("Product data:", data)


if __name__ == "__main__":
    unittest.main()
