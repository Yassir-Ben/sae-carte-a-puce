#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import mysql.connector
from mysql.connector import Error
import smartcard.System as scardsys
import smartcard.util as scardutil
import smartcard.Exceptions as scardexcp
from decimal import Decimal
import sys
import hashlib

# Configuration de la base de données
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'purpledragon',
    'charset': 'utf8mb4'
}

conn_reader = None
db = None

# Initialisation du lecteur de carte
def init_carte():
    global conn_reader
    try:
        readers = scardsys.readers()
        if not readers:
            print("❌ Aucun lecteur détecté.")
            return False
        conn_reader = readers[0].createConnection()
        conn_reader.connect()
        print("🟢 Carte détectée :", scardutil.toHexString(conn_reader.getATR()))
        return True
    except scardexcp.NoCardException:
        print("❌ Aucune carte insérée.")
        return False
    except Exception as e:
        print("❌ Erreur lecteur :", e)
        return False

# Vérification si la carte est verrouillée
def carte_est_bloquee():
    try:
        apdu = [0x83, 0x05, 0x00, 0x00, 0x02]
        data, sw1, sw2 = conn_reader.transmit(apdu)

        # Gestion des erreurs et validation de l'état de la carte
        if sw1 == 0x90 and len(data) >= 2:
            locked = data[0]
            if locked == 1:
                print("🔒 La carte est VERROUILLÉE.")
                return True
            return False
        elif sw1 == 0x6C:
            apdu[4] = sw2
            data, sw1, sw2 = conn_reader.transmit(apdu)
            if sw1 == 0x90 and len(data) >= 2:
                locked = data[0]
                if locked == 1:
                    print("🔒 La carte est VERROUILLÉE.")
                    return True
                return False

        print(f"⚠️ Impossible de lire l'état de la carte. SW1={hex(sw1)}, SW2={hex(sw2)}")
        return True
    except Exception as e:
        print(f"⚠️ Erreur lors de la lecture de l'état de la carte : {e}")
        return True

# Initialisation de la connexion à la base de données
def init_db():
    global db
    try:
        db = mysql.connector.connect(**DB_CONFIG)
        print("🟢 Connecté à la base MySQL.")
        return True
    except Error as e:
        print("❌ Erreur MySQL :", e)
        return False

# Vérification du PIN
def verifier_pin(pin):
    pin_hashed = [x for x in hashlib.sha256(pin.encode('utf-8')).digest()[:8]]
    apdu = [0x83, 0x01, 0x00, 0x00, 0x08] + pin_hashed

    try:
        data, sw1, sw2 = conn_reader.transmit(apdu)

        if sw1 == 0x6C:
            apdu[4] = sw2
            data, sw1, sw2 = conn_reader.transmit(apdu)

        if sw1 == 0x90:
            print("🟢 PIN correct.")
            return True
        elif sw1 == 0x63:
            print(f"❌ PIN incorrect — Tentatives restantes : {sw2}")
            return False
        elif sw1 == 0x69 and sw2 == 0x82:
            print("❌ Carte VERROUILLÉE — PUK nécessaire.")
            return False
        else:
            print(f"❌ Erreur PIN : SW1={hex(sw1)} SW2={hex(sw2)}")
            return False
    except Exception as e:
        print(f"❌ Erreur APDU PIN : {e}")
        return False

# Demande du PIN avec gestion des tentatives
def demander_pin():
    if carte_est_bloquee():
        return None

    for _ in range(3):
        pin = input("➡️ Entrez le PIN (4 chiffres) : ").strip()
        if verifier_pin(pin):
            return pin

    print("⛔ 3 échecs — La carte est maintenant verrouillée.")
    return None

# Lecture des données de la carte
def lire_donnees_carte():
    apdu = [0x81, 0x02, 0x00, 0x00, 0x00]
    data, sw1, sw2 = conn_reader.transmit(apdu)

    if sw1 == 0x6C:
        apdu[4] = sw2
        data, sw1, sw2 = conn_reader.transmit(apdu)

    if sw1 == 0x90:
        texte = "".join(chr(x) for x in data)
        print("👤 Données carte :", texte)
        return texte
    else:
        print(f"❌ Erreur lecture carte : SW1={hex(sw1)} SW2={hex(sw2)}")
        return None

