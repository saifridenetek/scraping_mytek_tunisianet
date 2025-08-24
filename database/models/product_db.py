import mysql.connector
from mysql.connector import Error
import logging
from datetime import datetime

class ProductDatabase:
    def __init__(self, host='localhost', user='root', password='', database='climatiseurs_db', port=55555):
        self.config = {
            'host': host,
            'user': user,
            'password': password,
            'database': database,
            'port': port
        }
        self.logger = self._setup_logger()
        self.connection = None
        self.cursor = None
    
    def _setup_logger(self):
        logger = logging.getLogger('product_database')
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger
    
    def connect(self):
        """Établit une connexion à la base de données"""
        try:
            self.connection = mysql.connector.connect(**self.config)
            self.cursor = self.connection.cursor(dictionary=True)
            self.logger.info("Connexion à la base de données établie avec succès")
            return True
        except Error as e:
            self.logger.error(f"Erreur de connexion à la base de données: {e}")
            return False
    
    def disconnect(self):
        """Ferme la connexion à la base de données"""
        if self.cursor:
            self.cursor.close()
        if self.connection and self.connection.is_connected():
            self.connection.close()
            self.logger.info("Connexion à la base de données fermée")
    
    def insert_product(self, product_data):
        """Insère un nouveau produit dans la base de données"""
        try:
            if not self.connection or not self.connection.is_connected():
                self.connect()
            
            # 1. Insérer dans la table products
            insert_product_query = """
            INSERT INTO products (
                source, product_id, reference_produit, url, description, 
                disponibilite, warranty_years, color, scraping_date
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            """
            
            product_values = (
                product_data['source'],
                product_data['product_id'],
                product_data['reference_produit'],
                product_data['url'],
                product_data['description'],
                product_data['disponibilite'],
                product_data['warranty_years'],
                product_data['color'],
                product_data['scraping_date']
            )
            
            self.cursor.execute(insert_product_query, product_values)
            product_id = self.cursor.lastrowid
            
            # 2. Vérifier si les caractéristiques du produit existent déjà
            check_caracteristiques_query = """
            SELECT id FROM product_caracteristiques WHERE reference_produit = %s
            """
            self.cursor.execute(check_caracteristiques_query, (product_data['reference_produit'],))
            caracteristiques_exists = self.cursor.fetchone()
            
            # 3. Insérer les caractéristiques si elles n'existent pas
            if not caracteristiques_exists:
                insert_caracteristiques_query = """
                INSERT INTO product_caracteristiques (
                    reference_produit, brand, btu, inverter, cooling_mode, main_image_url
                ) VALUES (
                    %s, %s, %s, %s, %s, %s
                )
                """
                
                # Pour Tunisianet, utiliser scroll_image_url comme main_image_url
                main_image_url = product_data.get('scroll_image_url', product_data['main_image_url'])
                if product_data['source'] == 'tunisianet' and 'scroll_image_url' in product_data:
                    main_image_url = product_data['scroll_image_url']
                
                caracteristiques_values = (
                    product_data['reference_produit'],
                    product_data['brand'],
                    product_data['btu'],
                    product_data['inverter'],
                    product_data['cooling_mode'],
                    main_image_url
                )
                
                self.cursor.execute(insert_caracteristiques_query, caracteristiques_values)
            
            # 4. Insérer l'historique des prix
            insert_price_history_query = """
            INSERT INTO price_history (
                product_id, price_before_discount, final_price
            ) VALUES (
                %s, %s, %s
            )
            """
            
            price_history_values = (
                product_id,
                product_data.get('price_before_discount'),  # Peut être None
                product_data['final_price']
            )
            
            self.cursor.execute(insert_price_history_query, price_history_values)
            
            self.connection.commit()
            self.logger.info(f"Produit {product_data['reference_produit']} inséré avec succès")
            return product_id
            
        except Error as e:
            self.logger.error(f"Erreur lors de l'insertion du produit: {e}")
            if self.connection:
                self.connection.rollback()
            return None
    
    def update_product(self, product_data):
        """Met à jour un produit existant dans la base de données"""
        try:
            if not self.connection or not self.connection.is_connected():
                self.connect()
            
            # 1. Vérifier si le produit existe déjà
            check_product_query = """
            SELECT id, disponibilite FROM products 
            WHERE source = %s AND product_id = %s 
            ORDER BY scraping_date DESC LIMIT 1
            """
            
            self.cursor.execute(check_product_query, (product_data['source'], product_data['product_id']))
            existing_product = self.cursor.fetchone()
            
            if not existing_product:
                self.logger.info(f"Produit {product_data['product_id']} non trouvé, insertion d'un nouveau produit")
                return self.insert_product(product_data)
            
            product_id = existing_product['id']
            
            # 2. Mettre à jour la disponibilité si elle a changé
            if existing_product['disponibilite'] != product_data['disponibilite']:
                update_disponibilite_query = """
                UPDATE products SET disponibilite = %s WHERE id = %s
                """
                self.cursor.execute(update_disponibilite_query, (product_data['disponibilite'], product_id))
                self.logger.info(f"Disponibilité mise à jour pour le produit {product_id}")
            
            # 3. Vérifier si le prix a changé
            check_price_query = """
            SELECT final_price FROM price_history 
            WHERE product_id = %s 
            ORDER BY recorded_at DESC LIMIT 1
            """
            
            self.cursor.execute(check_price_query, (product_id,))
            last_price = self.cursor.fetchone()
            
            # 4. Insérer un nouvel historique de prix si le prix a changé
            if not last_price or abs(last_price['final_price'] - product_data['final_price']) > 0.01:
                insert_price_history_query = """
                INSERT INTO price_history (
                    product_id, price_before_discount, final_price
                ) VALUES (
                    %s, %s, %s
                )
                """
                
                price_history_values = (
                    product_id,
                    product_data.get('price_before_discount'),  # Peut être None
                    product_data['final_price']
                )
                
                self.cursor.execute(insert_price_history_query, price_history_values)
                self.logger.info(f"Nouvel historique de prix ajouté pour le produit {product_id}")
            
            self.connection.commit()
            return product_id
            
        except Error as e:
            self.logger.error(f"Erreur lors de la mise à jour du produit: {e}")
            if self.connection:
                self.connection.rollback()
            return None
    
    def save_product(self, product_data):
        """Sauvegarde un produit (insertion ou mise à jour)"""
        try:
            if not self.connection or not self.connection.is_connected():
                self.connect()
            
            # Vérifier si le produit existe déjà
            check_product_query = """
            SELECT COUNT(*) as count FROM products 
            WHERE source = %s AND product_id = %s
            """
            
            self.cursor.execute(check_product_query, (product_data['source'], product_data['product_id']))
            result = self.cursor.fetchone()
            
            if result['count'] > 0:
                # Le produit existe, mise à jour
                return self.update_product(product_data)
            else:
                # Nouveau produit, insertion
                return self.insert_product(product_data)
            
        except Error as e:
            self.logger.error(f"Erreur lors de la sauvegarde du produit: {e}")
            if self.connection:
                self.connection.rollback()
            return None
    
    def save_products(self, products_data):
        """Sauvegarde une liste de produits"""
        saved_count = 0
        for product_data in products_data:
            if self.save_product(product_data):
                saved_count += 1
        
        self.logger.info(f"Total de {saved_count}/{len(products_data)} produits sauvegardés avec succès")
        return saved_count