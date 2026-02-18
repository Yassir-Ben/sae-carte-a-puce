# 🖥️ Lubiana CLI - Interface de Personnalisation

Application Python en ligne de commande pour gérer et personnaliser les cartes à puce avec intégration MySQL.

---

## 📋 Description

Lubiana CLI est une interface interactive qui permet de :

- 🔧 **Personnaliser** les cartes à puce (nom, PIN, PUK)
- 💰 **Gérer** le porte-monnaie électronique
- 👥 **Synchroniser** avec une base de données étudiants
- 🔓 **Débloquer** les cartes verrouillées
- 📊 **Consulter** l'historique des opérations
- ♻️ **Réinitialiser** les cartes pour réutilisation

---

## 🚀 Installation

### Prérequis

- **Python 3.6+** installé
- **Lecteur de cartes à puce** compatible PC/SC
- **MySQL Server** en fonctionnement
- **Carte à puce** programmée avec le firmware Rubrovitamin

### Installation des dépendances

```bash
pip install pyscard mysql-connector-python
```

Sous Linux, installer les bibliothèques PC/SC :
```bash
# Ubuntu/Debian
sudo apt-get install pcscd libpcsclite-dev python3-pyscard

# Fedora/RHEL
sudo dnf install pcsc-lite pcsc-lite-devel python3-pyscard
```

---

## ⚙️ Configuration

### Base de données MySQL

Créez la base de données et les tables :

```sql
CREATE DATABASE purpledragon;
USE purpledragon;

CREATE TABLE Etudiant (
    etu_num INT AUTO_INCREMENT PRIMARY KEY,
    etu_nom VARCHAR(50) NOT NULL,
    etu_prenom VARCHAR(50) NOT NULL,
    etu_email VARCHAR(100),
    etu_carte_active BOOLEAN DEFAULT FALSE,
    etu_pin VARCHAR(4),
    etu_date_inscription TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Compte (
    opr_num INT AUTO_INCREMENT PRIMARY KEY,
    etu_num INT NOT NULL,
    opr_montant DECIMAL(10,2) NOT NULL,
    opr_libelle VARCHAR(200),
    type_operation VARCHAR(50),
    opr_localisation VARCHAR(100),
    opr_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (etu_num) REFERENCES Etudiant(etu_num)
);
```

### Configuration du script

Modifiez les paramètres de connexion dans le fichier Python :

```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'votre_mot_de_passe',  # ⚠️ Changez ceci
    'database': 'purpledragon',
    'charset': 'utf8mb4'
}
```

---

## 🎯 Utilisation

### Démarrage

```bash
python lubiana.py
```

### Menu Principal

```
======================================================================
   LUBIANA - Système de gestion des cartes à puce
   Version 1.0
======================================================================

----------------------------------------------------------------------
  MENU PRINCIPAL
----------------------------------------------------------------------

  [Informations]
    1. Afficher version         2. Lire données carte

  [Configuration]
    3. Attribuer nom            4. Définir PIN
    5. Définir PUK              6. Crédit initial

  [Consultation]
    7. Consulter solde          8. État sécurité
    11. Consulter base données

  [Opérations avancées]
    9. Personnalisation complète
    10. Déverrouiller carte
    12. Remise à zéro carte

  [Système]
    0. Quitter
```

---

## 📝 Fonctionnalités Détaillées

### 1. Afficher Version
Lit et affiche la version du firmware de la carte.

```
Commande APDU: 81 00 00 00 04
Retour: "1.00"
```

### 2. Lire Données Carte
Affiche le nom du titulaire stocké sur la carte.

```
Titulaire: Dupont Jean
```

### 3. Attribuer Nom
Enregistre le nom et prénom du titulaire (max 32 caractères).

```
Nom prénom (ex: Dupont Jean): Martin Sophie
[OK] Attribution
```

Propose automatiquement l'enregistrement en base de données.

### 4. Définir PIN
Configure le code PIN à 4 chiffres.

```
Nouveau PIN (4 chiffres): 1234
[IMPORTANT] PIN défini: 1234
Conservez ce code en lieu sûr
```

### 5. Définir PUK
Configure le code PUK à 8 chiffres (pour déblocage).

```
Nouveau PUK (8 chiffres): 12345678
[IMPORTANT] PUK défini: 12345678
Ce code permet de débloquer la carte
```

### 6. Crédit Initial
Ajoute 1.00 EUR de bonus d'inscription.

```
[OK] Montant crédité: 1.00 EUR
Solde bonus d'inscription
```

### 7. Consulter Solde
Affiche le solde actuel de la carte.

```
Solde actuel: 15.50 EUR
```

### 8. État Sécurité
Vérifie l'état de verrouillage et les tentatives restantes.

```
État carte: DÉVERROUILLÉE
Tentatives PIN restantes: 3/3
```

### 9. Personnalisation Complète ⭐
**Opération recommandée** : Configure entièrement une carte vierge en une seule fois.

Étapes automatiques :
1. Attribution du nom
2. Définition du PIN
3. Définition du PUK
4. Crédit initial de 1.00 EUR
5. Enregistrement en base de données
6. Création de l'opération de crédit initial

