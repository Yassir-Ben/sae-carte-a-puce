-- ===================================================================
-- BASE DE DONNÉES PURPLEDRAGON - VERSION AMÉLIORÉE
-- ===================================================================
-- Améliorations:
-- 1. Ajout de contraintes et index pour performances
-- 2. Ajout de triggers pour logs automatiques
-- 3. Ajout de vues pour requêtes courantes
-- 4. Gestion des bonus non transférés
-- 5. Historique complet des opérations

DROP DATABASE IF EXISTS purpledragon;
CREATE DATABASE purpledragon
DEFAULT CHARACTER SET utf8mb4 
COLLATE utf8mb4_general_ci;

USE purpledragon;

-- ===================================================================
-- TABLE ETUDIANT
-- ===================================================================
CREATE TABLE Etudiant(
    etu_num INT AUTO_INCREMENT,
    etu_nom VARCHAR(255) NOT NULL,
    etu_prenom VARCHAR(255) NOT NULL,
    etu_email VARCHAR(255),
    etu_date_inscription DATETIME DEFAULT CURRENT_TIMESTAMP,
    etu_carte_active BOOLEAN DEFAULT FALSE,
    etu_pin VARCHAR(4),  -- Code PIN (optionnel, pour référence)
    PRIMARY KEY(etu_num),
    INDEX idx_nom_prenom (etu_nom, etu_prenom)
) ENGINE=InnoDB;

-- ===================================================================
-- TABLE TYPE OPERATION
-- ===================================================================
CREATE TABLE Type(
    type_operation VARCHAR(255),
    type_description VARCHAR(500),
    PRIMARY KEY(type_operation)
) ENGINE=InnoDB;

INSERT INTO Type (type_operation, type_description) VALUES
('Bonus', 'Bonus attribué par un enseignant'),
('Bonus transféré', 'Bonus transféré sur la carte à puce'),
('Recharge', 'Recharge par carte bancaire'),
('Dépense', 'Achat de boisson (café, thé, chocolat)'),
('Initial', 'Crédit initial lors de la personnalisation');

-- ===================================================================
-- TABLE COMPTE (Operations)
-- ===================================================================
CREATE TABLE Compte(
    etu_num INT NOT NULL,
    opr_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    opr_montant DECIMAL(15,2) NOT NULL DEFAULT '0.00',
    opr_libelle VARCHAR(255),
    type_operation VARCHAR(255) NOT NULL,
    opr_localisation VARCHAR(100), -- Borne, Distributeur, Bureau
    PRIMARY KEY(etu_num, opr_date),
    FOREIGN KEY(etu_num) REFERENCES Etudiant(etu_num) ON DELETE CASCADE,
    FOREIGN KEY(type_operation) REFERENCES Type(type_operation),
    INDEX idx_type (type_operation),
    INDEX idx_date (opr_date)
) ENGINE=InnoDB;

-- ===================================================================
-- VUE: Solde total de chaque étudiant
-- ===================================================================
CREATE VIEW v_solde_etudiants AS
SELECT 
    e.etu_num,
    e.etu_nom,
    e.etu_prenom,
    COALESCE(SUM(c.opr_montant), 0.00) AS solde_total,
    e.etu_carte_active,
    e.etu_date_inscription
FROM Etudiant e
LEFT JOIN Compte c ON e.etu_num = c.etu_num
GROUP BY e.etu_num, e.etu_nom, e.etu_prenom, e.etu_carte_active, e.etu_date_inscription;

-- ===================================================================
-- VUE: Bonus non transférés
-- ===================================================================
CREATE VIEW v_bonus_non_transferes AS
SELECT 
    e.etu_num,
    e.etu_nom,
    e.etu_prenom,
    COALESCE(SUM(c.opr_montant), 0.00) AS bonus_disponible,
    COUNT(*) AS nb_bonus
FROM Etudiant e
INNER JOIN Compte c ON e.etu_num = c.etu_num
WHERE c.type_operation = 'Bonus'
GROUP BY e.etu_num, e.etu_nom, e.etu_prenom
HAVING bonus_disponible > 0;

