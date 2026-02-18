# RODELIKA - Gestion des Cartes à Puce

## Description
Logiciel de gestion administrative pour le système de cartes à puce "La Carotte Électronique" de l'IUT de Vélizy.

## Fonctionnalités

### Consultation
- **Liste des étudiants** : Affichage complet avec statut de carte
- **Soldes** : Consultation des soldes de tous les étudiants
- **Bonus non transférés** : Étudiants ayant des bonus en attente
- **Statistiques globales** : Vue d'ensemble du système
- **Historique** : 50 dernières opérations

### Gestion
- **Ajouter un étudiant** : Création d'une nouvelle fiche
- **Attribuer un bonus** : Ajout de crédit pour récompenser un étudiant
- **Rechercher** : Recherche par nom/prénom
- **Gérer un étudiant** : Fiche détaillée avec historique

## Prérequis

### Installation des dépendances
```bash
pip install mysql-connector-python tabulate
```

### Configuration
Modifier dans le fichier `rodelika.py` :
```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',          # Votre utilisateur MySQL
    'password': 'root',      # Votre mot de passe MySQL
    'database': 'purpledragon',
    'charset': 'utf8mb4'
}
```

### Base de données
La base de données `purpledragon` doit être créée au préalable avec le script SQL fourni.

## Utilisation

### Lancement
```bash
python3 rodelika.py
```

### Menu principal
```
1  - Liste des étudiants
2  - Soldes
3  - Bonus non transférés
4  - Ajouter étudiant
5  - Attribuer bonus
6  - Rechercher
7  - Statistiques
8  - Historique
9  - Gérer étudiant
0  - Quitter
```

## Processus typiques

### Attribuer un bonus
1. Choisir option **5**
2. Entrer le numéro de l'étudiant
3. Indiquer le montant (ex: 1.00)
4. Ajouter un commentaire (raison du bonus)
5. L'étudiant doit ensuite passer à la borne de recharge

### Ajouter un nouvel étudiant
1. Choisir option **4**
2. Entrer nom, prénom, email (optionnel)
3. Noter le numéro étudiant généré
4. Personnaliser la carte avec **Lubiana**

### Consulter un étudiant
1. Choisir option **9**
2. Entrer le numéro de l'étudiant
3. Affichage : infos, solde, bonus, historique

## Notes importantes

- Les bonus attribués via Rodelika doivent être transférés sur la carte physique via la borne de recharge
- Le solde affiché représente le total en circulation (carte + bonus en attente)
- Les statistiques sont calculées en temps réel depuis la base de données

## Structure BDD utilisée

### Tables principales
- `Etudiant` : Informations des étudiants
- `Compte` : Historique de toutes les opérations
- `Type` : Types d'opérations (Bonus, Recharge, Dépense...)

### Vues
- `v_solde_etudiants` : Solde total par étudiant
- `v_bonus_non_transferes` : Bonus en attente de transfert
- `v_statistiques` : Statistiques globales
- `v_historique_recent` : 50 dernières opérations

## Dépannage

### Erreur de connexion BDD
- Vérifier que MySQL est démarré
- Vérifier les identifiants dans `DB_CONFIG`
- Vérifier que la base `purpledragon` existe

### Aucun étudiant affiché
- Vérifier que la base contient des données
- Exécuter le script SQL de création/initialisation

## Auteur
Projet IUT de Vélizy - La Carotte Électronique
