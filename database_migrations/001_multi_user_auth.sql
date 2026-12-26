-- Back up the database before running this migration.
-- Run once against the existing single-user installation.
-- user_id remains nullable until create-first-user and finalize-user-ownership run.

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(254) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB;

ALTER TABLE tasks
    ADD COLUMN user_id INT NULL,
    ADD INDEX idx_tasks_user_created (user_id, created_at),
    ADD CONSTRAINT fk_tasks_user
        FOREIGN KEY (user_id) REFERENCES users(id);

ALTER TABLE weekly_plans
    DROP INDEX unique_week,
    ADD COLUMN user_id INT NULL,
    ADD INDEX idx_weekly_plans_user (user_id),
    ADD CONSTRAINT fk_weekly_plans_user
        FOREIGN KEY (user_id) REFERENCES users(id),
    ADD UNIQUE KEY uq_weekly_plans_user_week (user_id, week_start_date);
