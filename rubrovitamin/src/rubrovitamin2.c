#include <avr/io.h>
#include <stdint.h>
#include <avr/eeprom.h>
#include <avr/pgmspace.h>
#include <util/delay.h>

void sendbytet0(uint8_t b);
uint8_t recbytet0(void);
void atr(uint8_t n, char* hist);

uint8_t cla, ins, p1, p2, p3;
uint8_t sw1, sw2;

#define VIDE 0
#define DATA 1
#define TAMPON_SIZE 128

uint8_t ee_tampon[4 + TAMPON_SIZE] EEMEM;

// Tailles augmentées pour stocker les hash
#define PIN_SIZE 8   // SHA-256 tronqué à 8 bytes
#define PUK_SIZE 16  // SHA-256 tronqué à 16 bytes

// PIN/PUK par défaut : "0000" et "00000000" en clair (pas de hash au démarrage)
uint8_t ee_pin[PIN_SIZE] EEMEM = {'0', '0', '0', '0', 0, 0, 0, 0};
uint8_t ee_puk[PUK_SIZE] EEMEM = {'0', '0', '0', '0', '0', '0', '0', '0',
                                   0, 0, 0, 0, 0, 0, 0, 0};

uint8_t ee_tries_pin EEMEM = 3;
uint8_t ee_tries_puk EEMEM = 10;
uint8_t ee_locked EEMEM = 0;

uint8_t engage(uint8_t taille, uint16_t addr_dest, uint8_t* data) {
    if (taille > TAMPON_SIZE) return 0;
    eeprom_write_byte(&ee_tampon[0], VIDE);
    eeprom_write_byte(&ee_tampon[1], taille);
    eeprom_write_byte(&ee_tampon[2], (uint8_t)(addr_dest >> 8));
    eeprom_write_byte(&ee_tampon[3], (uint8_t)(addr_dest & 0xFF));
    for (uint8_t i = 0; i < taille; i++) {
        eeprom_write_byte(&ee_tampon[4 + i], data[i]);
    }
    eeprom_write_byte(&ee_tampon[0], DATA);
    return 1;
}

void valide() {
    uint8_t etat = eeprom_read_byte(&ee_tampon[0]);
    if (etat == DATA) {
        uint8_t taille = eeprom_read_byte(&ee_tampon[1]);
        uint16_t addr_dest = ((uint16_t)eeprom_read_byte(&ee_tampon[2]) << 8) |
                             ((uint16_t)eeprom_read_byte(&ee_tampon[3]));
        for (uint8_t i = 0; i < taille; i++) {
            uint8_t donnee = eeprom_read_byte(&ee_tampon[4 + i]);
            eeprom_write_byte((uint8_t*)(addr_dest + i), donnee);
        }
        eeprom_write_byte(&ee_tampon[0], VIDE);
    }
}

uint8_t verifier_pin(uint8_t* pin) {
    uint8_t tries = eeprom_read_byte(&ee_tries_pin);
    uint8_t correct = 1;
    
    for (uint8_t i = 0; i < PIN_SIZE; i++) {
        if (eeprom_read_byte(&ee_pin[i]) != pin[i]) {
            correct = 0;
            break;
        }
    }
    
    if (correct) {
        uint8_t temp[3] = {3, 0, 10};  // Reset tries_pin, locked, tries_puk
        if (!engage(3, (uint16_t)&ee_tries_pin, temp)) return 0;
        valide();
        return 1;
    } else {
        // Délai anti-brute-force : 2 secondes
        _delay_ms(2000);
        
        if (tries > 0) {
            uint8_t new_tries = tries - 1;
            uint8_t new_locked = (new_tries == 0) ? 1 : eeprom_read_byte(&ee_locked);
            uint8_t temp[2] = {new_tries, new_locked};
            if (!engage(2, (uint16_t)&ee_tries_pin, temp)) return 0;
            valide();
        }
        return 0;
    }
}

