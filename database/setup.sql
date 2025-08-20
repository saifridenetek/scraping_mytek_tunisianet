-- Création de la base de données
CREATE DATABASE IF NOT EXISTS climatiseurs_db 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE climatiseurs_db;

-- Table principale des produits
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source VARCHAR(20) NOT NULL,
    product_id VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    url VARCHAR(512) NOT NULL,
    image VARCHAR(512),
    brand VARCHAR(100),
    description TEXT,
    btu INT,
    inverter BOOLEAN DEFAULT FALSE,
    type_climatiseur VARCHAR(50),
    raw_specs JSON,
    scraping_date DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE KEY unique_product_source (source, product_id, scraping_date),
    INDEX idx_source_scraping (source, scraping_date),
    INDEX idx_brand (brand)
);

-- Table pour l'historique des prix
CREATE TABLE IF NOT EXISTS price_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_source VARCHAR(20) NOT NULL,
    product_source_id VARCHAR(100) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_product_history (product_source, product_source_id, recorded_at)
);

-- Table pour les alertes prix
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

SELECT '✅ Tables créées avec succès!' as status;