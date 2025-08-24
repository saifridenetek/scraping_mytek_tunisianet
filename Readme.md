# Scrapper Project

Ce projet contient un scraper web qui extrait des données sur les climatiseurs depuis différents sites e-commerce tunisiens et sauvegarde les résultats dans une base de données MySQL.

## Installation

```bash
# Installez les dépendances
pip install -r requirements.txt
```

## Utilisation

```bash
# Scraper tous les sites
python main.py

# Scraper un site spécifique
python main.py --site mytek
python main.py --site tunisianet

# Mode test (limite à 2 produits)
python main.py --test

# Télécharger et sauvegarder les images en base de données
python main.py --download-images

# Traiter les images en attente de téléchargement
python main.py --process-pending-images

# Limiter le nombre d'images à traiter
python main.py --process-pending-images --image-limit 20
```

## Scripts de test

Les scripts suivants peuvent être utilisés pour tester le scraper individuellement :

```bash
python -m sites.mytek 
python -m sites.tunisianet
```


## structure de projet
/scrapers/
├── database/
│   ├── init_database.py
│   └── setup.sql
│
├── /lib/                  # Code partagé
│   ├── normalizer.py      # Normalisation des données
│   ├── database.py        # Interactions MySQL
│   ├── logger.py         # Configuration des logs
│   └── utils.py          # Helpers communs
│
├── mytek/                 
│   ├── scraper.py         # Scraping spécifique Mytek
│   └── config.py          # URLs, sélecteurs Mytek
│
├── tunisianet/
│   ├── scraper.py         # Scraping spécifique Tunisianet
│   └── config.py         # URLs, sélecteurs Tunisianet
│
├── main.py               # Point d'entrée
└── requirements.txt


1- Installer l'extension VS Code : MySQL par Jun Han

1.1- Vérification des ports MYSQL Sur Windows
> netstat -ano | findstr :55555

2- Lancement de base de données en local 
> cd /D C:\Apps\mysql\bin
> mysqld --defaults-file="C:\\Apps\\mysql\\config.ini"
> mysql -u root -p --host=localhost --port=55555
> mysql> create database mybd;

3- Exécution du script
> python database/init_database.py

4- Vérification des tables créées
> SHOW TABLES;


# tester le scrapper seul 
> python -m sites.tunisianet.scraper

# Mode développement (verbose)
python main.py --env dev

# Mode production (seulement les logs importants)
python main.py --env prod

# Scraper seulement Mytek
python main.py --site mytek

# Mode test (2 produits par site)
python main.py --test

# Scraper seulement Tunisianet en production
python main.py --site tunisianet --env prod