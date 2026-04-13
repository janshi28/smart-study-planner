-- Create the database
CREATE DATABASE IF NOT EXISTS smart_study_planner;
USE smart_study_planner;

-- Create the tasks table
CREATE TABLE IF NOT EXISTS tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    subject VARCHAR(100),
    priority INT DEFAULT 2,
    duration FLOAT DEFAULT 0,
    deadline_date DATE,
    deadline_time TIME,
    notes TEXT,
    status VARCHAR(50) DEFAULT 'todo',
    phone_number VARCHAR(20),
    reminder_sent INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Add some indexes for faster queries
ALTER TABLE tasks ADD INDEX idx_deadline_date (deadline_date);
ALTER TABLE tasks ADD INDEX idx_status (status);
ALTER TABLE tasks ADD INDEX idx_created_at (created_at);

-- Create the weekly_plans table for storing weekly plans
CREATE TABLE IF NOT EXISTS weekly_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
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
    UNIQUE KEY unique_week (week_start_date)
);
