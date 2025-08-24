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
        """Sauvegarde un produit avec la nouvelle structure"""
        if not self.connection:
            self.connect()
        
        query = """
        INSERT INTO products 
        (source, product_id, reference_produit, title, price_before_discount, final_price, 
         url, brand, description, btu, inverter, type_climatiseur, cooling_mode, 
         warranty_info, color, scraping_date)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, (
                product_data['source'],
                product_data['product_id'],
                product_data.get('reference_produit'),
                product_data['title'],
                product_data.get('price_before_discount'),
                product_data['final_price'],
                product_data['url'],
                product_data.get('brand'),
                product_data.get('description'),
                product_data.get('btu'),
                product_data.get('inverter', False),
                product_data.get('type_climatiseur'),
                product_data.get('cooling_mode'),
                product_data.get('warranty_info'),
                product_data.get('color'),
                product_data.get('scraping_date')
            ))
            product_id = cursor.lastrowid
            cursor.close()
            
            # Sauvegarder les images
            self.save_product_images(
                product_data['source'],
                product_data['product_id'],
                product_data.get('images', [])
            )
            
            # Sauvegarder dans l'historique des prix
            self.save_price_history(
                product_data['source'],
                product_data['product_id'],
                product_data.get('price_before_discount'),
                product_data['final_price']
            )
            
            logger.debug(f"✅ Produit sauvegardé: {product_data['title'][:30]}...")
            return product_id
            
        except Error as e:
            logger.error(f"❌ Erreur sauvegarde produit: {e}")
            return None
    
    def save_product_images(self, source, product_source_id, images):
        """Sauvegarde toutes les images d'un produit"""
        if not images:
            return
        
        # D'abord, supprimer les anciennes images pour ce produit
        delete_query = """
        DELETE FROM product_images 
        WHERE product_source = %s AND product_source_id = %s
        """
        
        insert_query = """
        INSERT INTO product_images 
        (product_source, product_source_id, image_url, image_data, image_mime_type, is_main_image, image_order)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        
        try:
            cursor = self.connection.cursor()
            
            # Supprimer les anciennes images
            cursor.execute(delete_query, (source, product_source_id))
            
            # Insérer les nouvelles images
            for i, image_url in enumerate(images):
                is_main = (i == 0)  # La première image est la principale
                
                # Les données binaires et le type MIME seront ajoutés par la fonction download_and_save_image
                # Pour l'instant, on insère juste l'URL
                cursor.execute(insert_query, (
                    source, 
                    product_source_id, 
                    image_url,
                    None,  # image_data (sera mis à jour plus tard)
                    None,  # image_mime_type (sera mis à jour plus tard)
                    is_main, 
                    i + 1
                ))
            
            cursor.close()
            logger.debug(f"✅ {len(images)} images sauvegardées")
            
        except Error as e:
            logger.error(f"❌ Erreur sauvegarde images: {e}")
            
    def download_and_save_image(self, image_id, image_url):
        """Télécharge une image et sauvegarde ses données binaires dans la base"""
        import requests
        from io import BytesIO
        import mimetypes
        
        try:
            # Télécharger l'image
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            
            # Déterminer le type MIME
            content_type = response.headers.get('Content-Type')
            if not content_type or 'image' not in content_type:
                # Essayer de deviner le type MIME à partir de l'URL
                content_type, _ = mimetypes.guess_type(image_url)
                if not content_type:
                    content_type = 'image/jpeg'  # Type par défaut
            
            # Mettre à jour l'enregistrement avec les données binaires
            update_query = """
            UPDATE product_images 
            SET image_data = %s, image_mime_type = %s 
            WHERE id = %s
            """
            
            cursor = self.connection.cursor()
            cursor.execute(update_query, (response.content, content_type, image_id))
            cursor.close()
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Erreur téléchargement image {image_url}: {e}")
            return False
            
    def get_images_without_data(self, limit=10):
        """Récupère les images qui n'ont pas encore de données binaires"""
        query = """
        SELECT id, image_url 
        FROM product_images 
        WHERE image_data IS NULL 
        LIMIT %s
        """
        
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, (limit,))
            images = cursor.fetchall()
            cursor.close()
            return images
        except Error as e:
            logger.error(f"❌ Erreur récupération images sans données: {e}")
            return []
    
    def save_price_history(self, source, product_source_id, price_before_discount, final_price):
        """Sauvegarde l'historique des prix avec les deux prix"""
        query = """
        INSERT INTO price_history (product_source, product_source_id, price_before_discount, final_price)
        VALUES (%s, %s, %s, %s)
        """
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, (source, product_source_id, price_before_discount, final_price))
            cursor.close()
        except Error as e:
            logger.error(f"❌ Erreur sauvegarde historique prix: {e}")
    
    def product_exists(self, source, product_id, scraping_date):
        """Vérifie si un produit existe déjà pour cette date"""
        query = """
        SELECT id FROM products 
        WHERE source = %s AND product_id = %s AND DATE(scraping_date) = %s
        """
        
        try:
            cursor = self.connection.cursor()
            # Extraire juste la date (YYYY-MM-DD)
            date_only = scraping_date.split()[0] if ' ' in scraping_date else scraping_date
            cursor.execute(query, (source, product_id, date_only))
            exists = cursor.fetchone() is not None
            cursor.close()
            return exists
        except Error as e:
            logger.error(f"❌ Erreur vérification produit: {e}")
            return False
    
    def get_product_images(self, source, product_source_id):
        """Récupère toutes les images d'un produit"""
        query = """
        SELECT image_url, is_main_image, image_order 
        FROM product_images 
        WHERE product_source = %s AND product_source_id = %s 
        ORDER BY image_order
        """
        
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, (source, product_source_id))
            images = cursor.fetchall()
            cursor.close()
            return images
        except Error as e:
            logger.error(f"❌ Erreur récupération images: {e}")
            return []

# Singleton pour une seule connexion
db_manager = DatabaseManager()