```
Nom prénom: Dubois Alice
PIN (4 chiffres): 5678
PUK (8 chiffres): 87654321
Email (optionnel): alice.dubois@example.com

======================================================================
   PERSONNALISATION TERMINÉE
======================================================================

  Numéro étudiant: 42
  Nom: Dubois Alice
  PIN: 5678 (à remettre au titulaire)
  PUK: 87654321 (à conserver précieusement)
  Solde initial: 1.00 EUR

  La carte est prête à l'emploi
```

### 10. Déverrouiller Carte
Débloque une carte verrouillée après 3 échecs de PIN.

```
La carte est actuellement verrouillée
Entrez le PUK (8 chiffres): 12345678

[OK] Carte déverrouillée avec succès
Tentatives restantes: 3/3
Base de données synchronisée

Définir un nouveau PIN ? (o/n): o
```

### 11. Consulter Base Données
Affiche toutes les informations BDD de l'étudiant.

```
Numéro étudiant: 42
Nom complet: Dubois Alice
Email: alice.dubois@example.com
Date inscription: 2024-12-04 14:30:22
Carte active: OUI
Solde compte: 25.50 EUR

Dernières opérations:
------------------------------------------------------------------
  2024-12-04 14:35:10 | Rechargement | +20.00 EUR | Borne RU
  2024-12-04 12:20:45 | Débit        |  -3.50 EUR | Cafétéria
  2024-12-03 18:15:30 | Débit        |  -2.00 EUR | Photocopies
  2024-12-03 12:00:00 | Rechargement | +10.00 EUR | Bureau Admin
  2024-12-02 10:30:22 | Initial      |  +1.00 EUR | Bonus initial
```

### 12. Remise à Zéro Carte
Efface toutes les données et remet la carte à l'état d'usine.

⚠️ **ATTENTION** : Opération irréversible !

```
[ATTENTION] Cette opération effacera TOUTES les données:
  - Nom du titulaire
  - Solde électronique
  - Codes PIN et PUK (retour valeurs par défaut)
  - Débloquera la carte si elle est verrouillée

Confirmer la remise à zéro ? (oui/non): oui

[INFO] Carte désactivée dans la base de données
[OK] Carte remise à zéro avec succès

Valeurs par défaut:
  PIN: 0000
  PUK: 00000000
  Solde: 0.00 EUR
  Nom: [Vide]

La carte peut être reprogrammée
```

---

## 🔐 Sécurité

### Gestion PIN
- **3 tentatives** maximum avant verrouillage
- Réinitialisation automatique à 3 après vérification correcte
- Stockage en BDD pour traçabilité

### Gestion PUK
- Code de déblocage unique
- Permet de déverrouiller après 3 échecs PIN
- Tentatives illimitées (à améliorer dans le firmware)

### Protection BDD
- Désactivation automatique de la carte en BDD lors du reset
- Synchronisation de l'état lors du déblocage
- Traçabilité complète des opérations

---

## 📊 Structure Base de Données

### Table Etudiant
```sql
etu_num             INT           Identifiant unique
etu_nom             VARCHAR(50)   Nom de famille
etu_prenom          VARCHAR(50)   Prénom(s)
etu_email           VARCHAR(100)  Email (optionnel)
etu_carte_active    BOOLEAN       État de la carte
etu_pin             VARCHAR(4)    PIN (stockage pour info)
etu_date_inscription TIMESTAMP    Date de création
```

### Table Compte
```sql
opr_num             INT           ID opération
etu_num             INT           Référence étudiant
opr_montant         DECIMAL(10,2) Montant (+/-)
opr_libelle         VARCHAR(200)  Description
type_operation      VARCHAR(50)   Type (Initial, Rechargement, Débit...)
opr_localisation    VARCHAR(100)  Lieu de l'opération
opr_date            TIMESTAMP     Date/heure
```

---

## 🐛 Dépannage

### Erreur "Aucun lecteur détecté"
```bash
# Vérifier le service PC/SC
sudo systemctl status pcscd
sudo systemctl start pcscd

# Lister les lecteurs
pcsc_scan
```

### Erreur "Aucune carte insérée"
- Vérifiez que la carte est bien insérée
- Essayez de retirer et réinsérer la carte
- Vérifiez avec `pcsc_scan`

### Erreur de connexion BDD
- Vérifiez que MySQL est démarré
- Contrôlez les identifiants dans `DB_CONFIG`
- Testez la connexion : `mysql -u root -p purpledragon`

### Carte verrouillée
- Utilisez l'option **10. Déverrouiller carte**
- Entrez le PUK correct (par défaut : `00000000`)
- Si PUK perdu, utilisez **12. Remise à zéro** (efface tout)

---

## 📈 Workflow Typique

### Nouvelle carte étudiante
1. Insérer une carte vierge
2. Menu **9. Personnalisation complète**
3. Renseigner nom, PIN, PUK, email
4. Remettre la carte + PIN à l'étudiant
5. Conserver le PUK dans un coffre

### Carte perdue puis retrouvée
1. Menu **8. État sécurité** → vérifier si verrouillée
2. Si verrouillée : **10. Déverrouiller** avec PUK
3. **4. Définir nouveau PIN**
4. Remettre au propriétaire

### Carte à recycler
1. Menu **12. Remise à zéro carte**
2. Vérifier désactivation en BDD
3. Carte prête pour nouvelle personnalisation
