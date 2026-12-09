import os
import platform
from functools import lru_cache
import logging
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

from pydantic_settings import BaseSettings, SettingsConfigDict
from supabase import create_client, Client
from app.services.ai_service import CourseBlueprint

logger = logging.getLogger(__name__)

_db_dir = os.path.dirname(os.path.abspath(__file__))
_dotenv_path = os.path.join(os.path.dirname(_db_dir), ".env")

class Settings(BaseSettings):
    """
    Loaded from environment variables / a .env file in backend/.
    """
    SUPABASE_URL: str
    SUPABASE_SERVICE_KEY: str
    SUPABASE_ANON_KEY: str | None = None
    GROQ_API_KEY: str
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    model_config = SettingsConfigDict(env_file=_dotenv_path, extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Cached so we only parse the .env file once per process."""
    return Settings()


@lru_cache
def get_supabase() -> Client:
    """
    Returns a cached Supabase client authenticated with the SERVICE ROLE key.
    """
    settings = get_settings()
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)


class DatabaseSaveError(Exception):
    """Raised when writing a course layout to Supabase fails."""
    pass


def save_course_blueprint(blueprint: CourseBlueprint, user_id: str | None = None) -> str:
    """
    Parses a CourseBlueprint and saves it into relational Supabase tables.
    Deletes the created course row cleanly if an insertion mid-way fails.
    """
    supabase = get_supabase()
    inserted_course_id = None
    
    try:
        # 1. Insert Course Row
        course_data = {
            "title": blueprint.course_title,
            "description": blueprint.description,
            "estimated_learning_time": blueprint.estimated_learning_time,
            "prerequisites": blueprint.prerequisites,
            "difficulty_level": blueprint.difficulty_level,
            "user_id": user_id
        }
        try:
            course_res = supabase.table("courses").insert(course_data).execute()
        except Exception as insert_exc:
            # Check if this is a foreign key violation (error code '23503')
            # which indicates the user_id does not exist in the auth.users table (e.g. mock auth user)
            is_fkey_error = False
            err_str = str(insert_exc)
            if "23503" in err_str or "foreign key constraint" in err_str or "violates foreign key" in err_str:
                is_fkey_error = True
            
            if is_fkey_error and user_id is not None:
                logger.warning(f"user_id '{user_id}' not found in auth.users table. Saving course as public (user_id = None) instead.")
                course_data["user_id"] = None
                course_res = supabase.table("courses").insert(course_data).execute()
            else:
                raise insert_exc

        if not course_res.data:
            raise DatabaseSaveError("Failed to insert course row.")
        inserted_course_id = course_res.data[0]["id"]
        
        # 2. Insert Modules
        for mod in blueprint.modules:
            module_data = {
                "course_id": inserted_course_id,
                "module_number": mod.module_number,
                "title": mod.module_title,
                "objectives": mod.objectives
            }
            mod_res = supabase.table("modules").insert(module_data).execute()
            if not mod_res.data:
                raise DatabaseSaveError(f"Failed to insert module {mod.module_number}.")
            inserted_mod_id = mod_res.data[0]["id"]
            
            # 3. Insert Lessons
            for lesson in mod.lessons:
                lesson_data = {
                    "module_id": inserted_mod_id,
                    "lesson_title": lesson.lesson_title,
                    "content_summary": lesson.explanation,
                    "important_notes": lesson.important_notes,
                    "real_world_examples": lesson.real_world_examples,
                    "summary": lesson.summary,
                    "key_takeaways": lesson.key_takeaways
                }
                supabase.table("lessons").insert(lesson_data).execute()
                
            # 4. Insert Quiz Questions
            if mod.quiz and mod.quiz.questions:
                for q in mod.quiz.questions:
                    question_data = {
                        "module_id": inserted_mod_id,
                        "question_text": q.question_text,
                        "question_type": q.question_type,
                        "options": q.options,
                        "correct_answer": q.correct_answer,
                        "explanation": q.explanation
                    }
                    supabase.table("quiz_questions").insert(question_data).execute()
                    
        logger.info(f"Successfully saved course structure to DB. ID: {inserted_course_id}")
        return inserted_course_id

    except Exception as exc:
        logger.error(f"Database write failed: {exc}")
        if inserted_course_id:
            logger.info(f"Rolling back and cleaning up course transaction ID: {inserted_course_id}")
            try:
                supabase.table("courses").delete().eq("id", inserted_course_id).execute()
            except Exception as rollback_err:
                logger.error(f"Rollback cleanup failed: {rollback_err}")
        raise DatabaseSaveError(f"Database aborted: {exc}") from exc