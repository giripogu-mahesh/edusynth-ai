-- Migration Script: Phase 3 Database Updates
-- Run this script in your Supabase SQL Editor to update your database schema.

-- Create the 'daily_study_time' table to track study duration (seconds) per user per day.
CREATE TABLE IF NOT EXISTS daily_study_time (
    user_id UUID NOT NULL,
    study_date DATE NOT NULL DEFAULT CURRENT_DATE,
    seconds INT NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, study_date)
);
