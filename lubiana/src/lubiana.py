#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lubiana - Personnalisation des cartes à puce avec hash SHA-256 (Version corrigée)"""

import smartcard.System as scardsys
import smartcard.util as scardutil
import smartcard.Exceptions as scardexcp
import mysql.connector
import hashlib
import sys


DB_CONFIG = {
    'host': 'localhost', 
    'user': 'root',
    'password': 'root', 
    'database': 'purpledragon',
    'charset': 'utf8mb4'
}

conn_reader = None
db_conn = None

# Tailles des hash
PIN_SIZE = 8   # SHA-256 tronqué à 8 bytes
PUK_SIZE = 16  # SHA-256 tronqué à 16 bytes

# === FONCTIONS DE HASH ===
def hash_pin(pin_str):
    """Hash un PIN en SHA-256 et retourne les 8 premiers bytes"""
    h = hashlib.sha256(pin_str.encode('utf-8')).digest()
    return list(h[:PIN_SIZE])

def hash_puk(puk_str):
    """Hash un PUK en SHA-256 et retourne les 16 premiers bytes"""
    h = hashlib.sha256(puk_str.encode('utf-8')).digest()
    return list(h[:PUK_SIZE])

# === BDD ===
def connect_db():
    global db_conn
    try:
        db_conn = mysql.connector.connect(**DB_CONFIG)
        if db_conn.is_connected():
            print("[OK] Base de donnees connectee")
            return True
    except Exception as e:
        print(f"[ERREUR] BDD: {e}")
    return False

def exec_sql(sql, params=None, commit=False):
    try:
        cursor = db_conn.cursor()
        cursor.execute(sql, params or ())
        result = cursor.lastrowid if commit else cursor.fetchone()
        if commit: db_conn.commit()
        cursor.close()
        return result
    except Exception as e:
        print(f"[ERREUR] SQL: {e}")
        if commit: db_conn.rollback()
        return None

# === CARTE ===
def init_card():
    global conn_reader
    try:
        readers = scardsys.readers()
        if not readers:
            print("[ERREUR] Aucun lecteur detecte")
            return False
        conn_reader = readers[0].createConnection()
        conn_reader.connect()
        print(f"[OK] Lecteur connecte - ATR: {scardutil.toHexString(conn_reader.getATR())}")
        return True
    except scardexcp.NoCardException:
        print("[ERREUR] Aucune carte inseree")
        return False
    except Exception as e:
        print(f"[ERREUR] {e}")
        return False

def send_apdu(apdu, op="Operation"):
    try:
        data, sw1, sw2 = conn_reader.transmit(apdu)
        if sw1 == 0x6c and len(apdu) >= 5:
            apdu[4] = sw2
            data, sw1, sw2 = conn_reader.transmit(apdu)
        
        if sw1 == 0x90 and sw2 == 0x00:
            print(f"[OK] {op}")
            return data, True
        elif sw1 == 0x63:
            print(f"[WARN] {op} - Tentatives restantes: {sw2}")
            return data, False
        elif sw1 == 0x69 and sw2 == 0x82:
            print(f"[ERREUR] Carte verrouillee (PIN epuise)")
            return data, False
        elif sw1 == 0x69 and sw2 == 0x83:
            print(f"[ERREUR] Carte bloquee definitivement (PUK epuise)")
            return data, False
        print(f"[WARN] {op} - sw1:{sw1:02X} sw2:{sw2:02X}")
        return data, False
    except Exception as e:
        print(f"[ERREUR] {e}")
        return None, False

def read_name():
    data, ok = send_apdu([0x81, 0x02, 0x00, 0x00, 0x00], "Lecture nom")
    return "".join(chr(e) for e in data if e != 0).strip() if ok and data else None

def update_db_card_status(active=True):
    """Met à jour l'état de la carte dans la BDD"""
    if not db_conn or not db_conn.is_connected():
        return False
    nom_carte = read_name()
    if not nom_carte:
        return False
    parts = nom_carte.split()
    if len(parts) < 2:
        return False
    result = exec_sql("UPDATE Etudiant SET etu_carte_active = %s WHERE etu_nom = %s AND etu_prenom = %s",
                      (active, parts[0], " ".join(parts[1:])), commit=True)
    return result is not None

# === FONCTIONS MENU ===
def print_header(title):
    width = 70
    print("\n" + "=" * width)
    print(f"   {title}")
    print("=" * width)

