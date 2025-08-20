import mysql.connector
from mysql.connector import Error
from lib.logger import setup_logger

logger = setup_logger('dev')

class DatabaseManager:
    def __init__(self, host='localhost', user='root', password='', 
                 database='climatiseurs_db', port=55555):
        self.config = {
            'host': host,
            'user': user,
            'password': password,
            'database': database,
            'port': port,
            'autocommit': True
        }
        self.connection = None
    
    def connect(self):
        """Établit une connexion à la base de données"""
        try:
            self.connection = mysql.connector.connect(**self.config)
            logger.info("✅ Connexion MySQL établie")
            return True
        except Error as e:
            logger.error(f"❌ Erreur connexion MySQL: {e}")
            return False
    
    def disconnect(self):
        """Ferme la connexion"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            logger.info("✅ Connexion MySQL fermée")
    
    def save_product(self, product_data):
        """Sauvegarde un produit dans la base"""
        if not self.connection:
            self.connect()
        
        query = """
        INSERT INTO products 
        (source, product_id, title, price, url, image, brand, description, 
         btu, inverter, type_climatiseur, raw_specs, scraping_date)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, (
                product_data['source'],
                product_data['product_id'],
                product_data['title'],
                product_data['price'],
                product_data['url'],
                product_data.get('image'),
                product_data.get('brand'),
                product_data.get('description'),
                product_data.get('btu'),
                product_data.get('inverter', False),
                product_data.get('type_climatiseur'),
                product_data.get('raw_specs'),
                product_data.get('scraping_date')
            ))
            product_id = cursor.lastrowid
            cursor.close()
            
            # Sauvegarder aussi dans l'historique des prix
            self.save_price_history(
                product_data['source'],
                product_data['product_id'],
                product_data['price']
            )
            
            logger.debug(f"✅ Produit sauvegardé: {product_data['title'][:30]}...")
            return product_id
            
        except Error as e:
            logger.error(f"❌ Erreur sauvegarde produit: {e}")
            return None
    
    def save_price_history(self, source, product_source_id, price):
        """Sauvegarde l'historique des prix"""
        query = """
        INSERT INTO price_history (product_source, product_source_id, price)
        VALUES (%s, %s, %s)
        """
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, (source, product_source_id, price))
            cursor.close()
        except Error as e:
            logger.error(f"❌ Erreur sauvegarde historique prix: {e}")
    
    def product_exists(self, source, product_id, scraping_date):
        """Vérifie si un produit existe déjà pour cette date"""
        query = """
        SELECT id FROM products 
        WHERE source = %s AND product_id = %s AND scraping_date = %s
        """
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, (source, product_id, scraping_date))
            exists = cursor.fetchone() is not None
            cursor.close()
            return exists
        except Error as e:
            logger.error(f"❌ Erreur vérification produit: {e}")
            return False

# Singleton pour une seule connexion
db_manager = DatabaseManager()