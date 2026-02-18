🟦 BERLICUM – Guide d’Installation et d’Utilisation

Borne de gestion et de recharge d’une carte à puce étudiante

📋 Table des Matières

Prérequis

Installation

Configuration

Utilisation

Fonctionnalités

Fonctionnement avec Lubiana et la base PurpleDragon

Notes pour la soutenance

🔧 1. Prérequis
Logiciels nécessaires

Python 3.8 ou supérieur

MySQL ou MariaDB

pip (gestionnaire de paquets Python)

Service PC/SC pour le lecteur de carte

Un lecteur compatible (ex: ACS ACR122)

Une carte à puce préprogrammée

Bibliothèques Python
pip3 install mysql-connector-python
pip3 install pyscard

📦 2. Installation
Étape 1 : Installation de la base de données PurpleDragon

J’ai utilisé la base fournie par un camarade.
Il suffit de la charger dans MySQL :

mysql -u root -p
SOURCE purpledragon.sql;


Puis vérifier :

USE purpledragon;
SHOW TABLES;


Vous devriez voir :

Compte

Etudiant

Type

v_bonus_non_transferes

v_historique_recent

v_solde_etudiants

v_statistiques

et la procédure sp_transferer_bonus

⚙️ 3. Configuration

Dans berlicum.py, modifier selon votre environnement :

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',       
    'password': 'root',  
    'database': 'purpledragon',
    'charset': 'utf8mb4'
}

🚀 4. Utilisation

Lancer la borne :

python3 berlicum.py

MENU PRINCIPAL

──────────────────────────────────────────────
1 - Afficher données carte
2 - Solde carte (PIN)
3 - Bonus non transférés (PIN)
4 - Transférer bonus → Carte (PIN)
5 - Créditer la carte (PIN)
0 - Quitter
──────────────────────────────────────────────

🎯 5. Fonctionnalités
📝 1. Afficher les données de la carte

Permet de lire les données inscrites via Lubiana : nom, prénom de l’étudiant.

💳 2. Solde carte (PIN obligatoire)

Le programme envoie une APDU pour récupérer le solde stocké directement dans la carte.

→ Vérification du PIN sur la carte, jamais dans la base.

🎁 3. Bonus non transférés (PIN)

Va chercher dans Compte les bonus avec type_operation = 'Bonus'.

🔄 4. Transférer bonus → carte (PIN)

Fonctionnement :

Appel SQL : CALL sp_transferer_bonus(etu_num)

Lecture du montant retourné

Crédit du montant sur la carte (APDU)

Mise à jour de la base

💶 5. Créditer la carte (PIN)

Recharge CB fictive :

Vérification PIN

Montant en euros

Crédit réel sur carte

Enregistrement en base (type_operation = 'Recharge')

🔐 6. Sécurité (PIN)

Le PIN est géré par la carte, pas par la base.
APDU utilisée pour vérifier :

83 01 00 00 04 <PIN>


Le programme affiche :

“PIN incorrect – tentatives restantes : X”

“Erreur carte” si SW1/SW2 ≠ 90 00

Et bloque les opérations sensibles si PIN incorrect.

Fonctions protégées :
✔ solde
✔ bonus
✔ transfert bonus
✔ recharge

🧩 7. Intégration avec Lubiana et PurpleDragon
✔️ étape 1 : Flashage de la carte (avec Lubiana)

Dans mon cas :

Ouverture de Lubiana

Définition du nom : Castafiore Bianca

Définition du PIN : 2025

Définition du PUK

Mise du solde initial

Une fois la carte personnalisée → prête pour Berlicum.

✔️ étape 2 : Base PurpleDragon

J’ai utilisé la base d’un camarade sans modification.
Elle contient déjà toutes les vues et procédures nécessaires.

✔️ étape 3 : Attribution à un étudiant

L’étudiant n°2 m’a servi de test.

Ensuite, j’ai pu :

lire solde

lire bonus

recharger la carte

transférer bonus

Tout fonctionne.

🧪 8. Démonstration (réelle)
Lecture solde (PIN OK)
Solde carte : 7.00 €

Recharge CB 1€
Crédit ajouté à la carte.
Recharge enregistrée pour l'étudiant 2 (+1.00 €).

Nouveau solde :
Solde carte : 8.00 €


Tout est cohérent carte ↔ base.

📝 Notes pour la soutenance

Points intéressants à expliquer :

Utilisation d’APDU ISO 7816 (low level)

Vérification PIN entièrement sur la carte → sécurité réelle

Interaction synchronisée entre carte et base

Procédure stockée sp_transferer_bonus

Différences entre données carte et données DB

Trois modules du système :
✔ Lubiana (personnalisation)
✔ PurpleDragon (gestion)
✔ Berlicum (borne)

🎉 Conclusion

J’ai obtenu une borne fonctionnelle permettant :

✔ lecture des données carte
✔ vérification PIN côté carte
✔ lecture du solde
✔ recharges sécurisées
✔ transfert bonus depuis la base
✔ synchronisation totale carte ↔ base

Le système est complet et prêt à être présenté.