def print_version():
    print_header("INFORMATION VERSION")
    data, ok = send_apdu([0x81, 0x00, 0x00, 0x00, 0x04], "Version")
    if ok and data:
        version = ''.join(chr(e) for e in data)
        print(f"\n  Version firmware: {version}")
        print(f"  Protocole: T=0")
        print(f"  Securite: PIN/PUK avec hash SHA-256")
    print("\n" + "-" * 70)

def print_data():
    print_header("DONNEES CARTE")
    nom = read_name()
    print(f"\n  Titulaire: {nom if nom else '[Carte vierge]'}")
    print("\n" + "-" * 70)

def assign_card(nom=None):
    print_header("ATTRIBUTION CARTE")
    if not nom:
        nom = input("\n  Nom prenom (ex: Dupont Jean): ").strip()
    if not nom or len(nom) > 32:
        print("\n  [ERREUR] Nom invalide (max 32 caracteres)")
        return False
    
    apdu = [0x81, 0x01, 0x00, 0x00, len(nom)] + [ord(c) for c in nom]
    _, ok = send_apdu(apdu, "Attribution")
    
    if ok and db_conn and input("\n  Enregistrer en base de donnees ? (o/n): ").lower() == 'o':
        parts = nom.split()
        if len(parts) >= 2:
            existing = exec_sql("SELECT etu_num FROM Etudiant WHERE etu_nom = %s AND etu_prenom = %s",
                               (parts[0], " ".join(parts[1:])))
            if existing:
                exec_sql("UPDATE Etudiant SET etu_carte_active = TRUE WHERE etu_num = %s", (existing[0],), commit=True)
                print(f"  [OK] Etudiant N°{existing[0]} active")
            else:
                email = input("  Email (optionnel): ").strip() or None
                etu_num = exec_sql("INSERT INTO Etudiant (etu_nom, etu_prenom, etu_email, etu_carte_active) VALUES (%s, %s, %s, TRUE)",
                                  (parts[0], " ".join(parts[1:]), email), commit=True)
                if etu_num: print(f"  [OK] Etudiant N°{etu_num} cree")
    print("\n" + "-" * 70)
    return ok

def define_pin(pin=None):
    print_header("DEFINITION CODE PIN")
    if not pin:
        pin = input("\n  Nouveau PIN (4 chiffres): ").strip()
    if len(pin) != 4 or not pin.isdigit():
        print("\n  [ERREUR] PIN invalide (4 chiffres requis)")
        return False
    
    # Hash du PIN avant envoi
    pin_hashed = hash_pin(pin)
    
    apdu = [0x83, 0x03, 0x00, 0x00, PIN_SIZE] + pin_hashed
    _, ok = send_apdu(apdu, "Definition PIN")
    
    if ok:
        print(f"\n  [IMPORTANT] PIN defini: {pin} (a remettre au titulaire)")
        print(f"  Le PIN est stocke sous forme hashee (SHA-256)")
        print(f"  Conservez ce code en lieu sur")
    print("\n" + "-" * 70)
    return ok

def define_puk(puk=None):
    print_header("DEFINITION CODE PUK")
    if not puk:
        puk = input("\n  Nouveau PUK (8 chiffres): ").strip()
    if len(puk) != 8 or not puk.isdigit():
        print("\n  [ERREUR] PUK invalide (8 chiffres requis)")
        return False
    
    # Hash du PUK avant envoi
    puk_hashed = hash_puk(puk)
    
    apdu = [0x83, 0x04, 0x00, 0x00, PUK_SIZE] + puk_hashed
    _, ok = send_apdu(apdu, "Definition PUK")
    
    if ok:
        print(f"\n  [IMPORTANT] PUK defini: {puk} (a conserver precieusement)")
        print(f"  Le PUK est stocke sous forme hashee (SHA-256)")
        print(f"  Ce code permet de debloquer la carte")
    print("\n" + "-" * 70)
    return ok

def credit_initial():
    print_header("CREDIT INITIAL")
    # 1.00 EUR = 100 centimes = 0x0064
    _, ok = send_apdu([0x82, 0x02, 0x00, 0x00, 0x02, 0x00, 0x64], "Credit 1.00 EUR")
    if ok:
        print("\n  [OK] Montant credite: 1.00 EUR")
        print("  Solde bonus d'inscription")
    print("\n" + "-" * 70)
    return ok

