-- ROSCA (Rotating Savings and Credit Association) Database
-- MySQL Database Schema

-- Create Database
CREATE DATABASE IF NOT EXISTS rosca_system;
USE rosca_system;

-- Drop tables if they exist (for clean setup)
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS member_payments;
DROP TABLE IF EXISTS rosca_members;
DROP TABLE IF EXISTS roscas;
DROP TABLE IF EXISTS members;

-- Members Table
CREATE TABLE members (
    member_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(20) NOT NULL,
    address TEXT,
    national_id VARCHAR(20) UNIQUE,
    date_joined DATE NOT NULL,
    status ENUM('active', 'inactive', 'suspended') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ROSCA Groups Table
CREATE TABLE roscas (
    rosca_id INT PRIMARY KEY AUTO_INCREMENT,
    group_name VARCHAR(100) NOT NULL,
    description TEXT,
    contribution_amount DECIMAL(12,2) NOT NULL,
    cycle_duration_days INT NOT NULL DEFAULT 30,
    max_members INT NOT NULL DEFAULT 12,
    current_members INT DEFAULT 0,
    start_date DATE NOT NULL,
    status ENUM('planning', 'active', 'completed', 'cancelled') DEFAULT 'planning',
    created_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES members(member_id)
);

-- ROSCA Members (Junction Table)
CREATE TABLE rosca_members (
    rosca_member_id INT PRIMARY KEY AUTO_INCREMENT,
    rosca_id INT NOT NULL,
    member_id INT NOT NULL,
    position_number INT NOT NULL,
    payout_received BOOLEAN DEFAULT FALSE,
    payout_date DATE NULL,
    join_date DATE NOT NULL,
    status ENUM('active', 'inactive', 'defaulted') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (rosca_id) REFERENCES roscas(rosca_id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE,
    UNIQUE KEY unique_member_rosca (rosca_id, member_id),
    UNIQUE KEY unique_position (rosca_id, position_number)
);

-- Member Payments Table
CREATE TABLE member_payments (
    payment_id INT PRIMARY KEY AUTO_INCREMENT,
    rosca_id INT NOT NULL,
    member_id INT NOT NULL,
    payment_date DATE NOT NULL,
    amount_paid DECIMAL(12,2) NOT NULL,
    payment_method ENUM('cash', 'bank_transfer', 'mobile_money', 'check') DEFAULT 'cash',
    cycle_number INT NOT NULL,
    payment_status ENUM('pending', 'confirmed', 'late', 'missed') DEFAULT 'pending',
    late_fee DECIMAL(8,2) DEFAULT 0.00,
    notes TEXT,
    recorded_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (rosca_id) REFERENCES roscas(rosca_id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE,
    FOREIGN KEY (recorded_by) REFERENCES members(member_id)
);

-- Transactions Table (Payouts and other transactions)
CREATE TABLE transactions (
    transaction_id INT PRIMARY KEY AUTO_INCREMENT,
    rosca_id INT NOT NULL,
    recipient_member_id INT,
    transaction_type ENUM('payout', 'penalty', 'bonus', 'fee', 'refund') NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    transaction_date DATE NOT NULL,
    cycle_number INT NOT NULL,
    description TEXT,
    status ENUM('pending', 'completed', 'cancelled') DEFAULT 'pending',
    processed_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (rosca_id) REFERENCES roscas(rosca_id) ON DELETE CASCADE,
    FOREIGN KEY (recipient_member_id) REFERENCES members(member_id),
    FOREIGN KEY (processed_by) REFERENCES members(member_id)
);

-- Insert Sample Data

-- Insert Members
INSERT INTO members (first_name, last_name, email, phone, address, national_id, date_joined) VALUES
('Ahmed', 'Hassan', 'ahmed.hassan@email.com', '+92-300-1234567', 'Gulberg, Lahore', 'NID001', '2024-01-15'),
('Fatima', 'Khan', 'fatima.khan@email.com', '+92-301-2345678', 'DHA, Karachi', 'NID002', '2024-01-20'),
('Muhammad', 'Ali', 'muhammad.ali@email.com', '+92-302-3456789', 'Clifton, Karachi', 'NID003', '2024-01-25'),
('Ayesha', 'Sheikh', 'ayesha.sheikh@email.com', '+92-303-4567890', 'Model Town, Lahore', 'NID004', '2024-02-01'),
('Omar', 'Ahmed', 'omar.ahmed@email.com', '+92-304-5678901', 'Saddar, Rawalpindi', 'NID005', '2024-02-05'),
('Zainab', 'Malik', 'zainab.malik@email.com', '+92-305-6789012', 'Blue Area, Islamabad', 'NID006', '2024-02-10'),
('Hassan', 'Raza', 'hassan.raza@email.com', '+92-306-7890123', 'Johar Town, Lahore', 'NID007', '2024-02-15'),
('Mariam', 'Siddiqui', 'mariam.siddiqui@email.com', '+92-307-8901234', 'North Nazimabad, Karachi', 'NID008', '2024-02-20');

-- Insert ROSCA Groups
INSERT INTO roscas (group_name, description, contribution_amount, cycle_duration_days, max_members, current_members, start_date, status, created_by) VALUES
('Monthly Savers Circle', 'Monthly contribution group for small business owners', 50000.00, 30, 10, 6, '2024-03-01', 'active', 1),
('Weekly Support Group', 'Weekly contribution for quick financial support', 15000.00, 7, 8, 5, '2024-02-15', 'active', 2),
('Quarterly Investment Club', 'Quarterly high-value investment group', 200000.00, 90, 12, 3, '2024-04-01', 'planning', 3);

-- Insert ROSCA Members
INSERT INTO rosca_members (rosca_id, member_id, position_number, join_date) VALUES
-- Monthly Savers Circle members
(1, 1, 1, '2024-02-25'), -- Ahmed (creator)
(1, 2, 2, '2024-02-26'), -- Fatima
(1, 3, 3, '2024-02-27'), -- Muhammad
(1, 4, 4, '2024-02-28'), -- Ayesha
(1, 5, 5, '2024-03-01'), -- Omar
(1, 6, 6, '2024-03-02'), -- Zainab

-- Weekly Support Group members
(2, 2, 1, '2024-02-10'), -- Fatima (creator)
(2, 7, 2, '2024-02-11'), -- Hassan
(2, 8, 3, '2024-02-12'), -- Mariam
(2, 1, 4, '2024-02-13'), -- Ahmed
(2, 4, 5, '2024-02-14'), -- Ayesha

-- Quarterly Investment Club members
(3, 3, 1, '2024-03-20'), -- Muhammad (creator)
(3, 1, 2, '2024-03-21'), -- Ahmed
(3, 5, 3, '2024-03-22'); -- Omar

-- Insert Sample Payments
INSERT INTO member_payments (rosca_id, member_id, payment_date, amount_paid, payment_method, cycle_number, payment_status, recorded_by) VALUES
-- Monthly Savers Circle - Cycle 1
(1, 1, '2024-03-01', 50000.00, 'bank_transfer', 1, 'confirmed', 1),
(1, 2, '2024-03-01', 50000.00, 'mobile_money', 1, 'confirmed', 1),
(1, 3, '2024-03-02', 50000.00, 'cash', 1, 'confirmed', 1),
(1, 4, '2024-03-02', 50000.00, 'bank_transfer', 1, 'confirmed', 1),
(1, 5, '2024-03-03', 50000.00, 'mobile_money', 1, 'confirmed', 1),
(1, 6, '2024-03-03', 50000.00, 'cash', 1, 'confirmed', 1),

-- Monthly Savers Circle - Cycle 2
(1, 1, '2024-04-01', 50000.00, 'bank_transfer', 2, 'confirmed', 1),
(1, 2, '2024-04-01', 50000.00, 'mobile_money', 2, 'confirmed', 1),
(1, 3, '2024-04-02', 50000.00, 'cash', 2, 'confirmed', 1),
(1, 4, '2024-04-02', 50000.00, 'bank_transfer', 2, 'confirmed', 1),
(1, 5, '2024-04-03', 45000.00, 'mobile_money', 2, 'late', 1), -- Late payment with fee
(1, 6, '2024-04-05', 50000.00, 'cash', 2, 'confirmed', 1),

-- Weekly Support Group - Multiple cycles
(2, 2, '2024-02-15', 15000.00, 'mobile_money', 1, 'confirmed', 2),
(2, 7, '2024-02-15', 15000.00, 'cash', 1, 'confirmed', 2),
(2, 8, '2024-02-16', 15000.00, 'bank_transfer', 1, 'confirmed', 2),
(2, 1, '2024-02-16', 15000.00, 'mobile_money', 1, 'confirmed', 2),
(2, 4, '2024-02-17', 15000.00, 'cash', 1, 'confirmed', 2);

-- Update late payment with fee
UPDATE member_payments SET late_fee = 5000.00 WHERE payment_id = 11;

-- Insert Sample Transactions (Payouts)
INSERT INTO transactions (rosca_id, recipient_member_id, transaction_type, amount, transaction_date, cycle_number, description, status, processed_by) VALUES
-- Monthly Savers Circle payouts
(1, 1, 'payout', 300000.00, '2024-03-05', 1, 'First cycle payout to Ahmed Hassan', 'completed', 1),
(1, 2, 'payout', 300000.00, '2024-04-05', 2, 'Second cycle payout to Fatima Khan', 'completed', 1),

-- Weekly Support Group payouts
(2, 2, 'payout', 75000.00, '2024-02-20', 1, 'First cycle payout to Fatima Khan', 'completed', 2),
(2, 7, 'payout', 75000.00, '2024-02-27', 2, 'Second cycle payout to Hassan Raza', 'completed', 2);

-- Update payout received status
UPDATE rosca_members SET payout_received = TRUE, payout_date = '2024-03-05' WHERE rosca_id = 1 AND member_id = 1;
UPDATE rosca_members SET payout_received = TRUE, payout_date = '2024-04-05' WHERE rosca_id = 1 AND member_id = 2;
UPDATE rosca_members SET payout_received = TRUE, payout_date = '2024-02-20' WHERE rosca_id = 2 AND member_id = 2;
UPDATE rosca_members SET payout_received = TRUE, payout_date = '2024-02-27' WHERE rosca_id = 2 AND member_id = 7;

-- Create Views for Common Queries

-- View: Active ROSCA Groups with Member Count
CREATE VIEW active_roscas AS
SELECT 
    r.rosca_id,
    r.group_name,
    r.contribution_amount,
    r.cycle_duration_days,
    r.current_members,
    r.max_members,
    r.start_date,
    CONCAT(m.first_name, ' ', m.last_name) as created_by_name
FROM roscas r
JOIN members m ON r.created_by = m.member_id
WHERE r.status = 'active';

-- View: Member Payment History
CREATE VIEW member_payment_history AS
SELECT 
    mp.payment_id,
    CONCAT(m.first_name, ' ', m.last_name) as member_name,
    r.group_name,
    mp.payment_date,
    mp.amount_paid,
    mp.late_fee,
    mp.cycle_number,
    mp.payment_status,
    mp.payment_method
FROM member_payments mp
JOIN members m ON mp.member_id = m.member_id
JOIN roscas r ON mp.rosca_id = r.rosca_id
ORDER BY mp.payment_date DESC;

-- View: ROSCA Financial Summary
CREATE VIEW rosca_financial_summary AS
SELECT 
    r.rosca_id,
    r.group_name,
    r.contribution_amount,
    r.current_members,
    COALESCE(SUM(mp.amount_paid), 0) as total_collected,
    COALESCE(SUM(t.amount), 0) as total_paid_out,
    COALESCE(SUM(mp.late_fee), 0) as total_late_fees,
    COUNT(DISTINCT mp.cycle_number) as completed_cycles
FROM roscas r
LEFT JOIN member_payments mp ON r.rosca_id = mp.rosca_id AND mp.payment_status = 'confirmed'
LEFT JOIN transactions t ON r.rosca_id = t.rosca_id AND t.transaction_type = 'payout' AND t.status = 'completed'
GROUP BY r.rosca_id, r.group_name, r.contribution_amount, r.current_members;

-- Create Indexes for Performance
CREATE INDEX idx_member_payments_rosca_cycle ON member_payments(rosca_id, cycle_number);
CREATE INDEX idx_member_payments_date ON member_payments(payment_date);
CREATE INDEX idx_transactions_rosca_type ON transactions(rosca_id, transaction_type);
CREATE INDEX idx_rosca_members_rosca ON rosca_members(rosca_id);
CREATE INDEX idx_members_status ON members(status);

-- Sample Queries to Test the Database

-- 1. Get all active ROSCAs with their current status
SELECT * FROM active_roscas;

-- 2. Get payment history for a specific member
SELECT * FROM member_payment_history WHERE member_name LIKE '%Ahmed%';

-- 3. Get financial summary for all ROSCAs
SELECT * FROM rosca_financial_summary;

-- 4. Find members who haven't received their payout yet in active ROSCAs
SELECT 
    CONCAT(m.first_name, ' ', m.last_name) as member_name,
    r.group_name,
    rm.position_number
FROM rosca_members rm
JOIN members m ON rm.member_id = m.member_id
JOIN roscas r ON rm.rosca_id = r.rosca_id
WHERE rm.payout_received = FALSE AND r.status = 'active'
ORDER BY r.group_name, rm.position_number;

-- 5. Get late payments with fees
SELECT 
    CONCAT(m.first_name, ' ', m.last_name) as member_name,
    r.group_name,
    mp.payment_date,
    mp.amount_paid,
    mp.late_fee,
    mp.cycle_number
FROM member_payments mp
JOIN members m ON mp.member_id = m.member_id
JOIN roscas r ON mp.rosca_id = r.rosca_id
WHERE mp.payment_status = 'late' AND mp.late_fee > 0;