-- ===================================================================
-- VUE: Statistiques globales
-- ===================================================================
CREATE VIEW v_statistiques AS
SELECT 
    COUNT(DISTINCT e.etu_num) AS nb_etudiants_total,
    COUNT(DISTINCT CASE WHEN e.etu_carte_active = 1 THEN e.etu_num END) AS nb_cartes_actives,
    SUM(CASE WHEN c.type_operation = 'Bonus' THEN c.opr_montant ELSE 0 END) AS total_bonus_attribues,
    SUM(CASE WHEN c.type_operation = 'Dépense' THEN ABS(c.opr_montant) ELSE 0 END) AS total_depenses,
    SUM(CASE WHEN c.type_operation = 'Recharge' THEN c.opr_montant ELSE 0 END) AS total_recharges
FROM Etudiant e
LEFT JOIN Compte c ON e.etu_num = c.etu_num;

-- ===================================================================
-- VUE: Historique récent (50 dernières opérations)
-- ===================================================================
CREATE VIEW v_historique_recent AS
SELECT 
    c.opr_date,
    e.etu_num,
    e.etu_nom,
    e.etu_prenom,
    c.type_operation,
    c.opr_montant,
    c.opr_libelle,
    c.opr_localisation
FROM Compte c
INNER JOIN Etudiant e ON c.etu_num = e.etu_num
ORDER BY c.opr_date DESC
LIMIT 50;

-- ===================================================================
-- TRIGGER: Activer automatiquement la carte lors du premier bonus
-- ===================================================================
DELIMITER //
CREATE TRIGGER trg_activer_carte_bonus
AFTER INSERT ON Compte
FOR EACH ROW
BEGIN
    IF NEW.type_operation = 'Initial' THEN
        UPDATE Etudiant 
        SET etu_carte_active = TRUE 
        WHERE etu_num = NEW.etu_num;
    END IF;
END//
DELIMITER ;

-- ===================================================================
-- PROCÉDURE STOCKÉE: Attribuer un bonus
-- ===================================================================
DELIMITER //
CREATE PROCEDURE sp_attribuer_bonus(
    IN p_etu_num INT,
    IN p_montant DECIMAL(15,2),
    IN p_commentaire VARCHAR(255)
)
BEGIN
    DECLARE student_exists INT;
    
    -- Vérifier si l'étudiant existe
    SELECT COUNT(*) INTO student_exists 
    FROM Etudiant 
    WHERE etu_num = p_etu_num;
    
    IF student_exists = 0 THEN
        SIGNAL SQLSTATE '45000' 
        SET MESSAGE_TEXT = 'Étudiant introuvable';
    END IF;
    
    -- Insérer le bonus
    INSERT INTO Compte (etu_num, opr_date, opr_montant, opr_libelle, type_operation, opr_localisation)
    VALUES (p_etu_num, NOW(), p_montant, p_commentaire, 'Bonus', 'Bureau Admin');
END//
DELIMITER ;

-- ===================================================================
-- PROCÉDURE STOCKÉE: Transférer bonus sur carte
-- ===================================================================
DELIMITER //
CREATE PROCEDURE sp_transferer_bonus(
    IN p_etu_num INT
)
BEGIN
    DECLARE total_bonus DECIMAL(15,2);
    
    -- Calculer le total des bonus non transférés
    SELECT COALESCE(SUM(opr_montant), 0.00) INTO total_bonus
    FROM Compte
    WHERE etu_num = p_etu_num 
    AND type_operation = 'Bonus';
    
    IF total_bonus > 0 THEN
        -- Marquer les bonus comme transférés
        UPDATE Compte
        SET type_operation = 'Bonus transféré'
        WHERE etu_num = p_etu_num 
        AND type_operation = 'Bonus';
    END IF;
    
    SELECT total_bonus AS montant_transfere;
END//
DELIMITER ;

-- ===================================================================
-- FONCTION: Calculer le solde sur la carte physique
-- ===================================================================
DELIMITER //
CREATE FUNCTION fn_solde_carte(p_etu_num INT) 
RETURNS DECIMAL(15,2)
DETERMINISTIC
BEGIN
    DECLARE solde DECIMAL(15,2);
    
    SELECT COALESCE(SUM(opr_montant), 0.00) INTO solde
    FROM Compte
    WHERE etu_num = p_etu_num
    AND type_operation IN ('Bonus transféré', 'Recharge', 'Dépense', 'Initial');
    
    RETURN solde;
END//
DELIMITER ;

