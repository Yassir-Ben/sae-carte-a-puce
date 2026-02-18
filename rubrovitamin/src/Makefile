# Makefile pour Rubrovitamin et Rubrovitamin2

# Processeur cible
PROC = -mmcu=atmega328p
IDIR = -I/usr/lib/avr/include/avr
CC   = avr-gcc

# Sources et noms des projets
PROJECTS = rubrovitamin rubrovitamin2
IONAME   = io.c

# Options générales
CFLAGS = -c -Wall -Ofast $(PROC) $(IDIR)

# --------------------------------------------------
# Targets principales : build pour tous les projets
# --------------------------------------------------
all: $(PROJECTS)

# --------------------------------------------------
# Règle générique pour chaque projet
# --------------------------------------------------
$(PROJECTS):
	@echo "Compilation du projet $@"
	$(CC) $(CFLAGS) $@.c -o $@.o
	$(CC) -c -Wall $(IONAME) $(PROC) $(IDIR)
	$(CC) -o $@.elf $@.o io.o $(PROC)
	avr-objcopy -R .eeprom -R .eesafe -R .fuse -R .lock -R .signature -O ihex $@.elf $@.hex
	avr-objcopy --no-change-warnings -j .eeprom --change-section-lma .eeprom=0 -O ihex $@.elf $@.eep

# --------------------------------------------------
# Nettoyage
# --------------------------------------------------
clean:
	rm -f *.o *.elf *.hex *.eep

# --------------------------------------------------
# Programmer un projet sur la carte
# Usage: make prog PROJ=rubrovitamin
# --------------------------------------------------
prog:
	@if [ -z "$(PROJ)" ]; then echo "Définir PROJ=rubrovitamin ou rubrovitamin2"; exit 1; fi
	@echo "Programmation de la carte pour le projet $(PROJ)"
	@if [ -e /dev/ttyACM0 ]; then \
		avrdude -c avrisp -p m328p -P /dev/ttyACM0 -b 19200 -U flash:w:"./$(PROJ).hex":a -U eeprom:w:"./$(PROJ).eep":a; \
	fi
	@if [ -e /dev/ttyACM1 ]; then \
		avrdude -c avrisp -p m328p -P /dev/ttyACM1 -b 19200 -U flash:w:"./$(PROJ).hex":a -U eeprom:w:"./$(PROJ).eep":a; \
	fi
	@if [ -e /dev/ttyUSB0 ]; then \
		avrdude -c avrisp -p m328p -P /dev/ttyUSB0 -b 19200 -U flash:w:"./$(PROJ).hex":a -U eeprom:w:"./$(PROJ).eep":a; \
	fi
	@if [ -e /dev/ttyUSB1 ]; then \
		avrdude -c avrisp -p m328p -P /dev/ttyUSB1 -b 19200 -U flash:w:"./$(PROJ).hex":a -U eeprom:w:"./$(PROJ).eep":a; \
	fi
