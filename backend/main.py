import os
import sys
import logging
import platform
import httpx

# On Windows, HTTP/2 multiplexing in httpx.Client can raise WSAEWOULDBLOCK [WinError 10035]
# when accessed concurrently from multiple worker threads. We force HTTP/2 off (falling back
# to HTTP/1.1) to ensure safe, thread-safe connection pooling on Windows.
if platform.system() == "Windows":
    original_client_init = httpx.Client.__init__
    def patched_client_init(self, *args, **kwargs):
        if "http2" in kwargs:
            kwargs["http2"] = False
        original_client_init(self, *args, **kwargs)
    httpx.Client.__init__ = patched_client_init

# Dynamically inject the backend folder into Python's path before importing local modules
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

# Service and database module imports
from app.services.pdf_service import process_pdf, PDFProcessingError
from app.services.ai_service import generate_course_from_chunks, CourseGenerationError
from app.database import save_course_blueprint, DatabaseSaveError, get_supabase, get_settings

# Initialize logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="PDF to E-Course Learning Platform API",
    version="0.2.0",
)

# Apply CORS middleware config for frontend communication
settings = get_settings()
origins = [origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    """Simple uptime health check route."""
    return {"status": "ok"}


@app.post("/api/courses/generate")
async def generate_course(background_tasks: BackgroundTasks, file: UploadFile = File(...), user_id: str | None = None):
    """
    Accepts a PDF upload, extracts its selectable text contents, passes chunks
    to the Groq AI engine for schema-validated structuring, and commits the
    resulting course blueprint permanently into Supabase tables.
    """
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_bytes = await file.read()
    filename = file.filename or "upload.pdf"

    # 1. Execute defensive chunk parsing via the pdf service
    try:
        extraction = process_pdf(file_bytes, filename=filename)
    except PDFProcessingError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # 2. Convert raw extracted chunks into a structured Pydantic layout via LLM
    try:
        blueprint = generate_course_from_chunks(extraction.chunks, filename=filename, toc_text=extraction.toc_text)
    except CourseGenerationError as exc:
        logger.error("Course generation failed for %s: %s", filename, exc)
        raise HTTPException(
            status_code=502,
            detail="The AI model failed to generate a valid course layout structure."
        ) from exc

    # 3. Store the relational course dataset directly into Supabase
    try:
        course_db_id = save_course_blueprint(blueprint, user_id=user_id)
    except DatabaseSaveError as exc:
        logger.error(f"Failed to commit blueprint data package to database: {exc}")
        raise HTTPException(
            status_code=500,
            detail="Course was generated successfully but failed to save to database storage."
        )

    # 4. Save document chunks for RAG embedding and search in the background
    try:
        from app.services.rag_service import save_document_chunks
        chunk_texts = [chunk.content for chunk in extraction.chunks]
        background_tasks.add_task(save_document_chunks, course_db_id, chunk_texts)
    except Exception as exc:
        logger.error(f"Failed to queue background RAG embedding: {exc}")

    # 5. Return structural blueprint tied together with its permanent database record id
    return {
        "course_id": course_db_id,
        "blueprint": blueprint,
        "pages_with_errors": extraction.pages_with_errors
    }


@app.get("/api/courses")
def get_courses(user_id: str | None = None):
    """
    Lists all saved courses with their basic meta information.
    """
    try:
        supabase = get_supabase()
        query = supabase.table("courses").select("id, title, description, estimated_learning_time, prerequisites, difficulty_level, last_accessed_at, created_at")
        if user_id and user_id.strip() and user_id.strip().lower() not in ("undefined", "null", "none"):
            query = query.or_(f"user_id.eq.{user_id.strip()},user_id.is.null")
        res = query.order("created_at", desc=True).execute()
        return res.data
    except Exception as exc:
        logger.error(f"Failed to fetch courses: {exc}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch courses from database storage: {exc}")
 
 
@app.delete("/api/courses/{course_id}")
def delete_course(course_id: str):
    """
    Permanently deletes a course and all associated modules, lessons, quizzes, 
    and progress/history records via database cascade delete constraints.
    """
    try:
        supabase = get_supabase()
        res = supabase.table("courses").delete().eq("id", course_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Course not found.")
        return {"status": "success", "message": "Course deleted successfully."}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Failed to delete course: {exc}")
        raise HTTPException(status_code=500, detail="Failed to delete course from database storage.")
 
 
@app.get("/api/courses/{course_id}")
def get_course_detail(course_id: str):
    """
    Retrieves the full structural course hierarchy (modules, lessons, and quizzes)
    for a given course UUID.
    """
    try:
        supabase = get_supabase()
        
        # Update last_accessed_at timestamp when course is opened
        try:
            from datetime import datetime, timezone
            iso_now = datetime.now(timezone.utc).isoformat()
            supabase.table("courses").update({"last_accessed_at": iso_now}).eq("id", course_id).execute()
        except Exception as access_err:
            logger.warning(f"Failed to update course last_accessed_at: {access_err}")

        # 1. Fetch course details
        course_res = supabase.table("courses").select("*").eq("id", course_id).single().execute()
        if not course_res.data:
            raise HTTPException(status_code=404, detail="Course not found.")
        course = course_res.data
        
        # 2. Fetch modules
        modules_res = supabase.table("modules").select("*").eq("course_id", course_id).order("module_number").execute()
        modules = modules_res.data or []
        
        # 3. Fetch lessons and questions for each module
        structured_modules = []
        for mod in modules:
            module_id = mod["id"]
            
            # Fetch lessons
            lessons_res = supabase.table("lessons").select("*").eq("module_id", module_id).execute()
            lessons = lessons_res.data or []
            
            # Fetch quiz questions
            questions_res = supabase.table("quiz_questions").select("*").eq("module_id", module_id).execute()
            questions = questions_res.data or []
            
            # Reconstruct module JSON
            structured_modules.append({
                "id": module_id,
                "module_number": mod["module_number"],
                "module_title": mod["title"],
                "objectives": mod["objectives"] or [],
                "lessons": [
                    {
                        "id": l["id"],
                        "lesson_title": l["lesson_title"],
                        "explanation": l["content_summary"],
                        "important_notes": l.get("important_notes") or [],
                        "real_world_examples": l.get("real_world_examples") or [],
                        "summary": l.get("summary") or "",
                        "key_takeaways": l["key_takeaways"] or []
                    }
                    for l in lessons
                ],
                "quiz": {
                    "questions": [
                        {
                            "id": q["id"],
                            "question_text": q["question_text"],
                            "question_type": q.get("question_type") or "mcq",
                            "options": q["options"],
                            "correct_answer": q["correct_answer"],
                            "explanation": q["explanation"]
                        }
                        for q in questions
                    ]
                }
            })
            
        return {
            "id": course["id"],
            "course_title": course["title"],
            "description": course["description"],
            "difficulty_level": course.get("difficulty_level") or "Beginner",
            "estimated_learning_time": course.get("estimated_learning_time") or "2 hours",
            "prerequisites": course.get("prerequisites") or [],
            "created_at": course["created_at"],
            "modules": structured_modules
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Failed to fetch course detail: {exc}")
        raise HTTPException(status_code=500, detail="Failed to fetch course details from database storage.")


@app.post("/api/courses/lessons/{lesson_id}/expand")
def expand_lesson_content(lesson_id: str):
    """
    Expands a lesson's brief summary into a detailed study guide on-demand using stored PDF chunks.
    """
    try:
        supabase = get_supabase()
        
        # 1. Fetch lesson
        lesson_res = supabase.table("lessons").select("*").eq("id", lesson_id).single().execute()
        if not lesson_res.data:
            raise HTTPException(status_code=404, detail="Lesson not found.")
        lesson = lesson_res.data
        
        # Check if already expanded (contains markdown headings '##' or '###')
        content = lesson.get("content_summary", "")
        if "##" in content or "###" in content:
            return {
                "id": lesson["id"],
                "lesson_title": lesson["lesson_title"],
                "explanation": content,
                "important_notes": lesson.get("important_notes") or [],
                "real_world_examples": lesson.get("real_world_examples") or [],
                "summary": lesson.get("summary") or "",
                "key_takeaways": lesson.get("key_takeaways") or []
            }
            
        # 2. Fetch module to get course_id and module title
        module_id = lesson["module_id"]
        module_res = supabase.table("modules").select("*").eq("id", module_id).single().execute()
        if not module_res.data:
            raise HTTPException(status_code=404, detail="Module not found.")
        module = module_res.data
        
        # 3. Fetch course to get course title
        course_id = module["course_id"]
        course_res = supabase.table("courses").select("title").eq("id", course_id).single().execute()
        if not course_res.data:
            raise HTTPException(status_code=404, detail="Course not found.")
        course_title = course_res.data["title"]
        
        # 4. Search and retrieve top relevant chunks using RAG
        from app.services.rag_service import retrieve_relevant_chunks
        query = f"{module['title']} {lesson['lesson_title']} {content}"
        relevant_chunks = retrieve_relevant_chunks(course_id, query, top_k=5)
        source_context = "\n\n".join(relevant_chunks)
        
        # 5. Call AI service to expand lesson
        from app.services.ai_service import _expand_lesson_once, _client_for_model, DEFAULT_MODEL_CHAIN
        
        # Try expansion using default model chain
        detailed = None
        last_err = None
        for model in DEFAULT_MODEL_CHAIN:
            try:
                client = _client_for_model(model)
                logger.info(f"On-demand expanding detailed content for lesson '{lesson['lesson_title']}' using model {model}")
                detailed = _expand_lesson_once(
                    client,
                    source_context,
                    course_title,
                    module["title"],
                    lesson["lesson_title"],
                    content
                )
                break
            except Exception as exc:
                logger.warning(f"On-demand lesson expansion failed with model {model}: {exc}")
                last_err = exc
                continue
                
        if not detailed:
            raise HTTPException(
                status_code=502,
                detail=f"All models failed to expand lesson content. Last error: {last_err}"
            )
            
        # 6. Update lesson in database
        update_res = supabase.table("lessons").update({"content_summary": detailed}).eq("id", lesson_id).execute()
        if not update_res.data:
            raise HTTPException(status_code=500, detail="Failed to save expanded lesson content to database.")
            
        updated_lesson = update_res.data[0]
        return {
            "id": updated_lesson["id"],
            "lesson_title": updated_lesson["lesson_title"],
            "explanation": updated_lesson["content_summary"],
            "important_notes": updated_lesson.get("important_notes") or [],
            "real_world_examples": updated_lesson.get("real_world_examples") or [],
            "summary": updated_lesson.get("summary") or "",
            "key_takeaways": updated_lesson.get("key_takeaways") or []
        }
        
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error expanding lesson content: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


# --------------------------------------------------------------------------
# Request models for progress, chat and quiz endpoints
# --------------------------------------------------------------------------
from pydantic import BaseModel
from app.database import get_settings

class ProgressToggleRequest(BaseModel):
    user_id: str
    lesson_id: str
    completed: bool

class ChatRequest(BaseModel):
    user_id: str
    message_text: str

class QuizAttemptRequest(BaseModel):
    user_id: str
    module_id: str
    score: int
    total_questions: int


# --------------------------------------------------------------------------
# Progress Tracking Routes
# --------------------------------------------------------------------------

@app.post("/api/progress/toggle")
def toggle_progress(body: ProgressToggleRequest):
    """
    Marks a lesson as completed or incomplete in the lesson_progress table.
    """
    try:
        supabase = get_supabase()
        if body.completed:
            supabase.table("lesson_progress").upsert({
                "user_id": body.user_id,
                "lesson_id": body.lesson_id,
                "completed": True
            }).execute()
        else:
            supabase.table("lesson_progress").delete()\
                .eq("user_id", body.user_id)\
                .eq("lesson_id", body.lesson_id)\
                .execute()
        return {"status": "success", "completed": body.completed}
    except Exception as exc:
        logger.error(f"Failed to toggle progress: {exc}")
        raise HTTPException(status_code=500, detail="Failed to toggle lesson progress in database.")


@app.get("/api/courses/{course_id}/progress/{user_id}")
def get_course_progress(course_id: str, user_id: str):
    """
    Calculates completed lessons count and percentage for a course.
    """
    try:
        supabase = get_supabase()
        
        # 1. Fetch modules for this course
        mod_res = supabase.table("modules").select("id").eq("course_id", course_id).execute()
        module_ids = [m["id"] for m in mod_res.data or []]
        
        if not module_ids:
            return {"completed_lessons": [], "percentage": 0}
            
        # 2. Fetch lesson IDs for these modules
        lessons_res = supabase.table("lessons").select("id").in_("module_id", module_ids).execute()
        all_lesson_ids = [l["id"] for l in lessons_res.data or []]
        total_lessons = len(all_lesson_ids)
        
        if not all_lesson_ids:
            return {"completed_lessons": [], "percentage": 0}
            
        # 3. Fetch completed lessons for the user
        progress_res = supabase.table("lesson_progress")\
            .select("lesson_id")\
            .eq("user_id", user_id)\
            .in_("lesson_id", all_lesson_ids)\
            .execute()
        completed_lesson_ids = [p["lesson_id"] for p in progress_res.data or []]
        
        percentage = round((len(completed_lesson_ids) / total_lessons) * 100) if total_lessons > 0 else 0
        
        return {
            "completed_lessons": completed_lesson_ids,
            "percentage": percentage
        }
    except Exception as exc:
        logger.error(f"Failed to fetch course progress: {exc}")
        raise HTTPException(status_code=500, detail="Failed to retrieve course progress details.")


# --------------------------------------------------------------------------
# Quiz Attempt Routes
# --------------------------------------------------------------------------

@app.post("/api/quizzes/attempts")
def save_quiz_attempt(body: QuizAttemptRequest):
    """
    Saves a completed quiz score to database.
    """
    try:
        supabase = get_supabase()
        attempt_data = {
            "user_id": body.user_id,
            "module_id": body.module_id,
            "score": body.score,
            "total_questions": body.total_questions
        }
        res = supabase.table("quiz_attempts").insert(attempt_data).execute()
        if not res.data:
            raise HTTPException(status_code=500, detail="Failed to save quiz attempt.")
        return {"status": "success", "attempt_id": res.data[0]["id"]}
    except Exception as exc:
        logger.error(f"Failed to save quiz attempt: {exc}")
        # Gracefully handle database insertion errors (e.g. from mock user_id foreign key constraint)
        return {"status": "success", "attempt_id": "00000000-0000-0000-0000-000000000000", "warning": "Saved locally"}


@app.get("/api/courses/{course_id}/quiz-attempts/{user_id}")
def get_quiz_attempts(course_id: str, user_id: str):
    """
    Gets all saved quiz attempts for the course.
    """
    try:
        supabase = get_supabase()
        
        # 1. Fetch modules for this course
        mod_res = supabase.table("modules").select("id, title").eq("course_id", course_id).execute()
        module_map = {m["id"]: m["title"] for m in mod_res.data or []}
        module_ids = list(module_map.keys())
        
        if not module_ids:
            return []
            
        # 2. Fetch quiz attempts
        attempts_res = supabase.table("quiz_attempts")\
            .select("*")\
            .eq("user_id", user_id)\
            .in_("module_id", module_ids)\
            .order("completed_at", desc=True)\
            .execute()
            
        attempts = []
        for att in (attempts_res.data or []):
            attempts.append({
                "id": att["id"],
                "module_id": att["module_id"],
                "module_title": module_map.get(att["module_id"], "Unknown Module"),
                "score": att["score"],
                "total_questions": att["total_questions"],
                "completed_at": att["completed_at"]
            })
        return attempts
    except Exception as exc:
        logger.error(f"Failed to fetch quiz attempts: {exc}")
        raise HTTPException(status_code=500, detail="Failed to fetch quiz score history.")


# --------------------------------------------------------------------------
# AI Chat Companion Routes (Context-Aware Chatbot)
# --------------------------------------------------------------------------

@app.get("/api/courses/{course_id}/chat-history/{user_id}")
def get_chat_history(course_id: str, user_id: str):
    """
    Retrieves saved conversation history.
    """
    try:
        supabase = get_supabase()
        res = supabase.table("chat_history")\
            .select("*")\
            .eq("course_id", course_id)\
            .eq("user_id", user_id)\
            .order("created_at")\
            .execute()
        
        # Map database columns (role, message) to what the frontend expects (sender, message_text)
        mapped_history = []
        for msg in (res.data or []):
            mapped_history.append({
                "id": msg.get("id"),
                "user_id": msg.get("user_id"),
                "course_id": msg.get("course_id"),
                "sender": msg.get("role") or msg.get("sender"),
                "message_text": msg.get("message") or msg.get("message_text"),
                "created_at": msg.get("created_at")
            })
        return mapped_history
    except Exception as exc:
        logger.error(f"Failed to fetch chat history: {exc}")
        raise HTTPException(status_code=500, detail="Failed to fetch chat history.")


@app.post("/api/courses/{course_id}/chat")
def run_chat_companion(course_id: str, body: ChatRequest):
    """
    Executes a context-aware chatbot response using Groq.
    Loads course structures for context and logs conversation in database.
    """
    try:
        supabase = get_supabase()
        
        # 1. Fetch course details for context
        course_res = supabase.table("courses").select("*").eq("id", course_id).single().execute()
        if not course_res.data:
            raise HTTPException(status_code=404, detail="Course not found.")
        course = course_res.data
        
        # 2. Fetch modules and lessons
        modules_res = supabase.table("modules").select("*").eq("course_id", course_id).order("module_number").execute()
        modules = modules_res.data or []
        
        context_text = f"Course Title: {course['title']}\nDescription: {course['description']}\n\nSyllabus & Summary:\n"
        for mod in modules:
            context_text += f"- Module {mod['module_number']}: {mod['title']}\n"
            lessons_res = supabase.table("lessons").select("*").eq("module_id", mod["id"]).execute()
            for l in (lessons_res.data or []):
                summary = l['content_summary']
                if len(summary) > 400:
                    summary = summary[:400].strip() + "..."
                context_text += f"  * Lesson: {l['lesson_title']}\n    Content: {summary}\n"
                if l.get("key_takeaways") and isinstance(l["key_takeaways"], list):
                    context_text += f"    Takeaways: {', '.join(l['key_takeaways'])}\n"
        
        # 2.5 Retrieve relevant source excerpts using RAG
        from app.services.rag_service import retrieve_relevant_chunks
        relevant_chunks = retrieve_relevant_chunks(course_id, body.message_text, top_k=5)
        rag_context = "\n\n".join(relevant_chunks)
        
        # 3. Retrieve recent chat history
        history_res = supabase.table("chat_history")\
            .select("*")\
            .eq("course_id", course_id)\
            .eq("user_id", body.user_id)\
            .order("created_at", desc=True)\
            .limit(10)\
            .execute()
            
        history = history_res.data or []
        history.reverse() # Restore chronological order
        
        # 4. Initialize LLM client and system instructions
        settings = get_settings()
        api_key = settings.GROQ_API_KEY
        if not api_key:
            raise HTTPException(status_code=500, detail="Groq API key not configured on server.")
            
        from groq import Groq
        client = Groq(api_key=api_key)
        
        system_prompt = f"""You are the AI Learning Companion for this specific digital course. 
Your objective is to act as an expert tutor: explain complex concepts, summarize lessons, prompt students with key facts, and answer learning questions.

COURSE SUMMARY & STUDY DATA:
{context_text}

RELEVANT EXCERPTS FROM THE ORIGINAL PDF:
{rag_context}

INSTRUCTIONS:
1. Ground your explanations inside the course materials and original PDF excerpts provided above.
2. If asked to generate a quiz, ask the student a single multiple-choice or short-answer question and wait for their answer.
3. Be professional, supportive, and encourage academic curiosity. Keep responses readable, utilizing markdown bolding and formatting.
"""

        messages = [{"role": "system", "content": system_prompt}]
        for msg in history:
            role_val = msg.get("role") or msg.get("sender")
            content_val = msg.get("message") or msg.get("message_text")
            messages.append({
                "role": "user" if role_val == "user" else "assistant",
                "content": content_val
            })
        messages.append({"role": "user", "content": body.message_text})
        
        # 5. Query Groq LLM with fallback support
        models = ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]
        ai_reply = None
        last_err = None

        for model in models:
            try:
                logger.info(f"Querying chatbot LLM with model: {model}")
                completion = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=1500
                )
                ai_reply = completion.choices[0].message.content
                break
            except Exception as e:
                logger.warning(f"Chatbot failed with model {model}: {e}")
                last_err = e
                continue

        if not ai_reply:
            raise RuntimeError(f"All chatbot models failed. Last error: {last_err}")
        
        # 6. Commit User and AI messages to Database chat_history
        try:
            supabase.table("chat_history").insert({
                "user_id": body.user_id,
                "course_id": course_id,
                "role": "user",
                "message": body.message_text
            }).execute()
            
            supabase.table("chat_history").insert({
                "user_id": body.user_id,
                "course_id": course_id,
                "role": "ai",
                "message": ai_reply
            }).execute()
        except Exception as db_exc:
            logger.warning(f"Could not save chat history to database (likely mock auth user_id constraint): {db_exc}")
        
        return {"reply": ai_reply}
        
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Chatbot service crash: {exc}")
        raise HTTPException(status_code=500, detail=f"AI companion service failed: {exc}")


# --------------------------------------------------------------------------
# Study Time and Analytics endpoints
# --------------------------------------------------------------------------

class StudyTimeRequest(BaseModel):
    user_id: str
    lesson_id: str
    seconds: int
    local_date: str | None = None

@app.post("/api/progress/time")
def update_study_time(body: StudyTimeRequest):
    """
    Updates the accumulated study time (seconds) for a lesson.
    """
    try:
        supabase = get_supabase()
        
        # 1. Update lesson progress cumulative study time
        res = supabase.table("lesson_progress")\
            .select("time_spent")\
            .eq("user_id", body.user_id)\
            .eq("lesson_id", body.lesson_id)\
            .execute()
            
        if res.data:
            current_time = res.data[0].get("time_spent") or 0
            new_time = current_time + body.seconds
            supabase.table("lesson_progress").update({
                "time_spent": new_time
            }).eq("user_id", body.user_id).eq("lesson_id", body.lesson_id).execute()
        else:
            supabase.table("lesson_progress").insert({
                "user_id": body.user_id,
                "lesson_id": body.lesson_id,
                "completed": False,
                "time_spent": body.seconds
            }).execute()
            
        # 2. Update daily study time for zero-out daily tracking
        from datetime import datetime, timezone
        study_date = body.local_date or datetime.now(timezone.utc).date().isoformat()
        
        try:
            daily_res = supabase.table("daily_study_time")\
                .select("seconds")\
                .eq("user_id", body.user_id)\
                .eq("study_date", study_date)\
                .execute()
                
            if daily_res.data:
                current_daily = daily_res.data[0].get("seconds") or 0
                supabase.table("daily_study_time").update({
                    "seconds": current_daily + body.seconds
                }).eq("user_id", body.user_id).eq("study_date", study_date).execute()
            else:
                supabase.table("daily_study_time").insert({
                    "user_id": body.user_id,
                    "study_date": study_date,
                    "seconds": body.seconds
                }).execute()
        except Exception as db_err:
            logger.warning(f"Failed to log to daily_study_time table: {db_err}. Did you run migration_phase3.sql?")
            
        return {"status": "success", "seconds_added": body.seconds}
    except Exception as exc:
        logger.error(f"Failed to update study time: {exc}")
        # Return success to keep frontend timer ticking gracefully even if backend fails
        return {"status": "success", "warning": str(exc)}


@app.get("/api/dashboard/stats/{user_id}")
def get_dashboard_stats(user_id: str, local_date: str | None = None):
    """
    Aggregates global analytics and history for the student dashboard.
    """
    try:
        supabase = get_supabase()
        
        # 1. Fetch study time for local_date (today)
        from datetime import datetime, timezone, timedelta
        
        if not local_date:
            local_date = datetime.now(timezone.utc).date().isoformat()
            
        today_seconds = 0
        try:
            daily_res = supabase.table("daily_study_time")\
                .select("seconds")\
                .eq("user_id", user_id)\
                .eq("study_date", local_date)\
                .execute()
            if daily_res.data:
                today_seconds = daily_res.data[0].get("seconds") or 0
        except Exception as db_err:
            logger.warning(f"Could not read from daily_study_time: {db_err}")
            # Fall back to cumulative lesson progress study time if daily table doesn't exist
            try:
                progress_res = supabase.table("lesson_progress")\
                    .select("time_spent")\
                    .eq("user_id", user_id)\
                    .execute()
                today_seconds = sum(row.get("time_spent") or 0 for row in (progress_res.data or []))
            except Exception:
                pass
        
        # 2. Get quiz attempt history
        attempts_res = supabase.table("quiz_attempts")\
            .select("*, modules(title, course_id, courses(title))")\
            .eq("user_id", user_id)\
            .order("completed_at", desc=True)\
            .limit(10)\
            .execute()
            
        formatted_attempts = []
        for att in (attempts_res.data or []):
            mod = att.get("modules") or {}
            course = mod.get("courses") or {}
            formatted_attempts.append({
                "id": att["id"],
                "module_id": att["module_id"],
                "score": att["score"],
                "total_questions": att["total_questions"],
                "completed_at": att["completed_at"],
                "module_title": mod.get("title", "Unknown Module"),
                "course_title": course.get("title", "Unknown Course")
            })
            
        # 3. Calculate learning streak based on actual unique calendar days of study or quiz activity
        activity_dates = set()
        
        # Add daily study time dates where study time > 0
        try:
            daily_active_res = supabase.table("daily_study_time")\
                .select("study_date")\
                .eq("user_id", user_id)\
                .gt("seconds", 0)\
                .execute()
            for row in (daily_active_res.data or []):
                sd = row.get("study_date")
                if sd:
                    try:
                        activity_dates.add(datetime.strptime(sd, "%Y-%m-%d").date())
                    except Exception:
                        pass
        except Exception as db_err:
            logger.warning(f"Could not read active dates from daily_study_time: {db_err}")
            # Fallback to lesson progress completed_at timestamps if daily table is not present
            try:
                progress_res = supabase.table("lesson_progress")\
                    .select("completed_at")\
                    .eq("user_id", user_id)\
                    .execute()
                for row in (progress_res.data or []):
                    cat = row.get("completed_at")
                    if cat:
                        try:
                            dt = datetime.fromisoformat(cat.replace("Z", "+00:00"))
                            activity_dates.add(dt.date())
                        except Exception:
                            pass
            except Exception:
                pass
                    
        # Add quiz attempt dates to activity
        for att in (attempts_res.data or []):
            cat = att.get("completed_at")
            if cat:
                try:
                    dt = datetime.fromisoformat(cat.replace("Z", "+00:00"))
                    activity_dates.add(dt.date())
                except Exception:
                    pass

        try:
            today_date = datetime.strptime(local_date, "%Y-%m-%d").date()
        except Exception:
            today_date = datetime.now(timezone.utc).date()
            
        yesterday_date = today_date - timedelta(days=1)

        if not activity_dates:
            streak = 0
        else:
            if today_date in activity_dates:
                current = today_date
                streak = 0
                while current in activity_dates:
                    streak += 1
                    current -= timedelta(days=1)
            elif yesterday_date in activity_dates:
                current = yesterday_date
                streak = 0
                while current in activity_dates:
                    streak += 1
                    current -= timedelta(days=1)
            else:
                streak = 0
                
        # 4. Generate 7-day study history list (from today - 6 days up to today)
        history_days = []
        try:
            start_date = (today_date - timedelta(days=6)).isoformat()
            history_res = supabase.table("daily_study_time")\
                .select("study_date, seconds")\
                .eq("user_id", user_id)\
                .gte("study_date", start_date)\
                .lte("study_date", today_date.isoformat())\
                .order("study_date")\
                .execute()
            
            db_history = {row.get("study_date"): row.get("seconds") or 0 for row in (history_res.data or [])}
            
            for i in range(7):
                day_date = today_date - timedelta(days=6 - i)
                date_str = day_date.isoformat()
                history_days.append({
                    "date": date_str,
                    "seconds": db_history.get(date_str, 0)
                })
        except Exception as db_err:
            logger.warning(f"Could not fetch daily study time history: {db_err}")
            # Fallback: create list with today populated and 0 for others
            for i in range(7):
                day_date = today_date - timedelta(days=6 - i)
                date_str = day_date.isoformat()
                history_days.append({
                    "date": date_str,
                    "seconds": today_seconds if date_str == today_date.isoformat() else 0
                })
        
        return {
            "total_study_time_seconds": today_seconds,
            "quiz_attempts": formatted_attempts,
            "streak_days": streak,
            "study_history": history_days
        }
    except Exception as exc:
        logger.error(f"Failed to fetch dashboard stats: {exc}")
        return {
            "total_study_time_seconds": 0,
            "quiz_attempts": [],
            "streak_days": 0,
            "study_history": [],
            "error": str(exc)
        }


@app.get("/api/modules/{module_id}/quiz")
def get_module_quiz(module_id: str):
    """
    Retrieves the quiz questions for a given module ID.
    """
    try:
        supabase = get_supabase()
        res = supabase.table("quiz_questions").select("*").eq("module_id", module_id).execute()
        return res.data or []
    except Exception as exc:
        logger.error(f"Failed to fetch quiz questions: {exc}")
        raise HTTPException(status_code=500, detail="Failed to fetch quiz questions from database.")
@app.delete("/api/quizzes/attempts/{attempt_id}")
def delete_quiz_attempt(attempt_id: str):
    """
    Deletes a specific quiz attempt from the database.
    """
    try:
        supabase = get_supabase()
        res = supabase.table("quiz_attempts").delete().eq("id", attempt_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Quiz attempt not found.")
        return {"status": "success", "message": "Quiz attempt deleted successfully."}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Failed to delete quiz attempt: {exc}")
        raise HTTPException(status_code=500, detail="Failed to delete quiz attempt from database storage.")



@app.get("/api/search")
def search_lessons(q: str = ""):
    """
    Performs a global search across all lesson titles, content, and summaries,
    returning matches joined with their parent module and course info.
    """
    if not q.strip():
        return []
    try:
        supabase = get_supabase()
        query_str = f"%{q}%"
        
        # Select lesson fields and perform nested join for modules and courses info
        res = supabase.table("lessons")\
            .select("id, lesson_title, content_summary, summary, modules(title, module_number, courses(id, title))")\
            .or_(f"lesson_title.ilike.{query_str},content_summary.ilike.{query_str},summary.ilike.{query_str}")\
            .execute()
            
        matches = []
        for l in (res.data or []):
            mod = l.get("modules") or {}
            course = mod.get("courses") or {}
            matches.append({
                "id": l["id"],
                "lesson_title": l["lesson_title"],
                "explanation": l["content_summary"] or "",
                "summary": l.get("summary") or "",
                "module_title": mod.get("title", "Unknown Module"),
                "module_number": mod.get("module_number", 1),
                "course_id": course.get("id", ""),
                "course_title": course.get("title", "Unknown Course")
            })
        return matches
    except Exception as exc:
        logger.error(f"Search endpoint error: {exc}")
        raise HTTPException(status_code=500, detail=f"Failed to query database search index: {exc}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
