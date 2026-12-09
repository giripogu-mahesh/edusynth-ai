import os
import sys
import logging

logging.basicConfig(level=logging.INFO)

# Inject backend directory to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.pdf_service import TextChunk
from app.services.ai_service import generate_course_from_chunks

print("Starting test course generation using Groq API...")
dummy_chunks = [
    TextChunk(chunk_index=0, content="Machine learning systems are software systems that utilize machine learning models to make decisions or predictions. Designing these systems requires building robust data pipelines, orchestrating training runs, evaluating models for bias, deploying them via APIs, and setting up continuous monitoring systems. Challenges include data drift, concept drift, system latency, and memory safety.")
]

try:
    blueprint = generate_course_from_chunks(dummy_chunks, "test.pdf")
    print("\n--- TEST STATUS: SUCCESS ---")
    print(blueprint.model_dump_json(indent=2))
except Exception as e:
    print("\n--- TEST STATUS: FAILED ---")
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