uint8_t verifier_puk(uint8_t* puk) {
    uint8_t tries_puk = eeprom_read_byte(&ee_tries_puk);
    
    // Vérifier si le PUK est bloqué
    if (tries_puk == 0) {
        return 0;
    }
    
    uint8_t correct = 1;
    for (uint8_t i = 0; i < PUK_SIZE; i++) {
        if (eeprom_read_byte(&ee_puk[i]) != puk[i]) {
            correct = 0;
            break;
        }
    }
    
    if (correct) {
        uint8_t temp[3] = {3, 0, 10};  // Reset tries_pin, locked, tries_puk
        if (!engage(3, (uint16_t)&ee_tries_pin, temp)) return 0;
        valide();
        return 1;
    } else {
        // Délai anti-brute-force : 3 secondes
        _delay_ms(3000);
        
        if (tries_puk > 0) {
            uint8_t new_tries = tries_puk - 1;
            if (!engage(1, (uint16_t)&ee_tries_puk, &new_tries)) return 0;
            valide();
        }
        return 0;
    }
}

void send_atr(uint8_t n, char* hist) {
    sendbytet0(0x3b);
    n = 0xF0 + n + 1;
    sendbytet0(n);
    sendbytet0(0x01);
    sendbytet0(0x05);
    sendbytet0(0x05);
    sendbytet0(0x00);
    sendbytet0(0x00);
    while(n--) {
        sendbytet0(*hist++);
    }
}

#define size_ver 4
const char ver_str[size_ver] PROGMEM = "1.00";

void version() {
    if (p3 != size_ver) {
        sw1 = 0x6c;
        sw2 = size_ver;
        return;
    }
    sendbytet0(ins);
    for (int i = 0; i < p3; i++) {
        sendbytet0(pgm_read_byte(ver_str + i));
    }
    sw1 = 0x90;
}

#define MAX_PERSO 32
uint8_t ee_taille_perso EEMEM = 0;
unsigned char ee_perso[MAX_PERSO] EEMEM;

