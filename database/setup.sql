-- Création de la base de données améliorée
CREATE DATABASE IF NOT EXISTS climatiseurs_db 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE climatiseurs_db;

-- Table principale des produits (liée aux sites et prix)
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source VARCHAR(20) NOT NULL COMMENT 'Ex: mytek, tunisianet',
    product_id VARCHAR(100) NOT NULL COMMENT 'ID interne du site',
    reference_produit VARCHAR(255) NOT NULL COMMENT 'Référence produit (clé externe)',
    
    url VARCHAR(512) NOT NULL,
    description TEXT,
    disponibilite ENUM('En Stock', 'Sur Commande', 'Epuisé') NOT NULL,
    warranty_years INT NULL COMMENT 'annees de garantie',
    color VARCHAR(100) NULL COMMENT 'Couleur du produit',
    main_image_url VARCHAR(512) NOT NULL,
    
    scraping_date DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE KEY unique_product_source (source, product_id, scraping_date),
    INDEX idx_source_scraping (source, scraping_date),
    INDEX idx_reference (reference_produit)
);

-- Table des caractéristiques produit (unique par référence produit)
CREATE TABLE IF NOT EXISTS product_caracteristiques (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reference_produit VARCHAR(255) NOT NULL UNIQUE COMMENT 'Identifiant produit unique',
    
    brand VARCHAR(100) NOT NULL,
    btu INT NOT NULL COMMENT 'Puissance frigorifique',
    inverter BOOLEAN DEFAULT FALSE,
    cooling_mode ENUM('Froid', 'Chaud & Froid') DEFAULT 'Froid' COMMENT 'Mode de refroidissement',
    
    CONSTRAINT fk_product_reference FOREIGN KEY (reference_produit) REFERENCES products(reference_produit)
        ON DELETE CASCADE ON UPDATE CASCADE
);

-- Table pour l'historique des prix
CREATE TABLE IF NOT EXISTS price_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    price_before_discount DECIMAL(10,2) NULL,
    final_price DECIMAL(10,2) NOT NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    INDEX idx_product_history (product_id, recorded_at)
);

-- Table pour les alertes prix
CREATE TABLE IF NOT EXISTS price_alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    product_id INT NOT NULL,
    target_price DECIMAL(10,2) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    INDEX idx_user_alerts (email, is_active)
);

-- Nettoyage des anciennes colonnes obsolètes
ALTER TABLE products DROP COLUMN IF EXISTS raw_specs;
ALTER TABLE products DROP COLUMN IF EXISTS image;
ALTER TABLE products DROP COLUMN IF EXISTS price;

SELECT '✅ Base de données améliorée créée avec succès!' as status;
