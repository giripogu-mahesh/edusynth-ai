-- Migration Script: Phase 2 Database Updates
-- Run this script in your Supabase SQL Editor to update your database schema to support Phase 2 features.

-- 1. Add 'last_accessed_at' to the 'courses' table for recently accessed sorting
ALTER TABLE courses 
ADD COLUMN IF NOT EXISTS last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

-- 2. Add 'question_type' to the 'quiz_questions' table to support MCQs, True/False, and Short Answer quizzes
ALTER TABLE quiz_questions 
ADD COLUMN IF NOT EXISTS question_type TEXT DEFAULT 'mcq';

-- 3. Add 'time_spent' to the 'lesson_progress' table to track study duration on a per-lesson basis
ALTER TABLE lesson_progress 
ADD COLUMN IF NOT EXISTS time_spent INT DEFAULT 0;