void intro_perso() {
    unsigned char data[MAX_PERSO];
    if (p3 > MAX_PERSO) {
        sw1 = 0x6c;
        sw2 = MAX_PERSO;
        return;
    }
    sendbytet0(ins);
    for (int i = 0; i < p3; i++) {
        data[i] = recbytet0();
    }
    if (!engage(p3, (uint16_t)&ee_perso, data)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    uint8_t taille = p3;
    if (!engage(1, (uint16_t)&ee_taille_perso, &taille)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    sw1 = 0x90;
}

void lire_perso() {
    uint8_t taille = eeprom_read_byte(&ee_taille_perso);
    if (p3 != taille) {
        sw1 = 0x6c;
        sw2 = taille;
        return;
    }
    sendbytet0(ins);
    for (int i = 0; i < p3; i++) {
        sendbytet0(eeprom_read_byte(&ee_perso[i]));
    }
    sw1 = 0x90;
}

uint16_t ee_solde EEMEM = 0;

void LectureSolde() {
    if (p3 != 2) {
        sw1 = 0x6c;
        sw2 = 2;
        return;
    }
    sendbytet0(ins);
    uint16_t mot = eeprom_read_word(&ee_solde);
    sendbytet0(mot >> 8);
    sendbytet0(mot);
    sw1 = 0x90;
}

void credit() {
    if (p3 != 2) {
        sw1 = 0x6c;
        sw2 = 2;
        return;
    }
    sendbytet0(ins);
    
    // Lire l'ajout en big-endian
    uint16_t ajout = ((uint16_t)recbytet0() << 8) | (uint16_t)recbytet0();
    
    // Lire le solde actuel
    uint16_t solde_mot = eeprom_read_word(&ee_solde);
    
    // Calculer le nouveau montant
    uint16_t montant = solde_mot + ajout;
    
    // Vérifier le débordement
    if (montant < solde_mot) {
        sw1 = 0x61;
        return;
    }
    
    // Écrire directement avec eeprom_write_word (plus sûr)
    eeprom_write_word(&ee_solde, montant);
    
    sw1 = 0x90;
}

void Depenser() {
    if (p3 != 2) {
        sw1 = 0x6c;
        sw2 = 2;
        return;
    }
    sendbytet0(ins);
    
    // Lire le retrait en big-endian
    uint16_t retrait = ((uint16_t)recbytet0() << 8) | (uint16_t)recbytet0();
    
    // Lire le solde actuel
    uint16_t solde_mot = eeprom_read_word(&ee_solde);
    
    // Vérifier si le solde est suffisant
    if (solde_mot < retrait) {
        sw1 = 0x61;
        return;
    }
    
    // Calculer le nouveau montant
    uint16_t montant = solde_mot - retrait;
    
    // Écrire directement avec eeprom_write_word
    eeprom_write_word(&ee_solde, montant);
    
    sw1 = 0x90;
}

void cmd_verifier_pin() {
    uint8_t pin[PIN_SIZE];
    if (p3 != PIN_SIZE) {
        sw1 = 0x6c;
        sw2 = PIN_SIZE;
        return;
    }
    sendbytet0(ins);
    for (int i = 0; i < PIN_SIZE; i++) {
        pin[i] = recbytet0();
    }
    if (verifier_pin(pin)) {
        sw1 = 0x90;
    } else {
        sw1 = 0x63;
        sw2 = eeprom_read_byte(&ee_tries_pin);
    }
}

void cmd_verifier_puk() {
    uint8_t puk[PUK_SIZE];
    if (p3 != PUK_SIZE) {
        sw1 = 0x6c;
        sw2 = PUK_SIZE;
        return;
    }
    sendbytet0(ins);
    for (int i = 0; i < PUK_SIZE; i++) {
        puk[i] = recbytet0();
    }
    
    uint8_t tries_puk = eeprom_read_byte(&ee_tries_puk);
    if (tries_puk == 0) {
        sw1 = 0x69;  // Carte bloquée définitivement
        sw2 = 0x83;
        return;
    }
    
    if (verifier_puk(puk)) {
        sw1 = 0x90;
    } else {
        sw1 = 0x63;
        sw2 = eeprom_read_byte(&ee_tries_puk);
    }
}

void cmd_definir_pin() {
    uint8_t nouveau_pin[PIN_SIZE];
    if (p3 != PIN_SIZE) {
        sw1 = 0x6c;
        sw2 = PIN_SIZE;
        return;
    }
    sendbytet0(ins);
    for (int i = 0; i < PIN_SIZE; i++) {
        nouveau_pin[i] = recbytet0();
    }
    if (!engage(PIN_SIZE, (uint16_t)&ee_pin, nouveau_pin)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    uint8_t temp[3] = {3, 0, 10};  // Reset tries_pin, locked, tries_puk
    if (!engage(3, (uint16_t)&ee_tries_pin, temp)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    sw1 = 0x90;
}

void cmd_definir_puk() {
    uint8_t nouveau_puk[PUK_SIZE];
    if (p3 != PUK_SIZE) {
        sw1 = 0x6c;
        sw2 = PUK_SIZE;
        return;
    }
    sendbytet0(ins);
    for (int i = 0; i < PUK_SIZE; i++) {
        nouveau_puk[i] = recbytet0();
    }
    if (!engage(PUK_SIZE, (uint16_t)&ee_puk, nouveau_puk)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    sw1 = 0x90;
}

void cmd_lire_etat() {
    if (p3 != 3) {
        sw1 = 0x6c;
        sw2 = 3;
        return;
    }
    sendbytet0(ins);
    sendbytet0(eeprom_read_byte(&ee_locked));
    sendbytet0(eeprom_read_byte(&ee_tries_pin));
    sendbytet0(eeprom_read_byte(&ee_tries_puk));
    sw1 = 0x90;
}

void cmd_reset_carte() {
    // Réinitialiser le tampon d'abord
    eeprom_write_byte(&ee_tampon[0], VIDE);
    
    uint8_t zero = 0;
    if (!engage(1, (uint16_t)&ee_taille_perso, &zero)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    
    // IMPORTANT: Écrire le solde avec eeprom_write_word pour éviter les bugs d'endianness
    uint16_t solde_zero_word = 0;
    eeprom_write_word(&ee_solde, solde_zero_word);
    
    // PIN par défaut: "0000" en clair (pas de hash au démarrage)
    uint8_t default_pin[PIN_SIZE] = {'0', '0', '0', '0', 0, 0, 0, 0};
    if (!engage(PIN_SIZE, (uint16_t)&ee_pin, default_pin)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    
    // PUK par défaut: "00000000" en clair (pas de hash au démarrage)
    uint8_t default_puk[PUK_SIZE] = {'0', '0', '0', '0', '0', '0', '0', '0', 
                                      0, 0, 0, 0, 0, 0, 0, 0};
    if (!engage(PUK_SIZE, (uint16_t)&ee_puk, default_puk)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    
    uint8_t temp[3] = {3, 0, 10};  // Reset tries_pin, locked, tries_puk
    if (!engage(3, (uint16_t)&ee_tries_pin, temp)) {
        sw1 = 0x6f;
        return;
    }
    valide();
    
    sw1 = 0x90;
}

int main(void) {
    ACSR = 0x80;
    PORTB = 0xff;
    DDRB = 0xff;
    DDRC = 0xff;
    DDRD = 0;
    PORTC = 0xff;
    PORTD = 0xff;
    ASSR = (1 << EXCLK) + (1 << AS2);
    PRR = 0x87;
    valide();
    send_atr(6, "Carott");
    sw2 = 0;
    
    for (;;) {
        cla = recbytet0();
        ins = recbytet0();
        p1 = recbytet0();
        p2 = recbytet0();
        p3 = recbytet0();
        sw1 = 0x90;
        sw2 = 0;
        
        uint8_t locked = eeprom_read_byte(&ee_locked);
        uint8_t tries_puk = eeprom_read_byte(&ee_tries_puk);
        
        // Vérifier si la carte est bloquée définitivement (PUK épuisé)
        // CORRECTION: Autoriser le reset même si le PUK est épuisé
        if (tries_puk == 0 && !(cla == 0x81 && ins == 9)) {
            sw1 = 0x69;
            sw2 = 0x83;
            sendbytet0(sw1);
            sendbytet0(sw2);
            continue;
        }
        
        // Vérifier si la carte est verrouillée (PIN épuisé, nécessite PUK)
        // CORRECTION: Autoriser le reset (0x81, 0x09) même si verrouillée
        if (locked == 1 && cla != 0x83 && !(cla == 0x81 && ins == 9)) {
            sw1 = 0x69;
            sw2 = 0x82;
            sendbytet0(sw1);
            sendbytet0(sw2);
            continue;
        }
        
        switch (cla) {
            case 0x81:
                switch (ins) {
                    case 0: version(); break;
                    case 1: intro_perso(); break;
                    case 2: lire_perso(); break;
                    case 9: cmd_reset_carte(); break;
                    default: sw1 = 0x6d;
                }
                break;
            case 0x82:
                switch (ins) {
                    case 1: LectureSolde(); break;
                    case 2: credit(); break;
                    case 3: Depenser(); break;
                    default: sw1 = 0x6d;
                }
                break;
            case 0x83:
                switch (ins) {
                    case 1: cmd_verifier_pin(); break;
                    case 2: cmd_verifier_puk(); break;
                    case 3: cmd_definir_pin(); break;
                    case 4: cmd_definir_puk(); break;
                    case 5: cmd_lire_etat(); break;
                    default: sw1 = 0x6d;
                }
                break;
            default:
                sw1 = 0x6e;
        }
        sendbytet0(sw1);
        sendbytet0(sw2);
    }
    return 0;
}
