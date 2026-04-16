CREATE DATABASE IF NOT EXISTS stadium_booking DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE stadium_booking;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(100),
    role ENUM('admin', 'user') DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 场地表
CREATE TABLE IF NOT EXISTS venues (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL, -- 如：篮球、羽毛球、游泳
    capacity INT DEFAULT 1,
    price DECIMAL(10, 2) DEFAULT 0.00,
    status ENUM('available', 'maintenance') DEFAULT 'available',
    description TEXT
);

-- 预约表
CREATE TABLE IF NOT EXISTS reservations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    venue_id INT NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    status ENUM('pending', 'confirmed', 'cancelled') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (venue_id) REFERENCES venues(id) ON DELETE CASCADE
);

-- 插入一些初始数据
INSERT INTO venues (name, type, capacity, price, description) VALUES
('篮球场A', '篮球', 1, 100.00, '室内标准篮球场'),
('篮球场B', '篮球', 1, 100.00, '室外标准篮球场'),
('羽毛球场1', '羽毛球', 1, 50.00, '室内羽毛球场'),
('羽毛球场2', '羽毛球', 1, 50.00, '室内羽毛球场'),
('游泳池', '游泳', 50, 30.00, '标准恒温游泳池');

-- 插入管理员账号 (密码示例: admin123, 实际开发应加密)
INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin');
