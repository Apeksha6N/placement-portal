-- ============================================================
--  Placement Portal — Database Schema
--  Run this once on your MySQL/RDS instance
--  Command: mysql -u admin -p < db_schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS placement_portal;
USE placement_portal;

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    email      VARCHAR(150) NOT NULL UNIQUE,
    password   VARCHAR(256) NOT NULL,
    branch     VARCHAR(50),
    year       VARCHAR(10),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- File uploads table
CREATE TABLE IF NOT EXISTS uploads (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    filename    VARCHAR(255) NOT NULL,
    file_type   ENUM('resume','notes','other') DEFAULT 'other',
    s3_key      VARCHAR(512),
    s3_url      TEXT,
    description TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Portfolio info table
CREATE TABLE IF NOT EXISTS portfolio_info (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    user_id   INT NOT NULL UNIQUE,
    skills    TEXT,
    projects  TEXT,
    linkedin  VARCHAR(255),
    github    VARCHAR(255),
    bio       TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Backup log table
CREATE TABLE IF NOT EXISTS backup_log (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    backup_key VARCHAR(512),
    status     VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── Sample Data (optional, for demo) ──────────────────────────
INSERT IGNORE INTO users (name, email, password, branch, year) VALUES
('Demo Student', 'demo@placement.com',
 SHA2('demo123', 256), 'Computer Science', '3rd Year');

SELECT 'Database setup complete!' AS status;
