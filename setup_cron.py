#!/usr/bin/env python3
import os
import sys
import argparse
from crontab import CronTab

def setup_cron(hour=0, minute=0, user=None, no_selenium=False):
    """
    Configure un cronjob pour exécuter le script de scraping quotidiennement
    
    Args:
        hour (int): Heure d'exécution (0-23)
        minute (int): Minute d'exécution (0-59)
        user (str): Utilisateur pour lequel configurer le cron (None = utilisateur courant)
        no_selenium (bool): Désactiver l'utilisation de Selenium pour Mytek
    
    Returns:
        bool: True si la configuration a réussi, False sinon
    """
    try:
        # Obtenir le chemin absolu du script main.py
        script_dir = os.path.dirname(os.path.abspath(__file__))
        main_script = os.path.join(script_dir, 'main.py')
        
        # Vérifier que le script existe
        if not os.path.exists(main_script):
            print(f"Erreur: Le script {main_script} n'existe pas.")
            return False
        
        # Créer une instance de crontab pour l'utilisateur spécifié ou courant
        cron = CronTab(user=user)
        
        # Supprimer les jobs existants pour ce script
        for job in cron.find_comment('climatiseurs_scraper'):
            cron.remove(job)
        
        # Créer un nouveau job
        command = f'python3 {main_script} --site all --pages 10'
        if no_selenium:
            command += ' --no-selenium'
        
        job = cron.new(command=command)
        job.setall(minute, hour, '*', '*', '*')  # Exécution quotidienne à l'heure spécifiée
        job.set_comment('climatiseurs_scraper')
        
        print(f"Commande configurée: {command}")
        
        # Enregistrer le crontab
        cron.write()
        
        print(f"Cronjob configuré pour s'exécuter tous les jours à {hour:02d}:{minute:02d}")
        return True
    
    except Exception as e:
        print(f"Erreur lors de la configuration du cronjob: {str(e)}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Configuration du cronjob pour le scraper de climatiseurs')
    parser.add_argument('--hour', type=int, default=0, help='Heure d\'exécution (0-23)')
    parser.add_argument('--minute', type=int, default=0, help='Minute d\'exécution (0-59)')
    parser.add_argument('--user', type=str, default=None, help='Utilisateur pour lequel configurer le cron')
    
    args = parser.parse_args()
    
    # Valider les arguments
    if not 0 <= args.hour <= 23:
        print("Erreur: L'heure doit être comprise entre 0 et 23")
        return 1
    
    if not 0 <= args.minute <= 59:
        print("Erreur: La minute doit être comprise entre 0 et 59")
        return 1
    
    # Configurer le cronjob
    success = setup_cron(args.hour, args.minute, args.user)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())