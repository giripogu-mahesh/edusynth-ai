# EduSynth AI

EduSynth AI turns PDF learning materials into structured courses with modules, lessons, quizzes, and document-grounded AI assistance.

## Stack

- **Frontend:** React, TypeScript, and Vite
- **Backend:** Python and FastAPI
- **Services:** Supabase for data and Groq for AI-generated course content

## Local development

### Backend

From the repository root, create and activate a virtual environment, install dependencies, and copy the environment template:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set the required Supabase and Groq values in `backend/.env`, then start the API:

```powershell
uvicorn main:app --reload
```

The API is available at `http://localhost:8000`; its health endpoint is `http://localhost:8000/health`.

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

For connected Supabase auth and a deployed backend, configure `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and `VITE_API_BASE_URL` in the frontend environment. Use only the public anon key in the frontend; never expose the backend service key there.

## Database

Set up the Supabase database using [`backend/database_setup_guide.md`](backend/database_setup_guide.md) and [`backend/schema.sql`](backend/schema.sql). Apply the migration files in order only when upgrading an existing schema.

## Project layout

- `backend/` — FastAPI application, PDF and AI services, and database schema
- `frontend/` — React web application
- `tests/` — project tests

## Security

Keep API credentials in environment variables. Do not commit `.env` files or put the Supabase service-role key in the frontend.