def read_balance():
    print_header("CONSULTATION SOLDE")
    data, ok = send_apdu([0x82, 0x01, 0x00, 0x00, 0x02], "Lecture solde")
    if ok and data and len(data) >= 2:
        solde = ((data[0] << 8) | data[1]) / 100.0
        print(f"\n  Solde actuel: {solde:.2f} EUR")
        print(f"  ({(data[0] << 8) | data[1]} centimes)")
        print("\n" + "-" * 70)
        return solde
    print("\n  [ERREUR] Impossible de lire le solde")
    print("\n" + "-" * 70)
    return None

def read_state():
    print_header("ETAT SECURITE")
    # CORRIGÉ: demander 3 bytes au lieu de 2
    data, ok = send_apdu([0x83, 0x05, 0x00, 0x00, 0x03], "Lecture etat")
    if ok and data and len(data) >= 3:
        status = "VERROUILLEE" if data[0] else "DEVERROUILLEE"
        print(f"\n  Etat carte: {status}")
        print(f"  Tentatives PIN restantes: {data[1]}/3")
        print(f"  Tentatives PUK restantes: {data[2]}/10")  # CORRIGÉ: utilise data[2]
        if data[0]:
            print("\n  [!] Carte bloquee - Utilisez le PUK pour debloquer")
        if data[2] == 0:
            print("\n  [!!!] CARTE BLOQUEE DEFINITIVEMENT (PUK epuise)")
    print("\n" + "-" * 70)

def unlock_card():
    print_header("DEVERROUILLAGE CARTE")
    data, ok = send_apdu([0x83, 0x05, 0x00, 0x00, 0x03], "Verification etat")
    
    if not ok or not data or not data[0]:
        print("\n  [INFO] La carte n'est pas verrouillee")
        print("\n" + "-" * 70)
        return
    
    print("\n  La carte est actuellement verrouillee")
    print(f"  Tentatives PUK restantes: {data[2]}/10")
    
    if data[2] == 0:
        print("\n  [ERREUR] Carte bloquee definitivement (PUK epuise)")
        print("\n" + "-" * 70)
        return
    
    puk = input("\n  Entrez le PUK (8 chiffres): ").strip()
    if len(puk) != 8 or not puk.isdigit():
        print("\n  [ERREUR] PUK invalide")
        print("\n" + "-" * 70)
        return
    
    # Hash du PUK avant envoi
    puk_hashed = hash_puk(puk)
    
    apdu = [0x83, 0x02, 0x00, 0x00, PUK_SIZE] + puk_hashed
    _, ok = send_apdu(apdu, "Verification PUK")
    
    if not ok:
        data2, _ = send_apdu([0x83, 0x05, 0x00, 0x00, 0x03], "Lecture etat")
        if data2 and len(data2) >= 3:
            print(f"\n  Tentatives PUK restantes: {data2[2]}/10")
        print("\n" + "-" * 70)
        return
    
    data, ok = send_apdu([0x83, 0x05, 0x00, 0x00, 0x03], "Verification etat final")
    if ok and data and not data[0]:
        print(f"\n  [OK] Carte deverrouillee avec succes")
        print(f"  Tentatives PIN: {data[1]}/3")
        print(f"  Tentatives PUK: {data[2]}/10")
        if update_db_card_status(True):
            print("  Base de donnees synchronisee")
        if input("\n  Definir un nouveau PIN ? (o/n): ").lower() == 'o':
            define_pin()
    print("\n" + "-" * 70)

def verify_pin_test():
    print_header("TEST VERIFICATION PIN")
    pin = input("\n  Entrez le PIN à tester (4 chiffres): ").strip()
    if len(pin) != 4 or not pin.isdigit():
        print("\n  [ERREUR] PIN invalide")
        print("\n" + "-" * 70)
        return
    
    pin_hashed = hash_pin(pin)
    apdu = [0x83, 0x01, 0x00, 0x00, PIN_SIZE] + pin_hashed
    _, ok = send_apdu(apdu, "Verification PIN")
    
    if ok:
        print("\n  [OK] PIN correct")
    else:
        data, _ = send_apdu([0x83, 0x05, 0x00, 0x00, 0x03], "Lecture etat")
        if data and len(data) >= 3:
            print(f"\n  Tentatives restantes: {data[1]}/3")
    print("\n" + "-" * 70)

