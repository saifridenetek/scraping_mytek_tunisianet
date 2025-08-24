import unittest
from scrapers.tunisianet_scraper import TunisianetScraper

class TestTunisianetScraper(unittest.TestCase):

    def setUp(self):
        self.scraper = TunisianetScraper()

    def test_get_page_products(self):
        products = self.scraper.get_page_products(1)
        self.assertIsInstance(products, list)
        self.assertTrue(len(products) > 0)
        print("Products page 1:", products[:3])

    def test_extract_product_data(self):
        test_url = "https://www.tunisianet.com.tn/climatiseur-tunisie-chaud-froid/85474-climatiseur-cristor-by-condor-9000btu-chaud-froid-tropicalise-inverter-t3-cristor-09k-inv.html"
        data = self.scraper.extract_product_data(test_url)
        self.assertIsInstance(data, dict)
        self.assertIn("title", data)
        self.assertIn("final_price", data)
        print("Product data:", data)


if __name__ == "__main__":
    unittest.main()
