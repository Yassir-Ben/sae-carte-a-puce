#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RODELIKA - Logiciel de gestion BDD (Compatible système hash SHA-256)"""

import mysql.connector
from mysql.connector import Error
import sys
from datetime import datetime
from tabulate import tabulate
import hashlib

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'purpledragon',
    'charset': 'utf8mb4'
}

cnx = None

# === UTILITAIRE HASH (compatible avec Lubiana) ===
def hash_pin(pin_str):
    """Hash un PIN en SHA-256 et retourne une représentation hexadécimale"""
    h = hashlib.sha256(pin_str.encode('utf-8')).digest()
    return h[:8].hex()  # 8 premiers bytes en hex

# === CONNEXION ===
def connect_db():
    global cnx
    try:
        cnx = mysql.connector.connect(**DB_CONFIG)
        if cnx.is_connected():
            print("[OK] Connexion réussie")
            return True
    except Error as e:
        print(f"[ERREUR] {e}")
    return False

def close_db():
    if cnx and cnx.is_connected():
        cnx.close()
        print("[INFO] Connexion fermée")

# === UTILITAIRES ===
def execute_query(sql, params=None, fetchall=True):
    try:
        cursor = cnx.cursor()
        cursor.execute(sql, params or ())
        result = cursor.fetchall() if fetchall else cursor.fetchone()
        cursor.close()
        return result
    except Error as e:
        print(f"[ERREUR] {e}")
        return None

def display_table(sql, headers, formatter=None, params=None):
    rows = execute_query(sql, params)
    if not rows:
        print("[INFO] Aucune donnée")
        return
    formatted = [formatter(row) for row in rows] if formatter else rows
    print(tabulate(formatted, headers=headers, tablefmt="grid"))
    print(f"\nTotal: {len(rows)} ligne(s)")

def get_input(prompt, cast=str, optional=False):
    value = input(prompt).strip()
    if not value:
        if optional:
            return None
        raise ValueError("Valeur requise")
    return cast(value)

# === MENUS ===
def print_header():
    print("\n" + "="*70)
    print("   RODELIKA - La Carotte Électronique - IUT de Vélizy")
    print("   Compatible système sécurisé SHA-256")
    print("="*70)

MENU = """
MENU PRINCIPAL
──────────────────────────────────────────────────────────────────
 1 - Liste des étudiants          6 - Rechercher étudiant
 2 - Soldes des comptes            7 - Statistiques globales
 3 - Bonus non transférés          8 - Historique opérations
 4 - Ajouter étudiant              9 - Gérer étudiant
 5 - Attribuer bonus              10 - Modifier étudiant
                                   11 - Désactiver carte
                                    0 - Quitter
──────────────────────────────────────────────────────────────────"""

# === FONCTIONS ===
def list_students():
    print("\n[LISTE DES ETUDIANTS]\n" + "-"*70)
    sql = """SELECT etu_num, etu_nom, etu_prenom, etu_email, etu_carte_active,
             DATE_FORMAT(etu_date_inscription, '%d/%m/%Y') 
             FROM Etudiant ORDER BY etu_nom, etu_prenom"""
    
    def fmt(r):
        return [r[0], r[1], r[2], r[3] or "N/A", "✓" if r[4] else "✗", r[5]]
    
    display_table(sql, ["N°", "Nom", "Prénom", "Email", "Actif", "Inscription"], fmt)

def list_balances():
    print("\n[SOLDES DES ETUDIANTS]\n" + "-"*70)
    sql = """SELECT e.etu_num, e.etu_nom, e.etu_prenom, 
             COALESCE(SUM(c.opr_montant), 0.00) as solde, 
             e.etu_carte_active
             FROM Etudiant e 
             LEFT JOIN Compte c ON e.etu_num = c.etu_num
             GROUP BY e.etu_num
             ORDER BY e.etu_nom"""
    
    rows = execute_query(sql)
    if rows:
        def fmt(r): return [r[0], r[1], r[2], f"{float(r[3]):.2f} €", "✓" if r[4] else "✗"]
        print(tabulate([fmt(r) for r in rows], 
                      headers=["N°", "Nom", "Prénom", "Solde", "Actif"], 
                      tablefmt="grid"))
        total = sum(float(r[3]) for r in rows)
        print(f"\nTotal en circulation: {total:.2f} €")
        print(f"Nombre de comptes actifs: {sum(1 for r in rows if r[4])}")

