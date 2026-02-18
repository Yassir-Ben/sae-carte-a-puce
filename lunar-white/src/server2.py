#code : server2.py

from flask import Flask, render_template, jsonify, request
from machine_cafe import CoffeeSmartCard
import time
from datetime import datetime

app = Flask(__name__)
carte = CoffeeSmartCard()

# Historique des achats (en mémoire pour ce projet)
purchase_history = []

# NE PAS connecter automatiquement au démarrage
print("🚀 Serveur prêt - La carte sera détectée automatiquement")

# ----------------------- ROUTES FRONT -----------------------
@app.route("/")
def index():
    return render_template("index.html")

# ----------------------- API BACKEND -----------------------
@app.route("/api/status")
def api_status():
    """Retourne l'état de la carte : solde, nom, verrouillage"""
    try:
        # Essayer de se connecter à chaque appel
        if not carte.connection:
            if not carte.connect():
                return jsonify({
                    "error": True,
                    "no_card": True,
                    "message": "Aucune carte détectée"
                })
        
        # Tester la connexion
        try:
            locked, tries = carte.lire_etat_verrou()
            if locked is None:
                # La carte a été retirée
                carte.connection = None
                return jsonify({
                    "error": True,
                    "no_card": True,
                    "message": "Carte retirée"
                })
        except Exception as e:
            # Erreur de communication, réinitialiser la connexion
            carte.connection = None
            return jsonify({
                "error": True,
                "no_card": True,
                "message": "Carte retirée ou erreur de connexion"
            })
        
        nom = carte.lire_nom()
        solde = carte.lire_solde()
        
        return jsonify({
            "error": False,
            "no_card": False,
            "nom": nom,
            "locked": bool(locked),
            "tentatives": tries,
            "solde": solde if solde is not None else 0
        })
        
    except Exception as e:
        print("Erreur API status :", e)
        carte.connection = None
        return jsonify({
            "error": True,
            "no_card": True,
            "message": "Erreur de connexion"
        })

@app.route("/api/verify_pin", methods=["POST"])
def api_verify_pin():
    """Vérifier le code PIN"""
    try:
        # Vérifier la connexion
        if not carte.connection:
            return jsonify({"ok": False, "msg": "Carte non connectée"})
        
        data = request.get_json()
        pin = data.get("pin", None)
        
        if pin is None or len(pin) != 4:
            return jsonify({"ok": False, "msg": "PIN invalide"})
        
        # Vérifier le PIN
        if carte.verifier_pin(pin):
            return jsonify({"ok": True, "msg": "PIN correct"})
        else:
            # Lire le nombre de tentatives restantes
            locked, tries = carte.lire_etat_verrou()
            if locked == 1 and tries == 0:
                return jsonify({
                    "ok": False, 
                    "msg": f"PIN incorrect - CARTE BLOQUÉE",
                    "blocked": True
                })
            else:
                return jsonify({
                    "ok": False, 
                    "msg": f"PIN incorrect - {tries} tentative(s) restante(s)",
                    "tries": tries
                })
            
    except Exception as e:
        print("Erreur API verify_pin :", e)
        carte.connection = None
        return jsonify({"ok": False, "msg": "Erreur de communication"})

@app.route("/api/buy", methods=["POST"])
def api_buy():
    """Effectuer un débit pour une boisson"""
    try:
        # Vérifier la connexion
        if not carte.connection:
            return jsonify({"ok": False, "msg": "Carte non connectée"})
        
        data = request.get_json()
        prix = data.get("prix", None)
        drink_name = data.get("drink_name", "Boisson")
        
        if prix is None:
            return jsonify({"ok": False, "msg": "Prix absent"})
        
        # Vérification solde
        solde = carte.lire_solde()
        if solde is None:
            carte.connection = None
            return jsonify({"ok": False, "msg": "Erreur lecture solde ou carte retirée"})
        
        if solde < prix:
            return jsonify({"ok": False, "msg": "Solde insuffisant"})
        
        # Débit
        if carte.debiter(prix):
            # Ajouter à l'historique
            purchase_history.insert(0, {
                "drink": drink_name,
                "price": prix,
                "timestamp": datetime.now().strftime("%H:%M:%S")
            })
            # Garder seulement les 5 derniers
            if len(purchase_history) > 5:
                purchase_history.pop()
            
            return jsonify({"ok": True})
        else:
            return jsonify({"ok": False, "msg": "Échec du paiement"})
            
    except Exception as e:
        print("Erreur API buy :", e)
        carte.connection = None
        return jsonify({"ok": False, "msg": "Erreur de communication"})

@app.route("/api/history")
def api_history():
    """Retourne l'historique des achats"""
    return jsonify({
        "ok": True,
        "history": purchase_history
    })

@app.route("/api/recharge", methods=["POST"])
def api_recharge():
    """Recharger la carte"""
    try:
        # Vérifier la connexion
        if not carte.connection:
            return jsonify({"ok": False, "msg": "Carte non connectée"})
        
        data = request.get_json()
        montant = data.get("montant", None)
        
        if montant is None or montant <= 0:
            return jsonify({"ok": False, "msg": "Montant invalide"})
        
        # Créditer
        if carte.crediter(montant):
            return jsonify({"ok": True, "msg": "Rechargement réussi"})
        else:
            return jsonify({"ok": False, "msg": "Échec du rechargement"})
            
    except Exception as e:
        print("Erreur API recharge :", e)
        carte.connection = None
        return jsonify({"ok": False, "msg": "Erreur de communication"})

if __name__ == "__main__":
    print("🚀 Serveur web lancé sur http://localhost:5000")
    print("📋 Vous pouvez insérer/retirer la carte à tout moment")
    app.run(host="0.0.0.0", port=5000, debug=True)