def consult_bdd():
    print_header("CONSULTATION BASE DE DONNEES")
    if not db_conn or not db_conn.is_connected():
        print("\n  [ERREUR] Base de donnees indisponible")
        print("\n" + "-" * 70)
        return
    
    nom_carte = read_name()
    if not nom_carte:
        print("\n  [ERREUR] Impossible de lire la carte")
        print("\n" + "-" * 70)
        return
    
    parts = nom_carte.split()
    if len(parts) < 2:
        print("\n  [ERREUR] Format nom invalide sur la carte")
        print("\n" + "-" * 70)
        return
    
    result = exec_sql("SELECT etu_num, etu_email, etu_date_inscription, etu_carte_active FROM Etudiant WHERE etu_nom = %s AND etu_prenom = %s",
                      (parts[0], " ".join(parts[1:])))
    if not result:
        print("\n  [ERREUR] Etudiant non trouve dans la base")
        print("\n" + "-" * 70)
        return
    
    etu_num, email, date_insc, actif = result
    solde = exec_sql("SELECT COALESCE(SUM(opr_montant), 0.00) FROM Compte WHERE etu_num = %s", (etu_num,))
    
    print(f"\n  Numero etudiant: {etu_num}")
    print(f"  Nom complet: {nom_carte}")
    print(f"  Email: {email or '[Non renseigne]'}")
    print(f"  Date inscription: {date_insc}")
    print(f"  Carte active: {'OUI' if actif else 'NON'}")
    print(f"  Solde compte: {float(solde[0]):.2f} EUR" if solde else "  Solde compte: 0.00 EUR")
    
    cursor = db_conn.cursor()
    cursor.execute("SELECT opr_date, type_operation, opr_montant, opr_libelle FROM Compte WHERE etu_num = %s ORDER BY opr_date DESC LIMIT 5", (etu_num,))
    ops = cursor.fetchall()
    cursor.close()
    
    if ops:
        print("\n  Dernieres operations:")
        print("  " + "-" * 66)
        for date, type_op, montant, lib in ops:
            print(f"    {date} | {type_op:12s} | {montant:6.2f} EUR | {lib}")
    print("\n" + "-" * 70)

def reset_card():
    print_header("REMISE A ZERO CARTE")
    print("\n  [ATTENTION] Cette operation effacera TOUTES les donnees:")
    print("    - Nom du titulaire")
    print("    - Solde electronique")
    print("    - Codes PIN et PUK (retour valeurs par defaut: 0000 / 00000000)")
    print("    - Debloquera la carte si elle est verrouillee")
    
    confirm = input("\n  Confirmer la remise a zero ? (oui/non): ").strip().lower()
    if confirm != 'oui':
        print("\n  Operation annulee")
        print("\n" + "-" * 70)
        return
    
    if db_conn:
        nom_carte = read_name()
        if nom_carte:
            parts = nom_carte.split()
            if len(parts) >= 2:
                exec_sql("UPDATE Etudiant SET etu_carte_active = FALSE WHERE etu_nom = %s AND etu_prenom = %s",
                        (parts[0], " ".join(parts[1:])), commit=True)
                print("\n  [INFO] Carte desactivee dans la base de donnees")
    
    _, ok = send_apdu([0x81, 0x09, 0x00, 0x00, 0x00], "Reset complet")
    
    if ok:
        print("\n  [OK] Carte remise a zero avec succes")
        print("\n  Valeurs par defaut:")
        print("    PIN: 0000")
        print("    PUK: 00000000")
        print("    Solde: 0.00 EUR")
        print("    Nom: [Vide]")
        print("\n  La carte peut etre reprogrammee")
    else:
        print("\n  [ERREUR] Echec de la remise a zero")
    
    print("\n" + "-" * 70)

