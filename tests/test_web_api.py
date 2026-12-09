import urllib.request
import urllib.error
import json
import sys
import os

# Inject backend directory to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.database import get_supabase
supabase = get_supabase()

res = supabase.table("courses").select("id").order("created_at", desc=True).limit(1).execute()
if not res.data:
    print("No courses found in database.")
    sys.exit(0)
    
course_id = res.data[0]["id"]
url = f"http://localhost:8000/api/courses/{course_id}"
print(f"Sending GET request to {url}...")

try:
    with urllib.request.urlopen(url) as response:
        status_code = response.getcode()
        html = response.read().decode('utf-8')
        print(f"HTTP Status Code: {status_code}")
        try:
            print("Response JSON:\n", json.dumps(json.loads(html), indent=2))
        except:
            print("Response Text:", html)
except urllib.error.HTTPError as e:
    print(f"HTTP Error Code: {e.code}")
    print(f"HTTP Error Reason: {e.reason}")
    print("HTTP Error Body:", e.read().decode('utf-8'))
except Exception as e:
    print(f"Request failed: {e}")
