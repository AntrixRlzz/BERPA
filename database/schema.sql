-- ============================================================
-- SistemaInventario Pro  –  Schema MySQL 8.0
-- Uso: mysql -u root -p < schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS inventario_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE inventario_db;

-- ── Usuarios ──────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  name       VARCHAR(100) NOT NULL,
  username   VARCHAR(50)  NOT NULL,
  password   VARCHAR(255) NOT NULL,                    -- bcrypt hash
  role       ENUM('admin','usuario') NOT NULL DEFAULT 'usuario',
  active     TINYINT(1)  NOT NULL DEFAULT 1,
  created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_username (username),
  INDEX idx_role   (role),
  INDEX idx_active (active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ── Inventario / Productos ────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  code         VARCHAR(30)  NOT NULL,
  description  VARCHAR(200) NOT NULL,
  category     VARCHAR(60)  NOT NULL,
  location     VARCHAR(100) NOT NULL,
  unit         VARCHAR(20)  NOT NULL DEFAULT 'piezas',
  stock        INT          NOT NULL DEFAULT 0,
  min_stock    INT          NOT NULL DEFAULT 5,
  image_path   VARCHAR(500)     NULL,
  shelf_letter CHAR(1)          NULL,                  -- hardcoded A-J
  shelf_number VARCHAR(3)       NULL,                  -- hardcoded 01-20
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_code (code),
  INDEX idx_category    (category),
  INDEX idx_stock       (stock),
  INDEX idx_description (description(50))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ── Movimientos ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS movements (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  product_id INT NOT NULL,
  type       ENUM('entrada','salida') NOT NULL,
  quantity   INT NOT NULL,
  notes      TEXT NULL,
  user_id    INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_product (product_id),
  INDEX idx_user    (user_id),
  INDEX idx_type    (type),
  INDEX idx_date    (created_at),
  CONSTRAINT fk_mov_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT,
  CONSTRAINT fk_mov_user    FOREIGN KEY (user_id)    REFERENCES users(id)    ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ── Configuración ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS settings (
  `key`  VARCHAR(60) PRIMARY KEY,
  value  TEXT        NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ── Datos iniciales (contraseñas establecidas por el backend al init) ─────
INSERT IGNORE INTO settings (`key`, value) VALUES
  ('company_name',   'Mi Empresa S.A.'),
  ('currency',       'MXN'),
  ('low_stock_alert','5'),
  ('license_expiry', DATE_FORMAT(DATE_ADD(NOW(), INTERVAL 365 DAY), '%Y-%m-%d'));
