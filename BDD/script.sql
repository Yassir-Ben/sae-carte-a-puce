-- ======================================================
-- CREATION DE LA BASE
-- ======================================================
DROP DATABASE IF EXISTS BDD_Carte_a_puce;
CREATE DATABASE BDD_Carte_a_puce;
USE BDD_Carte_a_puce;


-- ======================================================
-- TABLE : Users
-- ======================================================
CREATE TABLE Users (
id_user INT AUTO_INCREMENT PRIMARY KEY,
firstname VARCHAR(50) NOT NULL,
lastname VARCHAR(50) NOT NULL,
email VARCHAR(100) NOT NULL UNIQUE
);


-- ======================================================
-- TABLE : Cartes
-- ======================================================
CREATE TABLE Cartes (
id_carte INT AUTO_INCREMENT PRIMARY KEY,
uid VARCHAR(32) NOT NULL UNIQUE,
id_user INT NULL,
balance DECIMAL(6,2) NOT NULL DEFAULT 0.00,
status ENUM('uninitialized', 'active', 'blocked') NOT NULL DEFAULT 'uninitialized',
initialized_at DATETIME NULL,
pin VARCHAR(255) NULL,
puk VARCHAR(255) NULL,
created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

CONSTRAINT fk_cards_user
FOREIGN KEY (id_user) REFERENCES Users(id_user)
ON DELETE SET NULL
);


-- ======================================================
-- TABLE : Transactions
-- ======================================================
CREATE TABLE Transactions (
id_transaction INT AUTO_INCREMENT PRIMARY KEY,
id_carte INT NOT NULL,
product_name VARCHAR(50) NULL,
type ENUM('purchase', 'reload') NOT NULL,
amount DECIMAL(6,2) NOT NULL,
date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

CONSTRAINT fk_transactions_card
FOREIGN KEY (id_carte) REFERENCES Cartes(id_carte)
ON DELETE CASCADE
);



-- ======================================================
-- INSERTION : Users (3 utilisateurs test)
-- ======================================================
INSERT INTO Users (firstname, lastname, email) VALUES
('Lucas', 'Durand', 'lucas.durand@example.com'),
('Emma', 'Bernard', 'emma.bernard@example.com'),
('Kevin', 'Martin', 'kevin.martin@example.com');


-- ======================================================
-- INSERTION : Cartes (avec PIN/PUK hashés en SHA-256)
-- (pseudo-hashs ici -> à remplacer si tu veux faire du vrai hashing)
-- ======================================================
INSERT INTO Cartes (uid, id_user, balance, status, initialized_at, pin, puk)
VALUES
('A1B2C3D4E5', 1, 12.50, 'active', '2025-01-10 14:20:00',
SHA2('1234',256), SHA2('999999',256)), -- Carte de Lucas

('F6G7H8I9J0', 2, 3.20, 'blocked', '2025-01-11 09:40:00',
SHA2('5678',256), SHA2('888888',256)), -- Carte d'Emma (bloquée)

('K1L2M3N4O5', 3, 0.00, 'uninitialized', NULL,
NULL, NULL); -- Carte de Kevin (non initialisée)



-- ======================================================
-- INSERTION : Transactions (6 transactions réalistes)
-- ======================================================

-- Carte 1 (Lucas)
INSERT INTO Transactions (id_carte, product_name, type, amount, date) VALUES
(1, 'Café long', 'purchase', 1.20, '2025-01-12 08:10:00'),
(1, 'Chocolat chaud','purchase', 1.50, '2025-01-12 14:32:00'),
(1, NULL, 'reload', 10.00,'2025-01-13 09:00:00');

-- Carte 2 (Emma) — bloquée mais transactions antérieures
INSERT INTO Transactions (id_carte, product_name, type, amount, date) VALUES
(2, 'Thé menthe', 'purchase', 1.00, '2025-01-10 12:20:00'),
(2, NULL, 'reload', 5.00, '2025-01-10 18:45:00');

-- Carte 3 (Kevin) — non initialisée → aucune transaction sauf recharge test
INSERT INTO Transactions (id_carte, product_name, type, amount, date) VALUES
(3, NULL, 'reload', 5.00, '2025-01-15 16:00:00');