-- ===================================================================
-- FONCTION: Calculer les bonus non transférés
-- ===================================================================
DELIMITER //
CREATE FUNCTION fn_bonus_disponible(p_etu_num INT) 
RETURNS DECIMAL(15,2)
DETERMINISTIC
BEGIN
    DECLARE bonus DECIMAL(15,2);
    
    SELECT COALESCE(SUM(opr_montant), 0.00) INTO bonus
    FROM Compte
    WHERE etu_num = p_etu_num
    AND type_operation = 'Bonus';
    
    RETURN bonus;
END//
DELIMITER ;

-- ===================================================================
-- DONNÉES DE TEST
-- ===================================================================
INSERT INTO Etudiant (etu_num, etu_nom, etu_prenom, etu_email, etu_carte_active) VALUES
((1, 'Thompson', 'Allan', 'allan.thompson@iut.fr', TRUE),
(2, 'Castafiore', 'Bianca', 'bianca.castafiore@iut.fr', TRUE),
(3, 'Lampion', 'Séraphin', 'seraphin.lampion@iut.fr', TRUE),
(4, 'Da Figueira', 'Oliveira', 'oliveira.figueira@iut.fr', TRUE),
(5, 'Roberto', 'Rastapopoulos', 'rastapopoulos@iut.fr', FALSE);


-- Opérations pour Thompson (etu_num = 1)
INSERT INTO Compte (etu_num, opr_date, opr_montant, opr_libelle, type_operation, opr_localisation) VALUES
(1, '2024-01-15 09:00:00', 1.00, 'Bonus initial inscription', 'Initial', 'Bureau Admin'),
(1, '2024-01-20 15:18:44', -0.20, 'Café', 'Dépense', 'Distributeur Bat A'),
(1, '2024-02-11 11:14:05', -0.20, 'Chocolat', 'Dépense', 'Distributeur Bat B'),
(1, '2024-02-24 15:20:20', -0.20, 'Café', 'Dépense', 'Distributeur Bat A');

-- Opérations pour Castafiore (etu_num = 2)
INSERT INTO Compte (etu_num, opr_date, opr_montant, opr_libelle, type_operation, opr_localisation) VALUES
(2, '2024-01-10 08:00:00', 1.00, 'Bonus initial inscription', 'Initial', 'Bureau Admin'),
(2, '2024-01-15 11:18:32', 1.00, 'Atelier avec Dupont', 'Bonus transféré', 'Borne recharge'),
(2, '2024-02-04 15:24:35', 1.00, 'Projet avec Pr Tournesol', 'Bonus transféré', 'Borne recharge'),
(2, '2024-02-06 15:24:35', -0.20, 'Thé', 'Dépense', 'Distributeur Bat C'),
(2, '2024-02-26 15:23:32', 1.00, 'Chanson opéra pour Haddock', 'Bonus', 'Bureau Admin');

-- Opérations pour Lampion (etu_num = 3)
INSERT INTO Compte (etu_num, opr_date, opr_montant, opr_libelle, type_operation, opr_localisation) VALUES
(3, '2024-01-18 10:00:00', 1.00, 'Bonus initial inscription', 'Initial', 'Bureau Admin');

-- Opérations pour Da Figueira (etu_num = 4)
INSERT INTO Compte (etu_num, opr_date, opr_montant, opr_libelle, type_operation, opr_localisation) VALUES
(4, '2024-01-13 09:30:00', 1.00, 'Bonus initial inscription', 'Initial', 'Bureau Admin'),
(4, '2024-02-21 13:10:40', -0.20, 'Café', 'Dépense', 'Distributeur Bat A');

-- ===================================================================
-- REQUÊTES DE VÉRIFICATION
-- ===================================================================
-- SELECT * FROM v_solde_etudiants;
-- SELECT * FROM v_bonus_non_transferes;
-- SELECT * FROM v_statistiques;
-- SELECT * FROM v_historique_recent;

-- Tester les fonctions
-- SELECT etu_num, etu_nom, fn_solde_carte(etu_num) AS solde_carte, fn_bonus_disponible(etu_num) AS bonus_dispo FROM Etudiant;

-- Tester la procédure d'attribution de bonus
-- CALL sp_attribuer_bonus(1, 1.00, 'Excellent travail en TP');

-- Tester la procédure de transfert de bonus
-- CALL sp_transferer_bonus(2);
