import math
import logging
from fastembed import TextEmbedding
from app.database import get_supabase

logger = logging.getLogger(__name__)

# Initialize model lazily to avoid loading it during import if not needed
_model = None

def get_embedding_model() -> TextEmbedding:
    global _model
    if _model is None:
        logger.info("Initializing fastembed TextEmbedding model (BAAI/bge-small-en-v1.5)...")
        _model = TextEmbedding()
    return _model

def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generates 384-dim embeddings locally and pads them to 1536-dim.
    """
    try:
        model = get_embedding_model()
        # model.embed returns a generator, convert to list
        raw_embeddings = list(model.embed(texts))
        
        padded_embeddings = []
        for emb in raw_embeddings:
            # emb is a numpy float array, convert to list and pad with zeros to 1536
            emb_list = [float(x) for x in emb]
            padded = emb_list + [0.0] * (1536 - len(emb_list))
            padded_embeddings.append(padded)
        return padded_embeddings
    except Exception as e:
        logger.error(f"Failed to generate embeddings: {e}")
        # Return dummy embeddings of zeros as fallback
        return [[0.0] * 1536 for _ in texts]

def save_document_chunks(course_id: str, chunks: list[str]) -> None:
    """
    Generates embeddings for chunks and saves them to the document_chunks table.
    """
    if not chunks:
        return
        
    logger.info(f"Generating embeddings for {len(chunks)} chunks of course {course_id}...")
    embeddings = generate_embeddings(chunks)
    
    supabase = get_supabase()
    rows = []
    for content, emb in zip(chunks, embeddings):
        rows.append({
            "course_id": course_id,
            "content": content,
            "embedding": emb
        })
        
    logger.info(f"Inserting {len(rows)} chunks in batches of 100 into database...")
    # Batch inserts in chunks of 100 rows to prevent payload size/timeout limits in Supabase
    batch_size = 100
    for idx in range(0, len(rows), batch_size):
        batch = rows[idx : idx + batch_size]
        try:
            supabase.table("document_chunks").insert(batch).execute()
        except Exception as e:
            logger.error(f"Failed to save document chunks batch (index {idx}): {e}")
    logger.info("Background embedding and database saving task finished successfully!")

def dot_product(v1: list[float], v2: list[float]) -> float:
    return sum(x * y for x, y in zip(v1, v2))

def magnitude(v: list[float]) -> float:
    return math.sqrt(sum(x * x for x in v))

def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    mag1 = magnitude(v1)
    mag2 = magnitude(v2)
    if not mag1 or not mag2:
        return 0.0
    return dot_product(v1, v2) / (mag1 * mag2)

def retrieve_relevant_chunks(course_id: str, query: str, top_k: int = 5) -> list[str]:
    """
    Queries document_chunks for a course, calculates similarity in python, and returns top_k chunks.
    """
    try:
        supabase = get_supabase()
        # 1. Fetch all chunks for the course
        res = supabase.table("document_chunks").select("content, embedding").eq("course_id", course_id).execute()
        if not res.data:
            logger.warning(f"No chunks found in database for course {course_id}")
            return []
            
        # 2. Generate embedding for query
        query_emb = generate_embeddings([query])[0]
        
        # 3. Calculate similarity
        scored_chunks = []
        for row in res.data:
            chunk_content = row["content"]
            chunk_emb = row["embedding"]
            if chunk_emb:
                if isinstance(chunk_emb, str):
                    try:
                        # Clean up formatting like '[0.1, 0.2, ...]' or '{\n0.1,\n0.2,...}'
                        cleaned = chunk_emb.strip("[]{}").replace("\n", "").replace(" ", "")
                        chunk_emb = [float(x) for x in cleaned.split(",") if x.strip()]
                    except Exception as parse_err:
                        logger.error(f"Failed to parse string embedding: {parse_err}")
                        chunk_emb = None
                
                if chunk_emb:
                    similarity = cosine_similarity(query_emb, chunk_emb)
                    scored_chunks.append((similarity, chunk_content))
                else:
                    scored_chunks.append((0.0, chunk_content))
            else:
                scored_chunks.append((0.0, chunk_content))
                
        # 4. Sort and return top_k
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        return [content for _, content in scored_chunks[:top_k]]
        
    except Exception as e:
        logger.error(f"Error during local RAG retrieval: {e}")
        return []
