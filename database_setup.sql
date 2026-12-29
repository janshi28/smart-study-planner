-- Create the database
CREATE DATABASE IF NOT EXISTS smart_study_planner;
USE smart_study_planner;

-- Create the users table before user-owned data.
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(254) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB;

-- Create the tasks table
CREATE TABLE IF NOT EXISTS tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    subject VARCHAR(100),
    priority INT DEFAULT 2,
    duration FLOAT DEFAULT 0,
    deadline_date DATE,
    deadline_time TIME,
    notes TEXT,
    status VARCHAR(50) DEFAULT 'todo',
    phone_number VARCHAR(20),
    extra_emails TEXT NULL,
    reminder_sent INT DEFAULT 0,
    day_before_reminder_sent TINYINT(1) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_tasks_user_created (user_id, created_at),
    INDEX idx_deadline_date (deadline_date),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at),
    CONSTRAINT fk_tasks_user FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB;

-- Create the weekly_plans table for storing weekly plans
CREATE TABLE IF NOT EXISTS weekly_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    week_start_date DATE NOT NULL,
    monday_plan TEXT,
    tuesday_plan TEXT,
    wednesday_plan TEXT,
    thursday_plan TEXT,
    friday_plan TEXT,
    saturday_plan TEXT,
    sunday_plan TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_weekly_plans_user (user_id),
    UNIQUE KEY uq_weekly_plans_user_week (user_id, week_start_date),
    CONSTRAINT fk_weekly_plans_user FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB;