def list_bonus():
    print("\n[BONUS NON TRANSFERES]\n" + "-"*70)
    sql = """SELECT e.etu_num, e.etu_nom, e.etu_prenom,
             COALESCE(SUM(CASE WHEN c.type_operation = 'Bonus' THEN c.opr_montant ELSE 0 END), 0.00) as bonus,
             COUNT(CASE WHEN c.type_operation = 'Bonus' THEN 1 END) as nb_bonus
             FROM Etudiant e
             LEFT JOIN Compte c ON e.etu_num = c.etu_num
             GROUP BY e.etu_num
             HAVING bonus > 0
             ORDER BY bonus DESC"""
    
    def fmt(r): return [r[0], r[1], r[2], f"{float(r[3]):.2f} €", r[4]]
    display_table(sql, ["N°", "Nom", "Prénom", "Montant", "Nb ops"], fmt)
    print("\n[!] Ces bonus doivent être transférés sur les cartes via la borne")

def add_student():
    print("\n[AJOUT ETUDIANT]\n" + "-"*70)
    try:
        nom = get_input("Nom: ").upper()
        prenom = get_input("Prénom: ").title()
        email = get_input("Email (optionnel): ", optional=True)
        
        cursor = cnx.cursor()
        cursor.execute(
            "INSERT INTO Etudiant (etu_nom, etu_prenom, etu_email, etu_carte_active) VALUES (%s, %s, %s, FALSE)",
            (nom, prenom, email)
        )
        cnx.commit()
        etu_num = cursor.lastrowid
        print(f"\n[OK] Étudiant #{etu_num} ajouté: {nom} {prenom}")
        print("\n[INFO] Pour activer la carte:")
        print("  1. Utilisez Lubiana pour personnaliser la carte")
        print("  2. Le système mettra automatiquement etu_carte_active à TRUE")
        cursor.close()
    except (ValueError, Error) as e:
        print(f"[ERREUR] {e}")
        cnx.rollback()

def add_bonus():
    print("\n[ATTRIBUTION BONUS]\n" + "-"*70)
    try:
        etu_num = get_input("N° étudiant: ", int)
        
        student = execute_query(
            "SELECT etu_nom, etu_prenom, etu_carte_active FROM Etudiant WHERE etu_num = %s",
            (etu_num,), fetchall=False
        )
        
        if not student:
            print(f"[ERREUR] Aucun étudiant trouvé avec le N°{etu_num}")
            return
        
        print(f"\nÉtudiant: {student[0]} {student[1]}")
        print(f"Carte active: {'✓ Oui' if student[2] else '✗ Non'}")
        
        montant = get_input("Montant du bonus (EUR): ", float)
        if montant <= 0:
            print("[ERREUR] Le montant doit être positif")
            return
        
        libelle = get_input("Libellé: ", optional=True) or "Bonus attribué"
        localisation = get_input("Localisation (défaut: Bureau Admin): ", optional=True) or "Bureau Admin"
        
        cursor = cnx.cursor()
        cursor.execute(
            "INSERT INTO Compte (etu_num, opr_montant, opr_libelle, type_operation, opr_localisation) VALUES (%s, %s, %s, 'Bonus', %s)",
            (etu_num, montant, libelle, localisation)
        )
        cnx.commit()
        cursor.close()
        
        print(f"\n[OK] Bonus de {montant:.2f} € attribué")
        print("[!] L'étudiant doit passer à la borne pour récupérer son bonus")
        
    except (ValueError, Error) as e:
        print(f"[ERREUR] {e}")
        cnx.rollback()

def search_student():
    print("\n[RECHERCHE ETUDIANT]\n" + "-"*70)
    try:
        term = get_input("Nom ou prénom: ")
        
        sql = """SELECT e.etu_num, e.etu_nom, e.etu_prenom, e.etu_email,
                 COALESCE(SUM(c.opr_montant), 0.00) as solde, e.etu_carte_active
                 FROM Etudiant e LEFT JOIN Compte c ON e.etu_num = c.etu_num
                 WHERE e.etu_nom LIKE %s OR e.etu_prenom LIKE %s
                 GROUP BY e.etu_num ORDER BY e.etu_nom, e.etu_prenom"""
        
        pattern = f"%{term}%"
        rows = execute_query(sql, (pattern, pattern))
        
        if not rows:
            print(f"[INFO] Aucun résultat pour '{term}'")
            return
        
        print(f"\n{len(rows)} résultat(s):\n")
        def fmt(r): return [r[0], r[1], r[2], r[3] or "N/A", f"{float(r[4]):.2f} €", "✓" if r[5] else "✗"]
        print(tabulate([fmt(r) for r in rows], 
                      headers=["N°", "Nom", "Prénom", "Email", "Solde", "Actif"], 
                      tablefmt="grid"))
        
    except ValueError as e:
        print(f"[ERREUR] {e}")

