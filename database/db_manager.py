import mysql.connector
from mysql.connector import Error
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class DBManager:
    """Database manager implementing the required execution flow:

    - First run (per product): insert into products (with main image),
      insert product_caracteristiques if missing, and insert first price_history row.
    - Subsequent runs: update products.disponibilite, do NOT modify product_caracteristiques,
      insert a new price_history row only if price changed since last recorded.
    """

    def __init__(self, host="localhost", user="root", password="", database="climatiseurs_db", port=3306):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.port = port
        self.conn = None
        self.cursor = None
        self.connect()

    def connect(self):
        try:
            self.conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
                port=self.port,
                charset="utf8mb4"
            )
            self.cursor = self.conn.cursor(dictionary=True)
            logger.info("✅ Connected to MySQL database")
        except Error as e:
            logger.error(f"❌ Error connecting to MySQL: {e}")

    def close(self):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        logger.info("🔌 DB connection closed")

    # ----------------- Helper queries -----------------
    def _get_latest_product(self, source: str, product_id: str):
        """Return the latest product row for given source+product_id or None."""
        try:
            sql = """
                SELECT * FROM products
                WHERE source = %s AND product_id = %s
                ORDER BY id DESC LIMIT 1
            """
            self.cursor.execute(sql, (source, product_id))
            return self.cursor.fetchone()
        except Error as e:
            logger.error(f"Error fetching product: {e}")
            return None

    def _insert_product(self, data: dict) -> int | None:
        """Insert a product row and return the inserted id."""
        try:
            sql = """
                INSERT INTO products (
                    source, product_id, reference_produit, url, description,
                    disponibilite, warranty_years, color, main_image_url,
                    scraping_date
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """
            scraping_dt = data.get('scraping_date')
            if isinstance(scraping_dt, str):
                scraping_dt = datetime.fromisoformat(scraping_dt)

            params = (
                data.get('source'),
                data.get('product_id'),
                data.get('reference_produit'),
                data.get('url'),
                data.get('description'),
                data.get('disponibilite'),
                data.get('warranty_years'),
                data.get('color'),
                data.get('main_image_url'),
                scraping_dt,
            )
            self.cursor.execute(sql, params)
            self.conn.commit()
            inserted_id = self.cursor.lastrowid
            logger.info(f"Inserted product id={inserted_id} ({data.get('source')}/{data.get('product_id')})")
            return inserted_id
        except Error as e:
            logger.error(f"Error inserting product: {e}")
            self.conn.rollback()
            return None

    def _update_product_disponibilite(self, product_db_id: int, disponibilite: str) -> bool:
        try:
            sql = "UPDATE products SET disponibilite = %s WHERE id = %s"
            self.cursor.execute(sql, (disponibilite, product_db_id))
            self.conn.commit()
            logger.info(f"Updated disponibilite for product id={product_db_id} -> {disponibilite}")
            return True
        except Error as e:
            logger.error(f"Error updating disponibilite: {e}")
            self.conn.rollback()
            return False

    def _product_caracteristiques_exists(self, reference_produit: str) -> bool:
        try:
            sql = "SELECT id FROM product_caracteristiques WHERE reference_produit = %s LIMIT 1"
            self.cursor.execute(sql, (reference_produit,))
            return bool(self.cursor.fetchone())
        except Error as e:
            logger.error(f"Error checking product_caracteristiques: {e}")
            return False

    def _insert_product_caracteristiques(self, data: dict) -> bool:
        try:
            sql = """
                INSERT INTO product_caracteristiques (
                    reference_produit, brand, btu, inverter, cooling_mode
                ) VALUES (%s,%s,%s,%s,%s)
            """
            params = (
                data.get('reference_produit'),
                data.get('brand') or 'Inconnu',
                data.get('btu') or 0,
                1 if data.get('inverter') else 0,
                data.get('cooling_mode') or 'Froid'
            )
            self.cursor.execute(sql, params)
            self.conn.commit()
            logger.info(f"Inserted product_caracteristiques for {data.get('reference_produit')}")
            return True
        except Error as e:
            logger.error(f"Error inserting product_caracteristiques: {e}")
            self.conn.rollback()
            return False

    def _get_last_price(self, product_db_id: int) -> dict | None:
        try:
            sql = "SELECT * FROM price_history WHERE product_id = %s ORDER BY recorded_at DESC LIMIT 1"
            self.cursor.execute(sql, (product_db_id,))
            return self.cursor.fetchone()
        except Error as e:
            logger.error(f"Error fetching last price: {e}")
            return None

    def _insert_price_history(self, product_db_id: int, final_price: float, price_before_discount: float | None) -> bool:
        try:
            sql = "INSERT INTO price_history (product_id, price_before_discount, final_price) VALUES (%s,%s,%s)"
            self.cursor.execute(sql, (product_db_id, price_before_discount, final_price))
            self.conn.commit()
            logger.info(f"Inserted price_history for product_id={product_db_id}: {final_price}")
            return True
        except Error as e:
            logger.error(f"Error inserting price_history: {e}")
            self.conn.rollback()
            return False

    # ----------------- Public flow -----------------
    def save_scraped_product(self, data: dict):
        """
        Accepts the full product data dict from scraper and applies the execution flow rules.

        Expected keys (at minimum): source, product_id, reference_produit, url, final_price,
        price_before_discount, main_image_url, disponibilite, brand, btu, inverter, cooling_mode, scraping_date
        """
        # Basic validation
        source = data.get('source')
        product_id = data.get('product_id')
        reference = data.get('reference_produit')
        final_price = data.get('final_price')

        if not source or not product_id:
            logger.error("source and product_id are required to save product")
            return None

        existing = self._get_latest_product(source, product_id)

        if not existing:
            # First execution for this product -> insert product, characteristics (if not exists), and price history
            prod_db_id = self._insert_product(data)
            if not prod_db_id:
                return None

            # product_caracteristiques: insert only if not exists
            if reference and not self._product_caracteristiques_exists(reference):
                self._insert_product_caracteristiques(data)

            # insert initial price history
            self._insert_price_history(prod_db_id, final_price, data.get('price_before_discount'))
            return prod_db_id

        # Subsequent run: update disponibilite and insert price_history only if price changed
        prod_db_id = existing['id']
        # Update disponibilite
        new_disp = data.get('disponibilite')
        if new_disp and new_disp != existing.get('disponibilite'):
            self._update_product_disponibilite(prod_db_id, new_disp)

        # Price history: add only if changed
        last_price_row = self._get_last_price(prod_db_id)
        last_price = last_price_row['final_price'] if last_price_row else None
        if last_price is None or float(last_price) != float(final_price):
            self._insert_price_history(prod_db_id, final_price, data.get('price_before_discount'))
        else:
            logger.info(f"Price unchanged for product id={prod_db_id} ({final_price}) - no history row added")

        return prod_db_id
