CREATE DATABASE investify;

USE investify;

CREATE TABLE users(
id INT PRIMARY KEY AUTO_INCREMENT,
username VARCHAR(100),
email VARCHAR(100) UNIQUE,
password TEXT
);

CREATE TABLE wallet(
id INT PRIMARY KEY AUTO_INCREMENT,
user_id INT,
balance FLOAT DEFAULT 0
);

CREATE TABLE transactions(
id INT PRIMARY KEY AUTO_INCREMENT,
user_id INT,
type VARCHAR(100),
stock_name VARCHAR(100),
amount FLOAT,
status VARCHAR(100),
created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE watchlist(
id INT PRIMARY KEY AUTO_INCREMENT,
user_id INT,
stock_name VARCHAR(100)
);