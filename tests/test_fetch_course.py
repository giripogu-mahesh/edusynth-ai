import os
import sys
import logging

logging.basicConfig(level=logging.INFO)

# Inject backend directory
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.database import get_supabase

supabase = get_supabase()

print("Fetching courses list...")
res = supabase.table("courses").select("id, title").order("created_at", desc=True).limit(5).execute()
courses = res.data or []

if not courses:
    print("No courses found in database.")
    sys.exit(0)

print(f"Found {len(courses)} courses. Testing details fetch for the first one: {courses[0]['title']} ({courses[0]['id']})")
course_id = courses[0]['id']

try:
    # 1. Fetch course details
    print("1. Fetching course details...")
    course_res = supabase.table("courses").select("*").eq("id", course_id).single().execute()
    print("SUCCESS: Course details loaded:", course_res.data)

    # 2. Fetch modules
    print("2. Fetching modules...")
    modules_res = supabase.table("modules").select("*").eq("course_id", course_id).order("module_number").execute()
    modules = modules_res.data or []
    print(f"SUCCESS: Loaded {len(modules)} modules.")

    # 3. Fetch lessons and questions
    for mod in modules:
        mod_id = mod['id']
        print(f"Checking Module: {mod['title']} ({mod_id})")
        
        print("  - Fetching lessons...")
        lessons_res = supabase.table("lessons").select("*").eq("module_id", mod_id).execute()
        print(f"  SUCCESS: Loaded {len(lessons_res.data or [])} lessons.")
        
        print("  - Fetching quiz questions...")
        questions_res = supabase.table("quiz_questions").select("*").eq("module_id", mod_id).execute()
        print(f"  SUCCESS: Loaded {len(questions_res.data or [])} quiz questions.")

    print("\n--- DIAGNOSTICS STATUS: ALL QUERIES SUCCEEDED ---")

except Exception as e:
    print("\n--- DIAGNOSTICS STATUS: FAILED ---")
    print(f"Database Query Error: {e}")
    import traceback
    traceback.print_exc()