def show_statistics():
    print("\n[STATISTIQUES GLOBALES]\n" + "-"*70)
    
    stats = execute_query("""
        SELECT 
            COUNT(*) as total_etudiants,
            SUM(CASE WHEN etu_carte_active = TRUE THEN 1 ELSE 0 END) as cartes_actives,
            (SELECT COALESCE(SUM(opr_montant), 0) FROM Compte WHERE type_operation = 'Bonus') as total_bonus,
            (SELECT COALESCE(SUM(ABS(opr_montant)), 0) FROM Compte WHERE opr_montant < 0) as total_depenses,
            (SELECT COALESCE(SUM(opr_montant), 0) FROM Compte WHERE type_operation = 'Recharge') as total_recharges,
            (SELECT COALESCE(SUM(opr_montant), 0) FROM Compte) as solde_global
        FROM Etudiant
    """, fetchall=False)
    
    if stats:
        print(f"Nombre total d'étudiants: {stats[0]}")
        print(f"Nombre de cartes actives: {stats[1]}")
        print(f"Total bonus attribués: {float(stats[2]):.2f} €")
        print(f"Total dépenses: {float(stats[3]):.2f} €")
        print(f"Total recharges: {float(stats[4]):.2f} €")
        print(f"\nSolde global en circulation: {float(stats[5]):.2f} €")
        
        # Statistiques par type d'opération
        print("\n" + "-"*70)
        print("Répartition par type d'opération:")
        
        type_stats = execute_query("""
            SELECT type_operation, COUNT(*) as nb_ops, 
                   COALESCE(SUM(opr_montant), 0) as total
            FROM Compte
            GROUP BY type_operation
            ORDER BY total DESC
        """)
        
        if type_stats:
            def fmt(r): return [r[0], r[1], f"{float(r[2]):.2f} €"]
            print(tabulate([fmt(r) for r in type_stats],
                          headers=["Type", "Nb ops", "Total"],
                          tablefmt="grid"))

def show_history():
    print("\n[HISTORIQUE RECENT]\n" + "-"*70)
    
    limit = get_input("Nombre d'opérations à afficher (défaut: 20): ", int, optional=True) or 20
    
    sql = """SELECT c.opr_date, e.etu_num, e.etu_nom, e.etu_prenom,
             c.type_operation, c.opr_montant, c.opr_libelle, c.opr_localisation
             FROM Compte c
             JOIN Etudiant e ON c.etu_num = e.etu_num
             ORDER BY c.opr_date DESC
             LIMIT %s"""
    
    rows = execute_query(sql, (limit,))
    
    if not rows:
        print("[INFO] Aucune opération enregistrée")
        return
    
    def fmt(r):
        date = r[0].strftime('%d/%m/%Y %H:%M')
        montant = f"{float(r[5]):+.2f} €"
        return [date, r[1], r[2], r[3], r[4], montant, r[6][:30], r[7] or "N/A"]
    
    print(tabulate([fmt(r) for r in rows], 
                  headers=["Date", "N°", "Nom", "Prénom", "Type", "Montant", "Libellé", "Lieu"],
                  tablefmt="grid"))

def manage_student():
    print("\n[GESTION ETUDIANT]\n" + "-"*70)
    try:
        etu_num = get_input("N° étudiant: ", int)
        
        student = execute_query(
            """SELECT etu_num, etu_nom, etu_prenom, etu_email, 
               etu_carte_active, etu_date_inscription FROM Etudiant WHERE etu_num = %s""",
            (etu_num,), fetchall=False
        )
        
        if not student:
            print(f"[ERREUR] Aucun étudiant N°{etu_num}")
            return
        
        print(f"\n{'='*70}")
        print(f"FICHE ETUDIANT N°{student[0]}")
        print(f"{'='*70}")
        print(f"Nom: {student[1]}")
        print(f"Prénom: {student[2]}")
        print(f"Email: {student[3] or 'Non renseigné'}")
        print(f"Carte active: {'✓ Oui' if student[4] else '✗ Non'}")
        print(f"Inscription: {student[5].strftime('%d/%m/%Y')}")
        
        solde = execute_query(
            "SELECT COALESCE(SUM(opr_montant), 0.00) FROM Compte WHERE etu_num = %s",
            (etu_num,), fetchall=False
        )
        print(f"\nSolde compte: {float(solde[0]):.2f} €")
        
        ops = execute_query(
            """SELECT opr_date, type_operation, opr_montant, opr_libelle, opr_localisation
               FROM Compte WHERE etu_num = %s ORDER BY opr_date DESC LIMIT 10""",
            (etu_num,)
        )
        
        if ops:
            print("\nDernières opérations:")
            def fmt(o): return [o[0].strftime('%d/%m/%Y %H:%M'), o[1], f"{float(o[2]):+.2f} €", o[3][:30], o[4] or "N/A"]
            print(tabulate([fmt(o) for o in ops], 
                          headers=["Date", "Type", "Montant", "Libellé", "Lieu"],
                          tablefmt="grid"))
        else:
            print("\n[INFO] Aucune opération enregistrée")
        
    except (ValueError, Error) as e:
        print(f"[ERREUR] {e}")

