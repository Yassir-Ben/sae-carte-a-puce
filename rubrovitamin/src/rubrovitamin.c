/*
 * ===================================================================
 * FICHIER rubrovitamin.c 
 * ===================================================================
 */

// --- Includes ---
#include <avr/io.h>
#include <stdint.h>
#include <avr/eeprom.h>
#include <avr/pgmspace.h> 

// --- Déclarations de bas niveau (Prototypes pour io.c) ---
void sendbytet0(uint8_t b);
uint8_t recbytet0(void);
void atr(uint8_t n, char* hist); 

// --- Variables globales  ---
uint8_t cla, ins, p1, p2, p3; 
uint8_t sw1, sw2;             

/*
 * ===================================================================
 * ATR 
 * ===================================================================
 */
void atr(uint8_t n, char* hist)
{
    sendbytet0(0x3b);	// définition du protocole

    n = 0xF0 + n + 1 ;
    sendbytet0(n);		// nombre d'octets d'historique
    sendbytet0(0x01); //TA 
    sendbytet0(0x05); //TB
    sendbytet0(0x05); //TC 
    sendbytet0(0x00); //TD protocole t=0
    sendbytet0(0x00); //CAT 

    while(n--)		// Boucle d'envoi des octets d'historique
    {
        sendbytet0(*hist++);
    }
}


/*
 * ===================================================================
 * CLASSE 0x81: Personnalisation 
 * ===================================================================
 */

// --- Version (INS 0x00) ---
#define size_ver 4
const char ver_str[size_ver] PROGMEM = "1.00";

void version(){
    int i;
    if (p3!=size_ver) {
        sw1=0x6c;
        sw2=size_ver;
        return;
    }
    sendbytet0(ins); // acquittement
    for(i=0;i<p3;i++) {
        sendbytet0(pgm_read_byte(ver_str+i));
    }
    sw1=0x90;
}

// --- Introduire Personnalisation (INS 0x01) ---
#define MAX_PERSO 32
uint8_t ee_taille_perso EEMEM = 0;
unsigned char ee_perso[MAX_PERSO] EEMEM;

void intro_perso() {
    int i;
    unsigned char data[MAX_PERSO];

    if (p3 > MAX_PERSO) {
        sw1=0x6c;
        sw2=MAX_PERSO;
        return;
    }
    sendbytet0(ins); // acquitement

    for(i=0;i<p3;i++){
        data[i]=recbytet0();
    }

    eeprom_write_block(data, ee_perso, p3);
    eeprom_write_byte(&ee_taille_perso, p3);
    sw1=0x90;
}

// --- Lire Personnalisation (INS 0x02) ---
void lire_perso() {
    int i;
    uint8_t taille;
    taille = eeprom_read_byte(&ee_taille_perso);

    if (p3 != taille) {
        sw1=0x6c;
        sw2=taille;
        return;
    }
    sendbytet0(ins);

    for (i=0; i<p3; i++){
        sendbytet0(eeprom_read_byte(&ee_perso[i]));
    }
    sw1=0x90;
}

/*
 * ===================================================================
 * CLASSE 0x82: Gestion de Paiement (Code du PDF)
 * ===================================================================
 */

uint16_t ee_solde EEMEM = 0;

// --- Lire Solde (INS 0x01) ---
void LectureSolde () {
    if (p3 != 2) {
        sw1 = 0x6c;
        sw2 = 2;
        return;
    }

   
    sendbytet0(ins); 
    

    uint16_t mot = eeprom_read_word(&ee_solde);
    sendbytet0(mot >> 8); // Poids fort en premier (Big Endian)
    sendbytet0(mot);      // Poids faible ensuite
    sw1 = 0x90;
}

// --- Créditer (INS 0x02) ---
void credit() {
    if (p3 != 2){
        sw1=0x6c;
        sw2 = 2;
        return;
    }
    sendbytet0(ins);

    uint16_t ajout = ((uint16_t) recbytet0() << 8) + (uint16_t)recbytet0();

    uint16_t solde_mot = eeprom_read_word(&ee_solde);
    uint16_t montant = ajout + solde_mot;

    if (montant < ajout) { // check overflow
        sw1 = 0x61;
        return;
    }
    eeprom_write_word(&ee_solde, montant);
    sw1 = 0x90;
}

// --- Débiter (INS 0x03) ---
void Depenser(){
    if (p3 != 2) {
        sw1 = 0x6c;
        sw2 = 2;
        return;
    }

    // --- CORRECTION ---
    sendbytet0(ins); // ÉTAIT sendbyteto
    // --- FIN CORRECTION ---

    // Réception en Big Endian
    uint16_t retrait = ((uint16_t)recbytet0()<<8) + (uint16_t)recbytet0();

    uint16_t solde_mot = eeprom_read_word(&ee_solde);

    if (solde_mot < retrait) {
        sw1=0x61; // solde insuffisant
        return;
    }

    uint16_t montant = solde_mot - retrait;
    eeprom_write_word(&ee_solde, montant);
    sw1 = 0x90;
}

/*
 * ===================================================================
 * Programme Principal 
 * ===================================================================
 */
int main(void)
{
    // initialisation des ports (de votre TP1)
	ACSR=0x80;
	PORTB=0xff;
	DDRB=0xff;
	DDRC=0xff;
	DDRD=0;
	PORTC=0xff;
	PORTD=0xff;
	ASSR=(1<<EXCLK)+(1<<AS2);
	PRR=0x87;

	// ATR (du TP1, mais avec "Carott")
    atr(6,"Carott");

	sw2=0;

    // Boucle de traitement des commandes
    for(;;)
    {
        // lecture de l'entête
        cla=recbytet0();
        ins=recbytet0();
        p1=recbytet0();
        p2=recbytet0();
        p3=recbytet0();

        sw1=0x90; // Par défaut OK
        sw2=0;

        switch (cla)
        {
        case 0x81: // Classe Personnalisation
            switch(ins)
            {
            case 0:
                version();
                break;
            case 1:
                intro_perso();
                break;
            case 2:
                lire_perso();
                break;
            default:
                sw1=0x6d; // code erreur ins inconnu
            }
            break;

        case 0x82: // Classe Paiement
            switch(ins)
            {
            case 1:
                LectureSolde();
                break;
            case 2:
                credit();
                break;
            case 3:
                Depenser();
                break;
            default:
                sw1=0x6d; // code erreur ins inconnu
            }
            break;

        default:
            sw1 = 0x6e; // code erreur classe inconnue
        }
        sendbytet0(sw1); // envoi du status word
        sendbytet0(sw2);
    }
    return 0;
}
