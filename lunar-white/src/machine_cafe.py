#!/usr/bin/env python3
"""
Machine à Café avec Carte à Puce
Compatible avec rubrovitamin.c (version avec hash SHA-256)
Protocole T=0 procédural
"""

import smartcard.System as scardsys
import smartcard.util as scardutil
import smartcard.Exceptions as scardexcp
import sys
import time
import hashlib

class CoffeeSmartCard:
    """Interface pour communiquer avec la carte à puce"""
    
    def __init__(self):
        self.connection = None
        self.reader = None
        
    def connect(self):
        """Connexion à la carte"""
        try:
            lst_readers = scardsys.readers()
        except Exception as e:
            print(f"❌ Erreur lors de la recherche de lecteurs: {e}")
            return False
            
        if len(lst_readers) < 1:
            print("❌ Aucun lecteur de carte détecté")
            return False
        
        try:
            self.reader = lst_readers[0]
            self.connection = self.reader.createConnection()
            self.connection.connect()
            
            atr = self.connection.getATR()
            print(f"✅ Connexion réussie")
            print(f"📡 ATR: {scardutil.toHexString(atr)}")
            return True
            
        except scardexcp.NoCardException:
            print("❌ Pas de carte dans le lecteur")
            return False
        except Exception as e:
            print(f"❌ Erreur de connexion: {e}")
            return False
    
    def send_apdu(self, apdu):
        """Envoyer une commande APDU brute"""
        try:
            response, sw1, sw2 = self.connection.transmit(apdu)
            return response, sw1, sw2
        except Exception as e:
            print(f"❌ Erreur transmission: {e}")
            return [], 0x6F, 0x00
    
    def hash_pin(self, pin):
        """Hasher un PIN de 4 caractères en 8 bytes (SHA-256 tronqué)"""
        hash_obj = hashlib.sha256(pin.encode('utf-8'))
        return list(hash_obj.digest()[:8])  # Tronquer à 8 bytes
    
    def hash_puk(self, puk):
        """Hasher un PUK de 8 caractères en 16 bytes (SHA-256 tronqué)"""
        hash_obj = hashlib.sha256(puk.encode('utf-8'))
        return list(hash_obj.digest()[:16])  # Tronquer à 16 bytes
    
    def check_status(self, sw1, sw2):
        """Vérifie le status word"""
        if sw1 == 0x90 and sw2 == 0x00:
            return True
        elif sw1 == 0x6c:
            return False  # Mauvaise longueur
        elif sw1 == 0x69 and sw2 == 0x82:
            return False  # Carte verrouillée
        elif sw1 == 0x63:
            return False  # PIN incorrect
        elif sw1 == 0x61:
            return False  # Solde insuffisant
        else:
            return False
    
    # ===== COMMANDES PERSONNALISATION (Classe 0x81) =====
    
    def lire_nom(self):
        """Lire le nom de l'étudiant (CLA 0x81, INS 0x02)"""
        # Première tentative avec Le=0
        apdu = [0x81, 0x02, 0x00, 0x00, 0x00]
        response, sw1, sw2 = self.send_apdu(apdu)
        
        # Si 0x6c, recommencer avec la bonne taille
        if sw1 == 0x6c:
            apdu = [0x81, 0x02, 0x00, 0x00, sw2]
            response, sw1, sw2 = self.send_apdu(apdu)
        
        if sw1 == 0x90 and len(response) > 0:
            try:
                nom = "".join(chr(e) for e in response)
                return nom
            except:
                return None
        return None
    
    # ===== COMMANDES PIN/PUK (Classe 0x83) =====
    
    def verifier_pin(self, pin):
        """Vérifier le PIN (CLA 0x83, INS 0x01) - Envoie le hash"""
        if len(pin) != 4:
            print("❌ Le PIN doit faire 4 caractères")
            return False
        
        # Hasher le PIN
        pin_hash = self.hash_pin(pin)
        
        apdu = [0x83, 0x01, 0x00, 0x00, 0x08] + pin_hash
        
        response, sw1, sw2 = self.send_apdu(apdu)
        
        if sw1 == 0x90:
            print("✅ PIN correct - Carte déverrouillée")
            return True
        elif sw1 == 0x63:
            print(f"❌ PIN incorrect - {sw2} tentative(s) restante(s)")
            if sw2 == 0:
                print("⚠️  CARTE BLOQUÉE - Utilisez le PUK")
            return False
        else:
            print(f"❌ Erreur: SW={sw1:02X}{sw2:02X}")
            return False
    
    def verifier_puk(self, puk):
        """Vérifier le PUK (CLA 0x83, INS 0x02) - Envoie le hash"""
        if len(puk) != 8:
            print("❌ Le PUK doit faire 8 caractères")
            return False
        
        # Hasher le PUK
        puk_hash = self.hash_puk(puk)
        
        apdu = [0x83, 0x02, 0x00, 0x00, 0x10] + puk_hash
        
        response, sw1, sw2 = self.send_apdu(apdu)
        
        if sw1 == 0x90:
            print("✅ PUK correct - Carte déverrouillée")
            return True
        else:
            print(f"❌ PUK incorrect")
            return False
    
    def definir_pin(self, nouveau_pin):
        """Définir un nouveau PIN (CLA 0x83, INS 0x03) - Envoie le hash"""
        if len(nouveau_pin) != 4:
            print("❌ Le PIN doit faire 4 caractères")
            return False
        
        # Hasher le nouveau PIN
        pin_hash = self.hash_pin(nouveau_pin)
        
        apdu = [0x83, 0x03, 0x00, 0x00, 0x08] + pin_hash
        
        response, sw1, sw2 = self.send_apdu(apdu)
        
        if sw1 == 0x90:
            print("✅ Nouveau PIN défini")
            return True
        return False
    
    def lire_etat_verrou(self):
        """Lire l'état de verrouillage (CLA 0x83, INS 0x05)"""
        apdu = [0x83, 0x05, 0x00, 0x00, 0x03]  # Maintenant retourne 3 bytes
        
        response, sw1, sw2 = self.send_apdu(apdu)
        
        if sw1 == 0x90 and len(response) >= 2:
            locked = response[0]
            tries = response[1]
            return locked, tries
        return None, None
    
    # ===== COMMANDES PAIEMENT (Classe 0x82) =====
    
    def lire_solde(self):
        """Lire le solde (CLA 0x82, INS 0x01)"""
        apdu = [0x82, 0x01, 0x00, 0x00, 0x02]
        
        response, sw1, sw2 = self.send_apdu(apdu)
        
        if sw1 == 0x90 and len(response) >= 2:
            solde = (response[0] << 8) + response[1]
            return solde
        elif sw1 == 0x69 and sw2 == 0x82:
            return None  # Carte verrouillée
        else:
            return None
    
    def crediter(self, montant):
        """Créditer la carte (CLA 0x82, INS 0x02)"""
        if montant < 0 or montant > 65535:
            return False
        
        msb = (montant >> 8) & 0xFF
        lsb = montant & 0xFF
        apdu = [0x82, 0x02, 0x00, 0x00, 0x02, msb, lsb]
        
        response, sw1, sw2 = self.send_apdu(apdu)
        
        if sw1 == 0x90:
            return True
        elif sw1 == 0x61:
            print("❌ Capacité dépassée")
            return False
        elif sw1 == 0x69 and sw2 == 0x82:
            print("🔒 Carte verrouillée")
            return False
        return False
    
    def debiter(self, montant):
        """Débiter la carte (CLA 0x82, INS 0x03)"""
        if montant < 0 or montant > 65535:
            return False
        
        msb = (montant >> 8) & 0xFF
        lsb = montant & 0xFF
        apdu = [0x82, 0x03, 0x00, 0x00, 0x02, msb, lsb]
        
        response, sw1, sw2 = self.send_apdu(apdu)
        
        if sw1 == 0x90:
            return True
        elif sw1 == 0x61:
            print("❌ Solde insuffisant")
            return False
        elif sw1 == 0x69 and sw2 == 0x82:
            print("🔒 Carte verrouillée")
            return False
        return False


