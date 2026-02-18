# 🔧 Rubrovitamin - Firmware Carte à Puce

Firmware embarqué pour carte à puce basée sur AVR (ATmega), implémentant un système de stockage sécurisé avec authentification PIN/PUK.

---

## 📋 Description

Rubrovitamin est le firmware qui s'exécute directement sur la carte à puce. Il gère :

- 🔐 **Sécurité** : Authentification PIN (4 chiffres) et PUK (8 chiffres)
- 💰 **Porte-monnaie électronique** : Gestion du solde avec crédit/débit
- 👤 **Identification** : Stockage du nom du titulaire (max 32 caractères)
- 🛡️ **Protection** : Verrouillage automatique après 3 tentatives échouées
- 💾 **Persistance** : Sauvegarde sécurisée en EEPROM avec système transactionnel

---

## 🔌 Spécifications Techniques

### Microcontrôleur
- **Cible** : AVR ATmega (ATmega8, ATmega16, ATmega32)
- **Protocole** : ISO 7816 T=0
- **Mémoire** : EEPROM interne pour stockage persistant
- **Communication** : UART pour interface série

### Caractéristiques
- **ATR** : `3b Fx 01 05 05 00 00 [Carott]`
- **Version firmware** : 1.00
- **Capacité nom** : 32 caractères ASCII
- **Capacité solde** : 16 bits (0 à 655.35 EUR, centimes d'euro)
- **PIN** : 4 chiffres (tentatives : 3)
- **PUK** : 8 chiffres (déblocage unique)

---

## 📡 Commandes APDU

### Classe 0x81 - Gestion Identité

| INS | Commande | P1 | P2 | P3 | Description |
|-----|----------|----|----|-----|-------------|
| 0x00 | Version | 00 | 00 | 04 | Retourne "1.00" |
| 0x01 | Attribuer nom | 00 | 00 | N | Définit le nom (N ≤ 32) |
| 0x02 | Lire nom | 00 | 00 | N | Lit le nom stocké |
| 0x09 | Reset carte | 00 | 00 | 00 | Réinitialisation complète |

### Classe 0x82 - Gestion Monétique

| INS | Commande | P1 | P2 | P3 | Description |
|-----|----------|----|----|-----|-------------|
| 0x01 | Lire solde | 00 | 00 | 02 | Retourne solde (MSB, LSB) |
| 0x02 | Crédit | 00 | 00 | 02 | Ajoute au solde |
| 0x03 | Débit | 00 | 00 | 02 | Retire du solde |

### Classe 0x83 - Gestion Sécurité

| INS | Commande | P1 | P2 | P3 | Description |
|-----|----------|----|----|-----|-------------|
| 0x01 | Vérifier PIN | 00 | 00 | 04 | Vérifie le PIN |
| 0x02 | Vérifier PUK | 00 | 00 | 08 | Vérifie le PUK (déverrouillage) |
| 0x03 | Définir PIN | 00 | 00 | 04 | Change le PIN |
| 0x04 | Définir PUK | 00 | 00 | 08 | Change le PUK |
| 0x05 | Lire état | 00 | 00 | 02 | État verrouillage + tentatives |

---

## 🔒 Codes de Retour (SW1-SW2)

| SW1 | SW2 | Signification |
|-----|-----|---------------|
| 0x90 | 0x00 | ✅ Succès |
| 0x61 | 0xXX | ⚠️ Solde insuffisant ou dépassement |
| 0x63 | 0xXX | ❌ PIN/PUK incorrect (XX = tentatives restantes) |
| 0x6C | 0xXX | ⚠️ Longueur incorrecte (XX = longueur attendue) |
| 0x6D | 0x00 | ❌ Instruction non supportée |
| 0x6E | 0x00 | ❌ Classe non supportée |
| 0x6F | 0x00 | ❌ Erreur interne |
| 0x69 | 0x82 | 🔒 Carte verrouillée |

---

## 💾 Architecture Mémoire EEPROM

```
Adresse       Taille   Description
---------------------------------------
ee_pin        4 bytes  Code PIN (défaut: "0000")
ee_puk        8 bytes  Code PUK (défaut: "00000000")
ee_tries_pin  1 byte   Tentatives restantes (défaut: 3)
ee_locked     1 byte   État verrouillage (0=déverrouillé, 1=verrouillé)
ee_solde      2 bytes  Solde en centimes (défaut: 0)
ee_taille_perso 1 byte Longueur du nom
ee_perso      32 bytes Nom du titulaire
ee_tampon     132 bytes Buffer transactionnel (engage/valide)
```

---

## 🛠️ Compilation et Installation

### Prérequis
- **AVR-GCC** : Compilateur C pour AVR
- **AVRDUDE** : Programmateur AVR
- **Carte à puce AVR** avec bootloader

### Compilation

```bash
# Compiler le firmware
avr-gcc -mmcu=atmega16 -Os -o rubrovitamin.elf rubrovitamin.c

# Générer le fichier HEX
avr-objcopy -O ihex -R .eeprom rubrovitamin.elf rubrovitamin.hex
```

### Programmation

```bash
# Flasher la carte (adapter le programmateur)
avrdude -c usbasp -p m16 -U flash:w:rubrovitamin.hex
```

---

## 🔐 Système Transactionnel

Le firmware utilise un système **engage/valide** pour garantir l'intégrité des écritures EEPROM :

1. **Engage** : Copie les données dans un buffer temporaire (`ee_tampon`)
2. **Valide** : Écrit atomiquement du buffer vers la destination finale

Ce mécanisme protège contre les coupures d'alimentation pendant les écritures.

```c
// Exemple d'utilisation
uint8_t nouveau_pin[4] = {'1', '2', '3', '4'};
if (engage(4, (uint16_t)&ee_pin, nouveau_pin)) {
    valide();  // Commit transactionnel
}
```

---

## ⚡ Fonctionnement Sécurité

### Verrouillage Automatique
- Après **3 échecs de PIN** consécutifs, la carte se verrouille automatiquement
- En mode verrouillé, seules les commandes de classe **0x83** (sécurité) sont acceptées
- Toute autre commande retourne `SW1=0x69, SW2=0x82`

### Déverrouillage
1. Vérifier le PUK avec la commande `0x83 0x02`
2. Si correct : réinitialise `ee_tries_pin = 3` et `ee_locked = 0`
3. La carte redevient opérationnelle

### Reset Complet (INS 0x81 0x09)
Remet la carte aux valeurs d'usine :
- PIN → `"0000"`
- PUK → `"00000000"`
- Solde → `0`
- Nom → effacé
- Tentatives → `3`
- État → déverrouillé

---

## 📊 Exemple de Session

```
// 1. Lire la version
-> CLA=0x81, INS=0x00, P1=0x00, P2=0x00, P3=0x04
<- DATA=[31 00 2E 30 30] (ASCII "1.00"), SW1=0x90, SW2=0x00

// 2. Attribuer un nom
-> CLA=0x81, INS=0x01, P1=0x00, P2=0x00, P3=0x0B
-> DATA="Dupont Jean"
<- SW1=0x90, SW2=0x00

// 3. Définir PIN "1234"
-> CLA=0x83, INS=0x03, P1=0x00, P2=0x00, P3=0x04
-> DATA=[31 32 33 34]
<- SW1=0x90, SW2=0x00

// 4. Créditer 10.00 EUR (1000 centimes)
-> CLA=0x82, INS=0x02, P1=0x00, P2=0x00, P3=0x02
-> DATA=[03 E8] (0x03E8 = 1000)
<- SW1=0x90, SW2=0x00

// 5. Lire le solde
-> CLA=0x82, INS=0x01, P1=0x00, P2=0x00, P3=0x02
<- DATA=[03 E8], SW1=0x90, SW2=0x00
```



## 🔗 Intégration

Ce firmware est utilisé par :
- **Lubiana** : Interface Python/CLI pour personnalisation
- **Backend Flask** : API REST pour applications web

