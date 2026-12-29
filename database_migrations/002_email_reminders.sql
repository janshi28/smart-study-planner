-- Back up the database before running this migration.
-- Run once against the existing multi-user database.
-- Adds day-before reminder tracking and optional extra alert emails (up to 10 teammates)
-- without modifying or deleting any existing task rows.

ALTER TABLE tasks
    ADD COLUMN day_before_reminder_sent TINYINT(1) DEFAULT 0,
    ADD COLUMN extra_emails TEXT NULL;
