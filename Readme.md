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

## ✨ Nouvelles Améliorations (Septembre 2025)

### 🔧 Correction du Scraper Mytek avec Selenium

**Problème résolu** : Le scraper Mytek ne pouvait pas extraire les prix car le site utilise du JavaScript pour charger dynamiquement les prix.

**Solution implémentée** :
- **Intégration de Selenium** : Utilisation de Chrome WebDriver pour exécuter le JavaScript et attendre le chargement des prix
- **Approche hybride** : 
  - `requests` + `BeautifulSoup` pour lister les produits (plus rapide)
  - `Selenium` uniquement pour l'extraction des prix sur les pages individuelles
- **Stratégies multiples d'extraction** pour maximiser la robustesse
- **Gestion automatique des ressources** avec fermeture propre du WebDriver

**Résultats** :
- ✅ **54 produits Mytek** maintenant scrapés avec succès
- ✅ **Prix exacts et précis** extraits correctement
- ✅ **Comparaison fiable** des prix entre Tunisianet et Mytek

### 📁 Structure Projet Mise à Jour

```
scrapers/
├── mytek/
│   ├── __init__.py
│   ├── scraper.py            # Scraper principal avec Selenium intégré
│   └── selenium_scraper.py   # Version Selenium autonome pour tests
```

### 🛠️ Nouvelles Dépendances

Ajout dans `requirements.txt` :
```
selenium                      # WebDriver pour JavaScript
webdriver-manager            # Gestion automatique des drivers Chrome
```

## Prérequis

- Python 3.6+
- MySQL Server
- Google Chrome (pour Selenium WebDriver)
- Bibliothèques Python (voir requirements.txt)

## Installation

1. Installer les dépendances :
   ```bash
   pip install -r requirements.txt
   ```
   
   **Note** : Selenium et webdriver-manager seront installés automatiquement. Le driver Chrome sera téléchargé automatiquement lors de la première utilisation.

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

**Tests avec pytest** :
```bash
python -m pytest tests/test_mytek.py
python -m pytest tests/test_tunisianet.py
```

**Tests avec logs détaillés** :
```bash
python -m pytest -s tests/test_mytek.py --log-cli-level=INFO
```

**Test du scraper Selenium Mytek** :
```bash
python test_selenium.py
```

### 🔍 Débogage et Tests

**Test spécifique du scraper Mytek avec Selenium** :
```bash
python scrapers/mytek/selenium_scraper.py
```

**Script de débogage personnalisé** :
```bash
python debug_mytek.py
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


## 🔧 Résolution de Problèmes

### Problème : "python" n'est pas reconnu sur Windows

**Solution** : Utiliser le chemin complet vers Python ou créer un alias
```powershell
# Chemin complet
& "C:\Users\Mon Pc\AppData\Local\Microsoft\WindowsApps\python.exe" main.py --site all --pages 10

# Ou créer un alias
Set-Alias python "C:\Users\Mon Pc\AppData\Local\Microsoft\WindowsApps\python.exe"
```

### Problème : Prix Mytek non extraits (résolu)

**Cause** : Mytek utilise du JavaScript pour charger dynamiquement les prix
**Solution** : Utilisation de Selenium WebDriver intégré dans le scraper

## Flux d'Exécution

### Première exécution – Tunisianet

* Insertion d'une ligne dans `produits` avec l'image principale = image du produit
* Insertion d'une ligne dans `product_caracteristiques` (si elle n'existe pas déjà) avec **main_image_url = dernière image de défilement**
* Insertion d'une ligne dans `price_history` avec le premier prix

### Première exécution – Mytek (Amélioré avec Selenium)

* **Extraction dynamique des prix** avec Selenium WebDriver
* Insertion d'une ligne dans `produits` avec l'image principale = image du produit
* Insertion d'une ligne dans `product_caracteristiques` **uniquement si elle n'existe pas déjà**
* Conservation de `product_caracteristiques.main_image_url` existant (de Tunisianet)
* Insertion d'une ligne dans `price_history` avec **prix exact extrait via JavaScript**

### Exécutions suivantes (les deux sites)

* Mise à jour de `produits.disponibilite`
* Pas de mise à jour pour `product_caracteristiques`
* Insertion d'une nouvelle ligne dans `price_history` **uniquement si le prix a changé**
* **Mytek** : Gestion automatique du WebDriver (ouverture/fermeture optimisée)