# Lecture du solde de la carte
def lire_solde_carte():
    apdu = [0x82, 0x01, 0x00, 0x00, 0x02]
    data, sw1, sw2 = conn_reader.transmit(apdu)

    if sw1 == 0x90 and sw2 == 0x00:
        solde_centimes = (data[0] << 8) + data[1]
        solde_euros = solde_centimes / 100.0
        print(f"💳 Solde de la carte : {solde_euros:.2f} €")
        return solde_euros
    else:
        print(f"❌ Erreur de lecture du solde : SW1={hex(sw1)} SW2={hex(sw2)}")
        return None

# Bonus disponibles pour un étudiant
def bonus_disponible(etu_num):
    cursor = db.cursor()
    cursor.execute("""
        SELECT COALESCE(SUM(opr_montant), 0)
        FROM Compte
        WHERE etu_num=%s AND type_operation='Bonus'
    """, (etu_num,))
    bonus = cursor.fetchone()[0]
    cursor.close()
    return float(bonus)

# Transfert des bonus sur la carte
def transferer_bonus(etu_num):
    cursor = db.cursor()
    try:
        cursor.execute("CALL sp_transferer_bonus(%s)", (etu_num,))
        montant = 0.0
        while True:
            row = cursor.fetchone()
            if row:
                montant = float(row[0])
            if not cursor.nextset():
                break
        db.commit()
        return montant
    except Error as e:
        print("❌ Erreur transfert bonus :", e)
        db.rollback()
        return 0.0
    finally:
        cursor.close()

# Créditer la carte
def crediter_carte(montant_centimes):
    apdu = [
        0x82, 0x02, 0x00, 0x00, 0x02,
        (montant_centimes >> 8) & 0xFF,
        montant_centimes & 0xFF
    ]
    
    _, sw1, sw2 = conn_reader.transmit(apdu)
    
    if sw1 == 0x90:
        return True

    print(f"❌ Erreur crédit : SW1={hex(sw1)} SW2={hex(sw2)}")
    return False

# Fonction pour recharger la carte
def recharge_cb():
    if carte_est_bloquee():
        return

    try:
        etu = int(input("Numéro étudiant : "))
    except ValueError:
        print("❌ Numéro invalide.")
        return

    pin = demander_pin()
    if pin is None:
        return

    try:
        montant = float(input("Montant (€) : "))
    except ValueError:
        print("❌ Montant invalide.")
        return

    montant_centimes = int(montant * 100)

    if not crediter_carte(montant_centimes):
        print("❌ Échec crédit carte.")
        return

    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO Compte (etu_num, opr_montant, opr_libelle, type_operation, opr_localisation)
        VALUES (%s, %s, 'Recharge CB', 'Recharge', 'Borne Berlicum')
    """, (etu, montant))
    db.commit()
    cursor.close()

    print(f"🟢 Recharge réussie : +{montant:.2f}€")

# Menu principal
def menu():
    while True:
        print("""
===========================
  🟦 BORNES BERLICUM 🟦
===========================
1 - Afficher données carte
2 - Solde carte (PIN)
3 - Bonus non transférés (PIN)
4 - Transférer bonus → Carte (PIN)
5 - Créditer la carte (PIN)
6 - Quitter
""")

        choix = input("👉 Choix : ").strip()

        if choix == "1":
            lire_donnees_carte()
        elif choix == "2":
            if carte_est_bloquee(): continue
            try:
                etu = int(input("Numéro étudiant : "))
            except:
                print("❌ Numéro invalide.")
                continue
            if demander_pin():
                lire_solde_carte()
        elif choix == "3":
            if carte_est_bloquee(): continue
            try:
                etu = int(input("Numéro étudiant : "))
            except:
                print("❌ Numéro invalide.")
                continue
            if demander_pin():
                b = bonus_disponible(etu)
                print(f"🎁 Bonus disponibles : {b:.2f} €")
        elif choix == "4":
            if carte_est_bloquee(): continue
            try:
                etu = int(input("Numéro étudiant : "))
            except:
                print("❌ Numéro invalide.")
                continue
            if demander_pin():
                montant = transferer_bonus(etu)
                if montant > 0:
                    print(f"🔄 Transfert : {montant:.2f}€ → carte")
                    crediter_carte(int(montant * 100))
                else:
                    print("❌ Aucun bonus à transférer.")
        elif choix == "5":
            recharge_cb()
        elif choix == "6":
            print("👋 Au revoir.")
            sys.exit(0)
        else:
            print("❌ Choix invalide.")

# Point d'entrée principal
def main():
    if not init_db():
        return
    if not init_carte():
        return
    menu()

if __name__ == "__main__":
    main()
