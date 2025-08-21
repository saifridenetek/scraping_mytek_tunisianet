# Scrapper Project

This project contains a web scrapper that extracts data and saves the results to a file.

## Testing Scripts

The following scripts are used to test the scrapper:

- python -m sites.mytek 
- python -m sites.tunisianet  

# Installez les dépendances
pip install -r requirements.txt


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