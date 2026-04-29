-- ============================================================
-- Cloud-Based Library Management System - Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE library_db;

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'user') DEFAULT 'user',
    phone VARCHAR(20),
    address TEXT,
    membership_date DATE DEFAULT (CURDATE()),
    is_active BOOLEAN DEFAULT TRUE,
    profile_pic VARCHAR(255) DEFAULT 'default.png',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Categories Table
CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Books Table
CREATE TABLE IF NOT EXISTS books (
    id INT AUTO_INCREMENT PRIMARY KEY,
    isbn VARCHAR(20) UNIQUE,
    title VARCHAR(255) NOT NULL,
    author VARCHAR(150) NOT NULL,
    publisher VARCHAR(150),
    category_id INT,
    publication_year YEAR,
    edition VARCHAR(20),
    description TEXT,
    total_copies INT DEFAULT 1,
    available_copies INT DEFAULT 1,
    cover_image VARCHAR(255) DEFAULT 'default_book.png',
    location_shelf VARCHAR(50),
    language VARCHAR(50) DEFAULT 'English',
    pages INT,
    tags VARCHAR(500),
    average_rating DECIMAL(3,2) DEFAULT 0.00,
    borrow_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
);

-- Transactions Table (Issue/Return)
CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    issue_date DATE NOT NULL DEFAULT (CURDATE()),
    due_date DATE NOT NULL,
    return_date DATE,
    status ENUM('issued', 'returned', 'overdue', 'lost') DEFAULT 'issued',
    fine_amount DECIMAL(8,2) DEFAULT 0.00,
    fine_paid BOOLEAN DEFAULT FALSE,
    renewed_count INT DEFAULT 0,
    notes TEXT,
    issued_by INT,
    returned_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
    FOREIGN KEY (issued_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (returned_by) REFERENCES users(id) ON DELETE SET NULL
);

-- Reservations Table
CREATE TABLE IF NOT EXISTS reservations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    reservation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expiry_date DATE,
    status ENUM('pending', 'ready', 'fulfilled', 'cancelled', 'expired') DEFAULT 'pending',
    notified BOOLEAN DEFAULT FALSE,
    queue_position INT DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

