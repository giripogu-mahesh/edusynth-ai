# EduSynth AI | From PDF to interactive course

Upload a PDF to generate lessons and quizzes, ask questions about the source material and track your progress. The React interface talks to a FastAPI backend backed by Supabase.

## How a question reaches the tutor

```mermaid
flowchart TD
  A["PDF upload"] --> B["Extract text or use OCR"]
  B --> C["Generate lessons and quizzes"]
  B --> D["Store course passages and embeddings"]
  E["Student question"] --> F["Embed with FastEmbed"]
  D --> G["Rank passages within this course"]
  F --> G
  G --> H["Up to five passages"]
  H --> I["Generate tutor response"]
  C --> J["Course dashboard"]
  I --> J
```

The [retrieval service](backend/app/services/rag_service.py) embeds the query locally and computes cosine similarity in Python against the selected course’s chunks. The [chat endpoint](backend/main.py) requests up to five results. Similarity identifies candidates, so check the answer against the PDF when accuracy matters.

| Task | Implementation |
| --- | --- |
| Extract text from uploaded pages | [PDF service](backend/app/services/pdf_service.py) |
| Generate course content | [AI service](backend/app/services/ai_service.py) |
| Save lessons, quiz attempts and progress | [Database schema](backend/schema.sql) |

## Try a small course

1. Complete the [database setup](#database) and start both [local services](#local-development). Use a sample PDF suitable for processing by the configured services.
2. Check [API health](http://localhost:8000/health), then open the URL printed by Vite.
3. Upload a short PDF containing a distinctive definition. Ask the tutor to explain it and compare the answer with the source paragraph.
4. Complete a lesson and submit a quiz. Reload the course and check that the progress and attempt are still visible.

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
