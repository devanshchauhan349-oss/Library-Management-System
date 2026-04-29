-- ============================================================
-- Cloud Library Management System - Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE library_db;

-- ─── USERS ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(120) NOT NULL,
    email         VARCHAR(180) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('admin','user') DEFAULT 'user',
    phone         VARCHAR(20),
    address       TEXT,
    avatar        VARCHAR(255),
    is_active     TINYINT(1) DEFAULT 1,
    fine_balance  DECIMAL(8,2) DEFAULT 0.00,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Default admin account (password: Admin@1234)
INSERT INTO users (name, email, password_hash, role) VALUES
('Library Admin', 'admin@library.com',
 'pbkdf2:sha256:600000$...replace_with_hashed...',  -- replaced at runtime
 'admin');

-- ─── CATEGORIES ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS categories (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO categories (name) VALUES
('Fiction'),('Non-Fiction'),('Science'),('Technology'),('History'),
('Biography'),('Self-Help'),('Philosophy'),('Arts'),('Children');

-- ─── BOOKS ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS books (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    isbn            VARCHAR(20) UNIQUE,
    title           VARCHAR(255) NOT NULL,
    author          VARCHAR(255) NOT NULL,
    publisher       VARCHAR(255),
    category_id     INT,
    year_published  YEAR,
    total_copies    INT DEFAULT 1,
    available_copies INT DEFAULT 1,
    cover_image     VARCHAR(255),
    description     TEXT,
    tags            VARCHAR(500),
    language        VARCHAR(50) DEFAULT 'English',
    pages           INT,
    rating          DECIMAL(3,2) DEFAULT 0.00,
    borrow_count    INT DEFAULT 0,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
);

-- ─── TRANSACTIONS (Issue / Return) ───────────────────────────
CREATE TABLE IF NOT EXISTS transactions (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    user_id       INT NOT NULL,
    book_id       INT NOT NULL,
    issue_date    DATE NOT NULL DEFAULT (CURDATE()),
    due_date      DATE NOT NULL,
    return_date   DATE,
    status        ENUM('issued','returned','overdue','renewed') DEFAULT 'issued',
    fine_amount   DECIMAL(8,2) DEFAULT 0.00,
    fine_paid     TINYINT(1) DEFAULT 0,
    renewed_count INT DEFAULT 0,
    notes         TEXT,
    issued_by     INT,                -- admin who issued
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)   REFERENCES users(id)  ON DELETE CASCADE,
    FOREIGN KEY (book_id)   REFERENCES books(id)  ON DELETE CASCADE,
    FOREIGN KEY (issued_by) REFERENCES users(id)  ON DELETE SET NULL
);

-- ─── RESERVATIONS ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS reservations (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    user_id        INT NOT NULL,
    book_id        INT NOT NULL,
    reserved_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at     DATETIME,
    status         ENUM('pending','ready','cancelled','fulfilled') DEFAULT 'pending',
    notified       TINYINT(1) DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

-- ─── REVIEWS ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS reviews (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    book_id    INT NOT NULL,
    rating     TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    review     TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_review (user_id, book_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

-- ─── NOTIFICATIONS ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS notifications (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT NOT NULL,
    type       ENUM('due_reminder','overdue','reservation','fine','general') NOT NULL,
    title      VARCHAR(255),
    message    TEXT NOT NULL,
    is_read    TINYINT(1) DEFAULT 0,
    sent_email TINYINT(1) DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ─── CHATBOT LOGS ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS chatbot_logs (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT,
    session_id VARCHAR(100),
    user_msg   TEXT NOT NULL,
    bot_reply  TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ─── FINE PAYMENTS ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS fine_payments (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    user_id        INT NOT NULL,
    transaction_id INT,
    amount         DECIMAL(8,2) NOT NULL,
    payment_method ENUM('cash','online','waived') DEFAULT 'cash',
    paid_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
    received_by    INT,
    FOREIGN KEY (user_id)        REFERENCES users(id)        ON DELETE CASCADE,
    FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE SET NULL,
    FOREIGN KEY (received_by)    REFERENCES users(id)        ON DELETE SET NULL
);

-- ─── SETTINGS ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS settings (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    setting_key   VARCHAR(100) NOT NULL UNIQUE,
    setting_value TEXT,
    description   VARCHAR(255)
);

INSERT INTO settings (setting_key, setting_value, description) VALUES
('fine_per_day',          '2.00',  'Fine amount per day overdue (INR)'),
('loan_period_days',      '14',    'Default loan period in days'),
('max_books_per_user',    '3',     'Maximum books a user can borrow at once'),
('reservation_expiry_h',  '48',    'Reservation expiry in hours after book becomes available'),
('reminder_days_before',  '2',     'Days before due date to send reminder'),
('library_name',          'CloudLib','Library display name'),
('library_email',         'admin@library.com','Library contact email');

-- ─── INDEXES ──────────────────────────────────────────────────
CREATE INDEX idx_books_title   ON books(title);
CREATE INDEX idx_books_author  ON books(author);
CREATE INDEX idx_trans_user    ON transactions(user_id);
CREATE INDEX idx_trans_book    ON transactions(book_id);
CREATE INDEX idx_trans_status  ON transactions(status);
CREATE INDEX idx_notif_user    ON notifications(user_id, is_read);
