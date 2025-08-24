-- Création de la base de données améliorée
CREATE DATABASE IF NOT EXISTS climatiseurs_db 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE climatiseurs_db;

-- Table principale des produits (améliorée)
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source VARCHAR(20) NOT NULL,
    product_id VARCHAR(100) NOT NULL,
    reference_produit VARCHAR(100) NULL COMMENT 'Référence fabricant du produit',
    title VARCHAR(255) NOT NULL,
    
    -- Prix améliorés
    price_before_discount DECIMAL(10,2) NULL COMMENT 'Prix avant remise',
    final_price DECIMAL(10,2) NOT NULL COMMENT 'Prix final après remise',
    
    url VARCHAR(512) NOT NULL,
    
    -- Informations produit
    brand VARCHAR(100),
    description TEXT,
    btu INT,
    inverter BOOLEAN DEFAULT FALSE,
    type_climatiseur VARCHAR(50),
    
    -- Nouveaux champs demandés
    cooling_mode ENUM('Froid', 'Chaud & Froid') DEFAULT 'Froid' COMMENT 'Mode de refroidissement',
    warranty_info VARCHAR(200) NULL COMMENT 'Informations de garantie',
    color VARCHAR(100) NULL COMMENT 'Couleur du produit',
    
    scraping_date DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE KEY unique_product_source (source, product_id, scraping_date),
    INDEX idx_source_scraping (source, scraping_date),
    INDEX idx_brand (brand),
    INDEX idx_price_range (final_price),
    INDEX idx_reference (reference_produit)
);

-- Table pour les images (nouvelle table séparée avec stockage binaire)
CREATE TABLE IF NOT EXISTS product_images (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_source VARCHAR(20) NOT NULL,
    product_source_id VARCHAR(100) NOT NULL,
    image_url VARCHAR(512) NOT NULL,
    image_data MEDIUMBLOB NULL COMMENT 'Données binaires de l\'image',
    image_mime_type VARCHAR(50) NULL COMMENT 'Type MIME de l\'image',
    is_main_image BOOLEAN DEFAULT FALSE COMMENT 'Image principale du produit',
    image_order INT DEFAULT 1 COMMENT 'Ordre d\'affichage',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_product_images (product_source, product_source_id),
    INDEX idx_main_image (product_source, product_source_id, is_main_image)
);

-- Table pour l'historique des prix (mise à jour)
CREATE TABLE IF NOT EXISTS price_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_source VARCHAR(20) NOT NULL,
    product_source_id VARCHAR(100) NOT NULL,
    price_before_discount DECIMAL(10,2) NULL,
    final_price DECIMAL(10,2) NOT NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_product_history (product_source, product_source_id, recorded_at)
);

-- Table pour les alertes prix (inchangée)
CREATE TABLE IF NOT EXISTS price_alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    product_source VARCHAR(20) NOT NULL,
    product_source_id VARCHAR(100) NOT NULL,
    target_price DECIMAL(10,2) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_user_alerts (email, is_active)
);

-- Supprimer la colonne raw_specs si elle existe (migration)
ALTER TABLE products DROP COLUMN IF EXISTS raw_specs;

-- Supprimer l'ancienne colonne image si elle existe
ALTER TABLE products DROP COLUMN IF EXISTS image;

-- Supprimer l'ancienne colonne price si elle existe  
ALTER TABLE products DROP COLUMN IF EXISTS price;

SELECT '✅ Base de données améliorée créée avec succès!' as status;