def full_setup():
    print_header("PERSONNALISATION COMPLETE")
    print("\n  Cette procedure configure entierement une carte vierge:")
    print("    1. Attribution du nom")
    print("    2. Definition du PIN (hash SHA-256)")
    print("    3. Definition du PUK (hash SHA-256)")
    print("    4. Credit initial de 1.00 EUR")
    print("    5. Enregistrement en base de donnees")
    
    if input("\n  Continuer ? (o/n): ").lower() != 'o':
        print("\n  Operation annulee")
        print("\n" + "-" * 70)
        return
    
    nom = input("\n  Nom prenom: ").strip()
    if not nom or len(nom) > 32 or len(nom.split()) < 2:
        print("\n  [ERREUR] Nom invalide")
        print("\n" + "-" * 70)
        return
    
    parts = nom.split()
    if not assign_card(nom): return
    
    pin = input("\n  PIN (4 chiffres): ").strip()
    if not define_pin(pin): return
    
    puk = input("\n  PUK (8 chiffres): ").strip()
    if not define_puk(puk): return
    
    if not credit_initial(): return
    
    if db_conn:
        existing = exec_sql("SELECT etu_num FROM Etudiant WHERE etu_nom = %s AND etu_prenom = %s",
                           (parts[0], " ".join(parts[1:])))
        if existing:
            etu_num = existing[0]
            exec_sql("UPDATE Etudiant SET etu_carte_active = TRUE WHERE etu_num = %s", (etu_num,), commit=True)
        else:
            email = input("\n  Email (optionnel): ").strip() or None
            etu_num = exec_sql("INSERT INTO Etudiant (etu_nom, etu_prenom, etu_email, etu_carte_active) VALUES (%s, %s, %s, TRUE)",
                              (parts[0], " ".join(parts[1:]), email), commit=True)
        
        exec_sql("INSERT INTO Compte (etu_num, opr_montant, opr_libelle, type_operation, opr_localisation) VALUES (%s, 1.00, 'Bonus initial inscription', 'Initial', 'Bureau Admin')",
                (etu_num,), commit=True)
    
    data, _ = send_apdu([0x82, 0x01, 0x00, 0x00, 0x02], "Lecture solde")
    solde = ((data[0] << 8) | data[1]) / 100.0 if data and len(data) >= 2 else 0.0
    
    print_header("PERSONNALISATION TERMINEE")
    print(f"\n  Numero etudiant: {etu_num if db_conn else 'N/A'}")
    print(f"  Nom: {nom}")
    print(f"  PIN: {pin} (a remettre au titulaire)")
    print(f"  PUK: {puk} (a conserver precieusement)")
    print(f"  Solde initial: {solde:.2f} EUR")
    print("\n  [SECURITE] PIN/PUK stockes sous forme hashee (SHA-256)")
    print("  La carte est prete a l'emploi")
    print("\n" + "-" * 70)

# === MAIN ===
def main():
    if not init_card():
        print("[ERREUR] Impossible de se connecter au lecteur ou carte absente")
        sys.exit(1)
    
    if not connect_db():
        print("[WARN] Base de donnees indisponible - Fonctions limitees")
    
    print("\n" + "=" * 70)
    print("   LUBIANA - Systeme de gestion des cartes a puce")
    print("   Version 2.0 - Securite renforcee (SHA-256)")
    print("=" * 70)
    
    menu = {
        '1': print_version,
        '2': print_data,
        '3': assign_card,
        '4': define_pin,
        '5': define_puk,
        '6': credit_initial,
        '7': read_balance,
        '8': read_state,
        '9': full_setup,
        '10': unlock_card,
        '11': consult_bdd,
        '12': reset_card,
        '13': verify_pin_test
    }
    
    try:
        while True:
            print("\n" + "-" * 70)
            print("  MENU PRINCIPAL")
            print("-" * 70)
            print("\n  [Informations]")
            print("    1. Afficher version         2. Lire donnees carte")
            print("\n  [Configuration]")
            print("    3. Attribuer nom            4. Definir PIN")
            print("    5. Definir PUK              6. Credit initial")
            print("\n  [Consultation]")
            print("    7. Consulter solde          8. Etat securite")
            print("    11. Consulter base donnees")
            print("\n  [Operations avancees]")
            print("    9. Personnalisation complete")
            print("    10. Deverrouiller carte     13. Tester PIN")
            print("    12. Remise a zero carte")
            print("\n  [Systeme]")
            print("    0. Quitter")
            print("\n" + "-" * 70)
            
            cmd = input("\n  Votre choix: ").strip()
            if cmd == '0':
                print("\n  Fermeture de l'application...")
                break
            if cmd in menu:
                menu[cmd]()
            else:
                print("\n  [ERREUR] Commande inconnue")
            
            input("\n  [Appuyez sur Entree pour continuer]")
    except KeyboardInterrupt:
        print("\n\n  [INFO] Interruption utilisateur")
    finally:
        if db_conn:
            db_conn.close()
            print("  Deconnexion base de donnees")
        print("\n  Au revoir\n")

if __name__ == '__main__':
    main()
