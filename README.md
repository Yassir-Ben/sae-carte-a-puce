Projet Carte à Puce — README

Description du projet

Ce dépôt contient plusieurs implémentations liées à un système de carte à puce et à ses services associés.
On y trouve :
	•	Plusieurs projets indépendants (RubroVitamin, Lubiana, Rodelika, etc.)
	•	Une base de données SQL
	•	Des scripts Python
	•	Des prototypes nécessitant restructuration et nettoyage

Le but principal :
  Gérer diverses fonctionnalités de carte à puce, incluant potentiellement PIN/PUK et plusieurs systèmes annexes propres à chaque application.

  Structure du dépôt

Carte-puce-main/
├── README.md                                 # (ce fichier)
│
├── rubrovitamin/                             # Projet RubroVitamin (fonctionnel)
│
├── lubiana/                                  # Projet Lubiana (version fonctionnelle)
│
├── rodelika/                                 # Code Python avec gestion BDD
│
├── berlicum/                                 # Application locale 
│
├── lunar-white/                              # Machine à café
│
└── sql/                                      # Base de données

Projets fonctionnels

	•	RubroVitamin : fonctionne
	•	lubiana : fonctionne
	•	rodelika : fonctionne
	•	berlicum : fonctionne
	•	lunar-white : fonctionne
	
Installation & exécution

Python – Environnements & dépendances

Certains scripts Python (notamment rodelika.py) nécessitent mysql-connector-python.

➤ Installation (Linux)
sudo apt install python3-full python3-venv
python3 -m venv venv
source venv/bin/activate
pip install mysql-connector-python
python3 rodelika.py

Base de données

La base SQL se trouve dans le dossier :
/BDD
Importer le fichier .sql dans MySQL / MariaDB avant d’utiliser les modules connectés à la BDD.
