#!/usr/bin/env python3
"""
Point d'entrée principal du projet de scraping des climatiseurs
"""

import argparse
from datetime import datetime
from lib.logger import setup_logger
from lib.normalizer import normalize_product
from lib.database import db_manager
from sites.mytek.scraper import scrape_mytek
from sites.tunisianet.scraper import scrape_tunisianet

def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(description="Scraper de climatiseurs Tunisie")
    parser.add_argument('--env', choices=['dev', 'prod'], default='dev', 
                       help='Environnement d exécution')
    parser.add_argument('--site', choices=['mytek', 'tunisianet', 'all'], default='all',
                       help='Site à scraper')
    parser.add_argument('--test', action='store_true',
                       help='Mode test (limite à 2 produits)')
    
    args = parser.parse_args()
    
    # Configuration du logger
    logger = setup_logger(args.env)
    logger.info("🎬 Démarrage de l'application de scraping")
    logger.info(f"⚙️  Mode: {args.env}, Site: {args.site}, Test: {args.test}")
    
    try:
        # Connexion à la base de données
        if not db_manager.connect():
            logger.error("❌ Impossible de se connecter à la base de données")
            return
        
        # Scraping selon les arguments
        all_products = []
        
        if args.site in ['mytek', 'all']:
            logger.info("🛒 Début scraping Mytek")
            mytek_products = scrape_mytek()
            if args.test:
                mytek_products = mytek_products[:2]  # Limite pour les tests
            all_products.extend(mytek_products)
            logger.info(f"✅ Mytek: {len(mytek_products)} produits")
        
        if args.site in ['tunisianet', 'all']:
            logger.info("🛒 Début scraping Tunisianet")
            tunisianet_products = scrape_tunisianet()
            if args.test:
                tunisianet_products = tunisianet_products[:2]  # Limite pour les tests
            all_products.extend(tunisianet_products)
            logger.info(f"✅ Tunisianet: {len(tunisianet_products)} produits")
        
        # Normalisation et sauvegarde
        saved_count = 0
        for raw_product in all_products:
            try:
                # Vérifier si le produit a un prix
                if raw_product.get('price') is None:
                    logger.warning(f"⚠️  Produit sans prix: {raw_product.get('url')}")
                    
                # Déterminer la source
                source = 'mytek' if 'mytek' in raw_product.get('url', '') else 'tunisianet'
                
                # Normaliser les données
                normalized = normalize_product(raw_product, source)
                
                # Vérifier si le produit existe déjà pour aujourd'hui
                if not db_manager.product_exists(
                    normalized['source'], 
                    normalized['product_id'], 
                    normalized['scraping_date'].split()[0]  # Juste la date
                ):
                    # Sauvegarder en base
                    product_id = db_manager.save_product(normalized)
                    if product_id:
                        saved_count += 1
                        logger.debug(f"💾 Sauvegardé: {normalized['title'][:30]}...")
                else:
                    logger.debug(f"⏭️  Existe déjà: {normalized['title'][:30]}...")
                    
            except Exception as e:
                logger.error(f"❌ Erreur traitement produit: {e}")
                continue
        
        # Résumé final
        logger.info(f"🎉 Terminé! {saved_count}/{len(all_products)} produits sauvegardés")
        logger.info(f"📊 Total produits scrapés: {len(all_products)}")
        
    except KeyboardInterrupt:
        logger.info("⏹️  Arrêt demandé par l'utilisateur")
    except Exception as e:
        logger.error(f"💥 Erreur critique: {e}")
    finally:
        # Fermeture propre
        db_manager.disconnect()
        logger.info("👋 Application terminée")

if __name__ == "__main__":
    main()