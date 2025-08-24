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
│   ├── models/
│   │   ├── __init__.py
│   │   └── product_db.py
│   ├── init_database.py
│   └── setup.sql
├── scrapers/
│   ├── mytek/
│   │   ├── __init__.py
│   │   └── scraper.py
│   ├── tunisianet/
│   │   ├── __init__.py
│   │   └── scraper.py
│   └── __init__.py
├── tests/
│   ├── __init__.py
│   ├── test_mytek_scraper.py
│   ├── test_product_db.py
│   └── test_tunisianet_scraper.py
├── main.py
├── setup_cron.py
└── README.md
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

Options disponibles :
- `--site` : Site à scraper (tunisianet, mytek, all)
- `--pages` : Nombre maximum de pages à scraper par site
- `--host` : Hôte MySQL (défaut: localhost)
- `--port` : Port MySQL (défaut: 55555)
- `--user` : Utilisateur MySQL (défaut: root)
- `--password` : Mot de passe MySQL
- `--database` : Nom de la base de données (défaut: climatiseurs_db)

### Modes d'exécution

Plusieurs modes d'exécution sont disponibles :

#### Mode développement (tous les sites)
```bash
python main.py --dev
```

#### Mode production (tous les sites)
```bash
python main.py
```

#### Mode site spécifique
```bash
python main.py --site tunisianet
python main.py --site mytek
```

#### Mode test (sans sauvegarde en base de données)
```bash
python main.py --test
```

### Utilisation du scraper Selenium pour Mytek

Si le scraper standard de Mytek ne fonctionne pas en raison des protections anti-scraping, vous pouvez utiliser le scraper basé sur Selenium :

1. Installez les dépendances nécessaires :
```bash
python setup_selenium.py
```

2. Le script principal utilise automatiquement le scraper Selenium pour Mytek. Si vous souhaitez désactiver cette fonctionnalité :
```bash
python main.py --site mytek --no-selenium
```

### Tests individuels des scrapers

```bash
python -m scrapers.tunisianet.scraper
python -m scrapers.mytek.scraper
```

### Configuration du Cronjob

Pour configurer un cronjob qui exécutera automatiquement le scraper :

```bash
python setup_cron.py --hour 2 --minute 30
```

Options disponibles :
- `--hour` : Heure d'exécution (0-23)
- `--minute` : Minute d'exécution (0-59)
- `--user` : Utilisateur pour lequel configurer le cron (optionnel)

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

## Tests

Pour exécuter les tests unitaires :

```bash
python -m unittest discover tests
```