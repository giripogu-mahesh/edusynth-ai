# Production Database Setup Guide (Supabase)

This project uses the **Supabase Python Client SDK** (which communicates over HTTP/PostgREST) instead of an ORM like SQLAlchemy. Because of this, standard SQLAlchemy-based migration tools (like Alembic) do not apply to this codebase.

To initialize your production database in Supabase, follow these instructions to set up the schema.

---

## Step 1: Create a Production Supabase Project

1. Log in to your [Supabase Dashboard](https://supabase.com).
2. Click **New Project** and select your organization.
3. Choose a project name, database password, and select the region closest to your application hosting.
4. Wait for the database instance to provision.

---

## Step 2: Enable PostgreSQL Extensions

This application uses vector embeddings for the PDF retrieval augmented generation (RAG) feature. Before importing the schema, ensure the `vector` extension is enabled:

1. In the Supabase Dashboard sidebar, click **SQL Editor**.
2. Click **New Query**.
3. Run the following SQL to enable the vector extension:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```

---

## Step 3: Run the Database Schema SQL

Our `schema.sql` file contains the complete, consolidated relational database schema, which includes the tables:
- `courses` (with difficulty level, metadata, and timestamps)
- `modules` (with syllabus objectives)
- `lessons` (with important notes, summary, and takeaways)
- `document_chunks` (with pgvector support for RAG search)
- `quiz_questions` (with multi-type question structure)
- `lesson_progress` (with time spent tracking)
- `chat_history` (for user and AI companion logs)
- `quiz_attempts` (for student dashboard scoring history)
- `daily_study_time` (for student analytics tracking)

### Execution:
1. Open the [schema.sql](file:///c:/Users/MAHESH/OneDrive/Documents/In2pet/pdf_to_ecourse/backend/schema.sql) file.
2. Copy the entire contents of the file.
3. Go to the **SQL Editor** in your Supabase dashboard, paste the contents into a new query window, and click **Run**.

*Note: If you already had an older version of the database deployed and want to update it incrementally instead of starting fresh, you can run the files [migration.sql](file:///c:/Users/MAHESH/OneDrive/Documents/In2pet/pdf_to_ecourse/backend/migration.sql), [migration_phase2.sql](file:///c:/Users/MAHESH/OneDrive/Documents/In2pet/pdf_to_ecourse/backend/migration_phase2.sql), and [migration_phase3.sql](file:///c:/Users/MAHESH/OneDrive/Documents/In2pet/pdf_to_ecourse/backend/migration_phase3.sql) in sequence.*

---

## Step 4: Configure App Connection Credentials

Once the schema is loaded, retrieve your credentials to add them to your production environment (e.g., Render or Railway environment variables dashboard):

1. Go to **Project Settings** (gear icon) -> **API** in the Supabase sidebar.
2. Copy the **Project URL** and set it as `SUPABASE_URL`.
3. Copy the **service_role** secret API key and set it as `SUPABASE_SERVICE_KEY`.
   > [!CAUTION]
   > The `service_role` key bypasses Row Level Security (RLS) policies. Never share it, publish it, or include it in client-side code (frontend Vercel environments should use the `anon` key instead).
4. (Optional) Copy the **anon** public API key and set it as `SUPABASE_ANON_KEY`.

---

## Step 5: (Optional) Frontend Connection
For the React/Vite frontend environment variables (e.g. deployed on Vercel), set:
- `VITE_SUPABASE_URL` = Your Supabase Project URL
- `VITE_SUPABASE_ANON_KEY` = Your Supabase **anon** public key
- `VITE_API_BASE_URL` = Your deployed backend API URL (e.g. `https://pdf-to-ecourse-backend.onrender.com`)
