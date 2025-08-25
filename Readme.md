# Comparateur de Prix des Climatiseurs en Tunisie

Ce projet est un système de scraping et de suivi des prix des climatiseurs sur les sites e-commerce tunisiens (Tunisianet, Mytek). Il permet de collecter les données des produits, de suivre l'évolution des prix au fil du temps et d'envoyer des alertes personnalisées par email.

## Fonctionnalités

- Scraping des sites e-commerce tunisiens (Tunisianet, Mytek)
- Stockage des données dans une base MySQL normalisée
- Suivi de l'évolution des prix au fil du temps
- Alertes personnalisées par email (basé sur des critères de prix définis par l'utilisateur)

## Structure du Projet

```
scrapper/
├── database/
│   ├── __init__.py
│   ├── setup.sql                # Your SQL schema definition (you already have it)
│   ├── init_database.py          # Python script to execute setup.sql and initialize DB
│   ├── db_manager.py             # Utility for insert/update/select logic
│
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py           # Common logic (session handling, helpers)
│   ├── mytek/
│   │   ├── __init__.py
│   │   └── scraper.py            # MytekScraper implementation
│   ├── tunisianet/
│   │   ├── __init__.py
│   │   └── scraper.py            # TunisianetScraper implementation
│
├── tests/
│   ├── __init__.py
│   ├── test_mytek_scraper.py
│   ├── test_tunisianet_scraper.py
│
├── logs/                         # All scraper logs
│   └── scraper.log
│
├── main.py                       # Main entry point → runs all scrapers & stores data
├── setup_cron.py                 # Cron job scheduler (Linux/macOS) or Task Scheduler helper (Windows)
├── requirements.txt              # Python dependencies
├── README.md
```

## Prérequis

- Python 3.6+
- MySQL Server
- Bibliothèques Python (voir requirements.txt)

## Installation

1. Installer les dépendances :
   ```bash
   pip install -r requirements.txt
   ```

2. Configurer la base de données :
   - Vérification des ports MySQL sur Windows :
     ```bash
     netstat -ano | findstr :55555
     ```
   - Lancement de la base de données en local :
     ```bash
     cd /D C:\Apps\mysql\bin
     mysqld --defaults-file="C:\Apps\mysql\config.ini"
     mysql -u root -p --host=localhost --port=55555
     ```
   - Créer la base de données :
     ```sql
     CREATE DATABASE climatiseurs_db;
     ```
   - Exécuter le script d'initialisation :
     ```bash
     python database/init_database.py
     ```
   - Vérifier les tables créées :
     ```sql
     SHOW TABLES;
     ```

## Utilisation

### Exécution manuelle

Pour exécuter le scraper manuellement :

```bash
python main.py --site all --pages 5
```

### Tests individuels des scrapers

```bash
python -m pytest tests/test_mytek.py
python -m pytest tests/test_tunisianet.py
```

Show logging and print statements with test
```bash
python -m pytest -s tests/test_mytek.py --log-cli-level=INFO
```

### Configuration du Cronjob

Pour configurer un cronjob qui exécutera automatiquement le scraper :

## 📅 Scheduled Scraping

This project supports automated daily scraping of climatiseur products from **Tunisianet** and **Mytek** using **APScheduler**. 
You can schedule the scraper to run at a specific hour and minute without needing a Linux cronjob.

### Run Scraper Immediately

```bash
python main.py --site all --pages 10
```

Schedule Daily Scraping at 00:10
```bash
python setup_cron.py --hour 0 --minute 10 --site all --pages 10
```


## Flux d'Exécution

### Première exécution – Tunisianet

* Insertion d'une ligne dans `produits` avec l'image principale = image du produit
* Insertion d'une ligne dans `product_caracteristiques` (si elle n'existe pas déjà) avec **main_image_url = dernière image de défilement**
* Insertion d'une ligne dans `price_history` avec le premier prix

### Première exécution – Mytek

* Insertion d'une ligne dans `produits` avec l'image principale = image du produit
* Insertion d'une ligne dans `product_caracteristiques` **uniquement si elle n'existe pas déjà**
* Conservation de `product_caracteristiques.main_image_url` existant (de Tunisianet)
* Insertion d'une ligne dans `price_history`

### Exécutions suivantes (les deux sites)

* Mise à jour de `produits.disponibilite`
* Pas de mise à jour pour `product_caracteristiques`
* Insertion d'une nouvelle ligne dans `price_history` **uniquement si le prix a changé**
