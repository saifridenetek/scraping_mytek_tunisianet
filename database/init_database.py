import mysql.connector
from mysql.connector import Error
from pathlib import Path
import time

class DatabaseInitializer:
    def __init__(self, host='localhost', user='root', password='', database='climatiseurs_db', port=55555):
        self.config = {
            'host': host,
            'user': user,
            'password': password,
            'database': database,
            'port': port
        }
    
    def test_connection(self):
        """Teste la connexion à MySQL"""
        try:
            conn = mysql.connector.connect(
                host=self.config['host'],
                user=self.config['user'],
                password=self.config['password'],
                port=self.config['port']
            )
            conn.close()
            print("✅ Connexion MySQL réussie!")
            return True
        except Error as e:
            print(f"❌ Échec connexion MySQL: {e}")
            return False
    
    def execute_sql_file(self, connection, file_path):
        """Exécute un fichier SQL ligne par ligne"""
        try:
            cursor = connection.cursor()
            
            with open(file_path, 'r', encoding='utf-8') as file:
                sql_content = file.read()
            
            # Séparer les commandes SQL
            commands = []
            current_command = ""
            
            for line in sql_content.split('\n'):
                line = line.strip()
                if line.startswith('--') or not line:
                    continue  # Ignorer les commentaires et lignes vides
                
                current_command += " " + line
                
                if line.endswith(';'):
                    commands.append(current_command.strip())
                    current_command = ""
            
            # Exécuter chaque commande
            for i, command in enumerate(commands, 1):
                try:
                    print(f"🔧 [{i}/{len(commands)}] Exécution: {command[:60]}...")
                    cursor.execute(command)
                    
                    # Gérer les résultats des SELECT
                    if cursor.description:  # Si la commande retourne des résultats
                        results = cursor.fetchall()
                        for row in results:
                            print(f"   📊 {row}")
                    
                    connection.commit()
                    time.sleep(0.1)  # Petite pause
                    
                except Error as e:
                    print(f"⚠️  Erreur commande {i}: {e}")
                    connection.rollback()
            
            cursor.close()
            return True
            
        except Error as e:
            print(f"❌ Erreur exécution fichier SQL: {e}")
            return False
    
    def initialize_database(self):
        """Initialise complètement la base de données"""
        try:
            # Test de connexion d'abord
            if not self.test_connection():
                return False
            
            # Connexion sans base spécifique pour créer la DB
            conn = mysql.connector.connect(
                host=self.config['host'],
                user=self.config['user'],
                password=self.config['password'],
                port=self.config['port']
            )
            cursor = conn.cursor()
            
            # Créer la base si elle n'existe pas
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.config['database']} "
                          f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"✅ Base de données '{self.config['database']}' créée ou déjà existante")
            
            cursor.close()
            conn.close()
            
            # Maintenant se connecter à la base spécifique
            conn_with_db = mysql.connector.connect(**self.config)
            
            # Exécuter le script SQL
            sql_file = Path(__file__).parent / 'setup.sql'
            if sql_file.exists():
                print("📁 Exécution du script de setup...")
                success = self.execute_sql_file(conn_with_db, sql_file)
                if success:
                    print("🎉 Base de données initialisée avec succès!")
                else:
                    print("❌ Erreur lors de l'initialisation")
            else:
                print(f"❌ Fichier {sql_file} non trouvé")
            
            conn_with_db.close()
            
        except Error as e:
            print(f"❌ Erreur lors de l'initialisation: {e}")
            return False
        finally:
            if 'conn' in locals():
                conn.close()
            if 'conn_with_db' in locals() and conn_with_db.is_connected():
                conn_with_db.close()

if __name__ == "__main__":
    # 🔧 Configurer MySQL - MODIFIEZ CES VALEURS
    db_init = DatabaseInitializer(
        host='localhost',
        user='root', 
        password='',  # ← Votre mot de passe MySQL
        port=55555,   # ← Votre port MySQL
        database='climatiseurs_db'
    )
    
    db_init.initialize_database()