class CoffeeMachine:
    """Machine à café utilisant la carte à puce"""
    
    MENU = {
        '1': {'nom': '☕ Expresso', 'prix': 20},
        '2': {'nom': '☕ Café Long', 'prix': 20},
        '3': {'nom': '☕ Cappuccino', 'prix': 20},
        '4': {'nom': '☕ Café Crème', 'prix': 20},
        '5': {'nom': '🍵 Thé', 'prix': 20},
        '6': {'nom': '🍫 Chocolat', 'prix': 20},
    }
    
    def __init__(self):
        self.carte = CoffeeSmartCard()
        self.carte_verrouillee = True
        self.nom_etudiant = None
    
    def demarrer(self):
        """Démarrer la machine à café"""
        print("\n" + "="*60)
        print("         ☕ MACHINE À CAFÉ UNIVERSITAIRE ☕")
        print("            Paiement par Carte à Puce")
        print("="*60)
        
        if not self.carte.connect():
            print("\n❌ Impossible de se connecter à la carte")
            return
        
        # Lire le nom de l'étudiant
        print("\n📋 Lecture des informations...")
        self.nom_etudiant = self.carte.lire_nom()
        if self.nom_etudiant:
            print(f"👤 Bonjour {self.nom_etudiant} !")
        
        # Vérifier l'état de la carte
        locked, tries = self.carte.lire_etat_verrou()
        if locked is not None:
            if locked == 1:
                print(f"🔒 Carte verrouillée ({tries} tentatives)")
                self.carte_verrouillee = True
            else:
                print(f"✅ Carte déverrouillée ({tries} tentatives)")
                self.carte_verrouillee = False
        
        # Afficher le solde si déverrouillée
        if not self.carte_verrouillee:
            solde = self.carte.lire_solde()
            if solde is not None:
                print(f"💰 Solde: {solde/100:.2f}€")
        
        # Menu principal
        while True:
            self.afficher_menu_principal()
    
    def afficher_menu_principal(self):
        """Afficher le menu principal"""
        print("\n" + "-"*60)
        print("MENU PRINCIPAL")
        print("-"*60)
        
        if self.carte_verrouillee:
            print("🔐 Carte verrouillée - Authentification requise")
            print()
            print("1. 🔓 Déverrouiller avec PIN")
            print("2. 🔑 Débloquer avec PUK")
            print("0. 🚪 Quitter")
        else:
            print("1. 💰 Consulter le solde")
            print("2. 💳 Recharger la carte")
            print("3. ☕ Commander une boisson")
            print("4. 🔒 Verrouiller la carte")
            print("0. 🚪 Quitter")
        
        choix = input("\n👉 Votre choix: ").strip()
        
        if self.carte_verrouillee:
            self.menu_verrouille(choix)
        else:
            self.menu_deverrouille(choix)
    
    def menu_verrouille(self, choix):
        """Menu quand la carte est verrouillée"""
        if choix == '1':
            self.deverrouiller_pin()
        elif choix == '2':
            self.debloquer_puk()
        elif choix == '0':
            self.quitter()
        else:
            print("❌ Choix invalide")
    
    def menu_deverrouille(self, choix):
        """Menu quand la carte est déverrouillée"""
        if choix == '1':
            self.consulter_solde()
        elif choix == '2':
            self.recharger_carte()
        elif choix == '3':
            self.commander_boisson()
        elif choix == '4':
            print("\n🔒 Carte verrouillée pour votre sécurité")
            self.carte_verrouillee = True
        elif choix == '0':
            self.quitter()
        else:
            print("❌ Choix invalide")
    
    def deverrouiller_pin(self):
        """Déverrouiller la carte avec le PIN"""
        print("\n" + "="*60)
        print("🔓 DÉVERROUILLAGE DE LA CARTE")
        print("="*60)
        
        pin = input("Entrez votre PIN (4 chiffres): ").strip()
        
        if len(pin) != 4 or not pin.isdigit():
            print("❌ Le PIN doit contenir 4 chiffres")
            return
        
        if self.carte.verifier_pin(pin):
            self.carte_verrouillee = False
            print("\n🎉 Bienvenue !")
            
            # Afficher le solde
            solde = self.carte.lire_solde()
            if solde is not None:
                print(f"💰 Votre solde: {solde/100:.2f}€")
        else:
            # Vérifier si la carte est maintenant bloquée
            locked, tries = self.carte.lire_etat_verrou()
            if locked == 1 and tries == 0:
                print("\n⚠️  CARTE BLOQUÉE")
                print("   Contactez l'administration avec le code PUK")
    
    def debloquer_puk(self):
        """Débloquer la carte avec le PUK"""
        print("\n" + "="*60)
        print("🔑 DÉBLOCAGE AVEC CODE PUK")
        print("="*60)
        print("⚠️  Code réservé à l'administration")
        print()
        
        puk = input("Entrez le PUK (8 chiffres): ").strip()
        
        if len(puk) != 8 or not puk.isdigit():
            print("❌ Le PUK doit contenir 8 chiffres")
            return
        
        if self.carte.verifier_puk(puk):
            self.carte_verrouillee = False
            
            # Définir un nouveau PIN
            print("\n📝 Définition d'un nouveau PIN")
            while True:
                nouveau_pin = input("Nouveau PIN (4 chiffres): ").strip()
                
                if len(nouveau_pin) != 4 or not nouveau_pin.isdigit():
                    print("❌ Le PIN doit contenir 4 chiffres")
                    continue
                
                confirmation = input("Confirmez le PIN: ").strip()
                
                if nouveau_pin != confirmation:
                    print("❌ Les PINs ne correspondent pas")
                    continue
                
                if self.carte.definir_pin(nouveau_pin):
                    print("\n✅ Carte débloquée avec succès")
                    break
    
    def consulter_solde(self):
        """Consulter le solde de la carte"""
        print("\n" + "="*60)
        print("💰 CONSULTATION DU SOLDE")
        print("="*60)
        
        solde = self.carte.lire_solde()
        
        if solde is not None:
            euros = solde / 100.0
            print(f"\n💳 Solde actuel: {euros:.2f}€ ({solde} centimes)")
            
            if solde < 100:
                print("\n⚠️  Solde faible ! Pensez à recharger.")
        else:
            print("❌ Impossible de lire le solde")
    
    def recharger_carte(self):
        """Recharger la carte"""
        print("\n" + "="*60)
        print("💳 RECHARGEMENT DE LA CARTE")
        print("="*60)
        
        solde_actuel = self.carte.lire_solde()
        if solde_actuel is not None:
            print(f"💰 Solde actuel: {solde_actuel/100:.2f}€")
        
        print("\n💵 Montants disponibles:")
        print("1.  5.00€")
        print("2. 10.00€")
        print("3. 15.00€")
        print("4. 20.00€")
        print("5. Montant personnalisé")
        print("0. Annuler")
        
        choix = input("\n👉 Votre choix: ").strip()
        
        montants = {'1': 500, '2': 1000, '3': 1500, '4': 2000}
        
        if choix in montants:
            montant = montants[choix]
        elif choix == '5':
            try:
                euros = float(input("Montant en euros: ").strip())
                if euros <= 0 or euros > 100:
                    print("❌ Montant invalide (0.01€ - 100.00€)")
                    return
                montant = int(euros * 100)
            except:
                print("❌ Montant invalide")
                return
        elif choix == '0':
            return
        else:
            print("❌ Choix invalide")
            return
        
        print(f"\n💶 Rechargement de {montant/100:.2f}€...")
        print("   Insérez les pièces ou billets...")
        
        # Simulation paiement
        for i in range(3):
            time.sleep(0.5)
            print(".", end="", flush=True)
        print()
        
        if self.carte.crediter(montant):
            nouveau_solde = self.carte.lire_solde()
            if nouveau_solde is not None:
                print(f"\n✅ Rechargement réussi !")
                print(f"💳 Nouveau solde: {nouveau_solde/100:.2f}€")
        else:
            print("\n❌ Échec du rechargement")
    
    def commander_boisson(self):
        """Commander une boisson"""
        print("\n" + "="*60)
        print("☕ MENU DES BOISSONS")
        print("="*60)
        
        for key, info in self.MENU.items():
            print(f"{key}. {info['nom']:20s} {info['prix']/100:.2f}€")
        
        print("0. Annuler")
        
        choix = input("\n👉 Votre choix: ").strip()
        
        if choix == '0':
            return
        
        if choix not in self.MENU:
            print("❌ Choix invalide")
            return
        
        boisson = self.MENU[choix]
        prix = boisson['prix']
        
        # Vérifier le solde
        solde = self.carte.lire_solde()
        if solde is None:
            print("❌ Impossible de lire le solde")
            return
        
        print("\n" + "-"*60)
        print(f"📋 Commande: {boisson['nom']}")
        print(f"💰 Prix: {prix/100:.2f}€")
        print(f"💳 Solde: {solde/100:.2f}€")
        print("-"*60)
        
        if solde < prix:
            manque = prix - solde
            print(f"\n❌ SOLDE INSUFFISANT")
            print(f"   Il manque {manque/100:.2f}€")
            return
        
        confirmation = input("\n✓ Confirmer la commande? (o/n): ").strip().lower()
        
        if confirmation != 'o':
            print("❌ Commande annulée")
            return
        
        print(f"\n⏳ Préparation de votre {boisson['nom']}...")
        
        if self.carte.debiter(prix):
            # Animation
            print("\n   ", end="")
            for i in range(10):
                time.sleep(0.3)
                print("█", end="", flush=True)
            
            nouveau_solde = self.carte.lire_solde()
            
            print("\n")
            print("="*60)
            print(f"✅ Votre {boisson['nom']} est prêt !")
            print("="*60)
            if nouveau_solde is not None:
                print(f"💳 Nouveau solde: {nouveau_solde/100:.2f}€")
            print("\n🎉 Bonne dégustation !")
            print("="*60)
        else:
            print("\n❌ Échec du paiement")
    
    def quitter(self):
        """Quitter l'application"""
        print("\n" + "="*60)
        print("         Merci d'avoir utilisé notre service")
        print("              👋 À bientôt !")
        print("="*60)
        sys.exit(0)


# ===== PROGRAMME PRINCIPAL =====

def main():
    """Fonction principale"""
    try:
        machine = CoffeeMachine()
        machine.demarrer()
    except KeyboardInterrupt:
        print("\n\n👋 Programme interrompu - Au revoir!")
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
