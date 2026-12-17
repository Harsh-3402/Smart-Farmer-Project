CREATE DATABASE IF NOT EXISTS smart_farmer CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smart_farmer;

CREATE TABLE IF NOT EXISTS farmers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  phone VARCHAR(15),
  password_hash VARCHAR(255) NOT NULL,
  village VARCHAR(100),
  district VARCHAR(100),
  state VARCHAR(100) DEFAULT 'Maharashtra',
  language ENUM('en','mr') NOT NULL DEFAULT 'en',
  role ENUM('farmer','admin') NOT NULL DEFAULT 'farmer',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS crop_disease_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  farmer_id INT NOT NULL,
  crop_name VARCHAR(60),
  image_path VARCHAR(255) NOT NULL,
  predicted_label VARCHAR(120) NOT NULL,
  confidence DECIMAL(5,2) NOT NULL,
  is_uncertain TINYINT(1) NOT NULL DEFAULT 1,
  is_demo TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS market_prices (
  id INT AUTO_INCREMENT PRIMARY KEY,
  crop VARCHAR(60) NOT NULL,
  market VARCHAR(80) NOT NULL,
  price_date DATE NOT NULL,
  price_per_kg DECIMAL(8,2) NOT NULL,
  is_sample TINYINT(1) NOT NULL DEFAULT 1,
  UNIQUE KEY uq_price (crop, market, price_date),
  INDEX idx_crop_market (crop, market, price_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS price_predictions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  farmer_id INT NOT NULL,
  crop VARCHAR(60) NOT NULL,
  market VARCHAR(80) NOT NULL,
  current_price DECIMAL(8,2),
  predicted_json TEXT NOT NULL,
  trend ENUM('up','down','stable') NOT NULL,
  change_pct DECIMAL(6,2) NOT NULL,
  recommendation VARCHAR(30) NOT NULL,
  is_sample_data TINYINT(1) NOT NULL DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS demand_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  farmer_id INT NOT NULL,
  batch_id VARCHAR(36) NOT NULL,
  crop VARCHAR(60) NOT NULL,
  season VARCHAR(20) NOT NULL,
  location VARCHAR(100) NOT NULL,
  period_no INT NOT NULL,
  quantity_kg DECIMAL(12,2) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS demand_predictions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  farmer_id INT NOT NULL,
  batch_id VARCHAR(36) NOT NULL,
  crop VARCHAR(60) NOT NULL,
  season VARCHAR(20) NOT NULL,
  location VARCHAR(100) NOT NULL,
  predicted_demand_kg DECIMAL(12,2) NOT NULL,
  demand_level ENUM('high','medium','low') NOT NULL,
  suggested_production_kg DECIMAL(12,2) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS chatbot_history (
  id INT AUTO_INCREMENT PRIMARY KEY,
  farmer_id INT NOT NULL,
  language VARCHAR(5) NOT NULL,
  user_message TEXT NOT NULL,
  bot_reply TEXT NOT NULL,
  source VARCHAR(20) NOT NULL DEFAULT 'knowledge_base',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS profit_calculations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  farmer_id INT NOT NULL,
  crop VARCHAR(60) NOT NULL,
  land_acres DECIMAL(8,2) NOT NULL,
  seed_cost DECIMAL(12,2) NOT NULL,
  fertilizer_cost DECIMAL(12,2) NOT NULL,
  pesticide_cost DECIMAL(12,2) NOT NULL,
  labour_cost DECIMAL(12,2) NOT NULL,
  irrigation_cost DECIMAL(12,2) NOT NULL,
  transport_cost DECIMAL(12,2) NOT NULL,
  production_kg DECIMAL(12,2) NOT NULL,
  selling_price DECIMAL(8,2) NOT NULL,
  total_investment DECIMAL(14,2) NOT NULL,
  revenue DECIMAL(14,2) NOT NULL,
  net_profit DECIMAL(14,2) NOT NULL,
  profit_pct DECIMAL(8,2) NOT NULL,
  cost_per_kg DECIMAL(10,2) NOT NULL,
  breakeven_price DECIMAL(10,2) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
) ENGINE=InnoDB;
