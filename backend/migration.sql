-- Migration Script: Phase 1 Database Updates
-- Run this script in your Supabase SQL Editor to update the database schema.

-- 1. Enable the vector extension for RAG embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. Add new columns to the 'courses' table
ALTER TABLE courses 
ADD COLUMN IF NOT EXISTS estimated_learning_time TEXT,
ADD COLUMN IF NOT EXISTS prerequisites TEXT[] DEFAULT '{}'::TEXT[],
ADD COLUMN IF NOT EXISTS difficulty_level TEXT;

-- 3. Add new columns to the 'lessons' table
ALTER TABLE lessons 
ADD COLUMN IF NOT EXISTS important_notes TEXT[] DEFAULT '{}'::TEXT[],
ADD COLUMN IF NOT EXISTS real_world_examples TEXT[] DEFAULT '{}'::TEXT[],
ADD COLUMN IF NOT EXISTS summary TEXT;

-- 4. Create the 'document_chunks' table for local RAG
CREATE TABLE IF NOT EXISTS document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id UUID REFERENCES courses(id) ON DELETE CASCADE NOT NULL,
    content TEXT NOT NULL,
    embedding vector(1536) NULL
);