def modify_student():
    print("\n[MODIFICATION ETUDIANT]\n" + "-"*70)
    try:
        etu_num = get_input("N° étudiant: ", int)
        
        student = execute_query(
            "SELECT etu_num, etu_nom, etu_prenom, etu_email FROM Etudiant WHERE etu_num = %s",
            (etu_num,), fetchall=False
        )
        
        if not student:
            print(f"[ERREUR] Aucun étudiant N°{etu_num}")
            return
        
        print(f"\nÉtudiant actuel: {student[1]} {student[2]}")
        print(f"Email: {student[3] or 'Non renseigné'}")
        
        print("\nQue souhaitez-vous modifier ?")
        print("  1. Nom    2. Prénom    3. Email    0. Annuler")
        choice = get_input("Choix: ")
        
        if choice == '0':
            return
        
        cursor = cnx.cursor()
        
        if choice == '1':
            new_nom = get_input("Nouveau nom: ").upper()
            cursor.execute("UPDATE Etudiant SET etu_nom = %s WHERE etu_num = %s", (new_nom, etu_num))
            print(f"[OK] Nom modifié: {new_nom}")
        elif choice == '2':
            new_prenom = get_input("Nouveau prénom: ").title()
            cursor.execute("UPDATE Etudiant SET etu_prenom = %s WHERE etu_num = %s", (new_prenom, etu_num))
            print(f"[OK] Prénom modifié: {new_prenom}")
        elif choice == '3':
            new_email = get_input("Nouvel email (vide pour supprimer): ", optional=True)
            cursor.execute("UPDATE Etudiant SET etu_email = %s WHERE etu_num = %s", (new_email, etu_num))
            print(f"[OK] Email modifié")
        else:
            print("[ERREUR] Choix invalide")
            return
        
        cnx.commit()
        cursor.close()
        
    except (ValueError, Error) as e:
        print(f"[ERREUR] {e}")
        cnx.rollback()

def deactivate_card():
    print("\n[DESACTIVATION CARTE]\n" + "-"*70)
    try:
        etu_num = get_input("N° étudiant: ", int)
        
        student = execute_query(
            "SELECT etu_nom, etu_prenom, etu_carte_active FROM Etudiant WHERE etu_num = %s",
            (etu_num,), fetchall=False
        )
        
        if not student:
            print(f"[ERREUR] Aucun étudiant N°{etu_num}")
            return
        
        print(f"\nÉtudiant: {student[0]} {student[1]}")
        print(f"Carte actuellement: {'✓ Active' if student[2] else '✗ Inactive'}")
        
        if not student[2]:
            print("\n[INFO] La carte est déjà désactivée")
            return
        
        confirm = get_input("\nConfirmer la désactivation ? (oui/non): ").lower()
        if confirm != 'oui':
            print("[INFO] Opération annulée")
            return
        
        cursor = cnx.cursor()
        cursor.execute("UPDATE Etudiant SET etu_carte_active = FALSE WHERE etu_num = %s", (etu_num,))
        cnx.commit()
        cursor.close()
        
        print(f"\n[OK] Carte désactivée pour {student[0]} {student[1]}")
        print("[!] L'étudiant ne pourra plus utiliser sa carte")
        print("[!] Utilisez Lubiana pour réactiver ou réinitialiser la carte")
        
    except (ValueError, Error) as e:
        print(f"[ERREUR] {e}")
        cnx.rollback()

# === MAIN ===
def main():
    if not connect_db():
        print("[ERREUR] Impossible de continuer")
        sys.exit(1)
    
    print_header()
    print(datetime.now().strftime('%d/%m/%Y %H:%M:%S'))
    
    actions = {
        '1': list_students,
        '2': list_balances,
        '3': list_bonus,
        '4': add_student,
        '5': add_bonus,
        '6': search_student,
        '7': show_statistics,
        '8': show_history,
        '9': manage_student,
        '10': modify_student,
        '11': deactivate_card
    }
    
    try:
        while True:
            print(MENU)
            choice = input("\nVotre choix: ").strip()
            
            if choice == '0':
                print("\n[INFO] Fermeture de l'application")
                break
            elif choice in actions:
                actions[choice]()
            else:
                print("[ERREUR] Choix invalide")
            
            input("\n[Appuyez sur Entrée pour continuer]")
    
    except KeyboardInterrupt:
        print("\n\n[!] Interruption utilisateur")
    finally:
        close_db()
        print("Au revoir!\n")

if __name__ == '__main__':
    main()