-- Book Reviews/Ratings Table
CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    rating INT CHECK (rating BETWEEN 1 AND 5),
    review_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_review (user_id, book_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

-- Notifications Table
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    type ENUM('due_reminder', 'overdue', 'reservation_ready', 'fine_warning', 'general') NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    sent_email BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Chat History Table (for chatbot)
CREATE TABLE IF NOT EXISTS chat_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    session_id VARCHAR(100),
    role ENUM('user', 'assistant') NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- Recurring Issues Table
CREATE TABLE IF NOT EXISTS recurring_issues (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    frequency ENUM('weekly', 'monthly') NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,
    is_active BOOLEAN DEFAULT TRUE,
    last_issued DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

-- Fine Payments Table
CREATE TABLE IF NOT EXISTS fine_payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id INT NOT NULL,
    user_id INT NOT NULL,
    amount DECIMAL(8,2) NOT NULL,
    payment_method ENUM('cash', 'online', 'waived') DEFAULT 'cash',
    payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    received_by INT,
    receipt_number VARCHAR(50),
    FOREIGN KEY (transaction_id) REFERENCES transactions(id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (received_by) REFERENCES users(id)
);

-- ============================================================
-- Seed Data
-- ============================================================

INSERT IGNORE INTO categories (name, description) VALUES
('Fiction', 'Novels and fictional stories'),
('Non-Fiction', 'Factual books and biographies'),
('Science & Technology', 'STEM related books'),
('History', 'Historical accounts and analysis'),
('Self-Help', 'Personal development and motivation'),
('Children', 'Books for young readers'),
('Mystery & Thriller', 'Suspense and crime fiction'),
('Romance', 'Love stories and relationships'),
('Biography', 'Life stories of notable people'),
('Philosophy', 'Philosophical works and thinking');

-- Default Admin (password: Admin@123)
INSERT IGNORE INTO users (name, email, password_hash, role) VALUES
('Library Admin', 'admin@library.com', 'pbkdf2:sha256:600000$samplehash', 'admin');

INSERT IGNORE INTO books (isbn, title, author, publisher, category_id, publication_year, description, total_copies, available_copies, tags, borrow_count) VALUES
('978-0-7432-7356-5', 'The Great Gatsby', 'F. Scott Fitzgerald', 'Scribner', 1, 1925, 'A story of wealth, love and the American Dream', 3, 3, 'classic,american,romance', 45),
('978-0-06-112008-4', 'To Kill a Mockingbird', 'Harper Lee', 'HarperCollins', 1, 1960, 'A gripping tale of racial injustice and moral growth', 4, 4, 'classic,justice,south', 62),
('978-0-7432-7357-2', '1984', 'George Orwell', 'Secker & Warburg', 1, 1949, 'A dystopian novel about totalitarianism', 5, 5, 'dystopia,politics,classic', 78),
('978-0-06-093546-9', 'To Kill a Mockingbird', 'Harper Lee', 'Grand Central', 1, 1960, 'Classic American literature', 2, 2, 'classic,american', 34),
('978-0-670-81302-4', 'Sapiens', 'Yuval Noah Harari', 'Harper', 2, 2011, 'A brief history of humankind', 4, 3, 'history,anthropology,science', 89),
('978-1-5011-1348-5', 'Atomic Habits', 'James Clear', 'Avery', 5, 2018, 'An easy and proven way to build good habits', 6, 5, 'habits,productivity,self-help', 102),
('978-0-525-55360-5', 'The Midnight Library', 'Matt Haig', 'Viking', 1, 2020, 'Between life and death there is a library', 3, 2, 'fiction,contemporary,life', 56),
('978-0-385-54734-9', 'Educated', 'Tara Westover', 'Random House', 9, 2018, 'A memoir about education and family', 3, 3, 'memoir,education,family', 71),
('978-1-982173-61-3', 'The Code Breaker', 'Walter Isaacson', 'Simon & Schuster', 3, 2021, 'CRISPR and the future of the human race', 2, 2, 'science,biology,technology', 38),
('978-0-593-31011-1', 'Project Hail Mary', 'Andy Weir', 'Ballantine Books', 1, 2021, 'A lone astronaut must save Earth', 4, 4, 'scifi,space,adventure', 93);

-- ============================================================
-- Useful Stored Procedures
-- ============================================================

DELIMITER //

CREATE PROCEDURE IF NOT EXISTS CalculateFine(IN trans_id INT, OUT fine DECIMAL(8,2))
BEGIN
    DECLARE due DATE;
    DECLARE ret DATE;
    DECLARE days_late INT;
    DECLARE fine_per_day DECIMAL(4,2) DEFAULT 5.00; -- ₹5 per day

    SELECT due_date, IFNULL(return_date, CURDATE())
    INTO due, ret
    FROM transactions WHERE id = trans_id;

    SET days_late = DATEDIFF(ret, due);

    IF days_late > 0 THEN
        SET fine = days_late * fine_per_day;
    ELSE
        SET fine = 0.00;
    END IF;
END //

CREATE PROCEDURE IF NOT EXISTS UpdateOverdueTransactions()
BEGIN
    UPDATE transactions
    SET status = 'overdue'
    WHERE status = 'issued'
    AND due_date < CURDATE();
END //

DELIMITER ;

-- ============================================================
-- Indexes for Performance
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_books_title ON books(title);
CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);
CREATE INDEX IF NOT EXISTS idx_transactions_user ON transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_transactions_status ON transactions(status);
CREATE INDEX IF NOT EXISTS idx_reservations_user ON reservations(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, is_read);
