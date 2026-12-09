"""
ai_service.py

Turns extracted PDF text chunks into a structured e-course "blueprint" —
title, description, modules -> lessons + objectives + a quiz per module —
using an LLM.

Design goals:
1. Swappable LLM client. `LLMClient` is a tiny abstract interface with one
   method: complete_json(system, user) -> str. `GroqClient` implements it
   today; an `OpenAIClient` implementing the same interface is a ~15 line
   addition (stubbed at the bottom) and nothing else in this file changes.
2. The system prompt is necessary but not sufficient. JSON mode guarantees
   syntactically valid JSON; it does NOT guarantee it matches YOUR schema.
   `CourseBlueprint.model_validate()` is what actually enforces the shape —
   a validation failure triggers a retry instead of forwarding garbage to
   the client.
3. Free-tier LLM APIs rate-limit aggressively. Retries use exponential
   backoff and, for Groq specifically, fall back from a large model to a
   smaller/faster one with higher free-tier throughput.
"""

from __future__ import annotations

import json
import logging
import os
import time
from abc import ABC, abstractmethod
from functools import lru_cache
from typing_extensions import Self

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, model_validator
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.services.pdf_service import TextChunk

# Load .env relative to the location of this file to ensure it works regardless of CWD
_services_dir = os.path.dirname(os.path.abspath(__file__))
_backend_dir = os.path.dirname(os.path.dirname(_services_dir))
_dotenv_path = os.path.join(_backend_dir, ".env")
load_dotenv(dotenv_path=_dotenv_path)

logger = logging.getLogger(__name__)


# ==========================================================================
# 1. Output schema — must match the spec exactly
# ==========================================================================

class QuizQuestion(BaseModel):
    question_type: str = Field(default="mcq", description="Must be 'mcq', 'true_false', or 'short_answer'")
    question_text: str
    options: list[str] = Field(default_factory=list)
    correct_answer: str
    explanation: str

    @model_validator(mode="after")
    def validate_correct_answer_in_options(self) -> Self:
        """
        Validates correct answer based on the question_type.
        """
        if self.question_type not in ["mcq", "true_false", "short_answer"]:
            self.question_type = "mcq"

        if self.question_type == "short_answer":
            self.options = []
            return self

        if self.question_type == "true_false":
            self.options = ["True", "False"]
            val = self.correct_answer.strip().lower()
            if "true" in val:
                self.correct_answer = "True"
            else:
                self.correct_answer = "False"
            return self

        if not self.options:
            self.options = ["Option A", "Option B", "Option C", "Option D"]
        else:
            self.options = [opt.strip() for opt in self.options if opt.strip()]
            
        if len(self.options) < 2:
            self.options.append("None of the above")

        if self.correct_answer not in self.options:
            matched = False
            for opt in self.options:
                if self.correct_answer.strip().lower() == opt.lower():
                    self.correct_answer = opt
                    matched = True
                    break
            
            if not matched:
                for opt in self.options:
                    if self.correct_answer.lower() in opt.lower() or opt.lower() in self.correct_answer.lower():
                        self.correct_answer = opt
                        matched = True
                        break
            
            if not matched:
                if len(self.options) < 6:
                    self.options.append(self.correct_answer)
                else:
                    self.options[0] = self.correct_answer
                    
        return self


class Quiz(BaseModel):
    questions: list[QuizQuestion] = Field(default_factory=list)


class Lesson(BaseModel):
    lesson_title: str
    explanation: str
    important_notes: list[str] = Field(default_factory=list)
    real_world_examples: list[str] = Field(default_factory=list)
    summary: str = Field(default="")
    key_takeaways: list[str] = Field(default_factory=list)


class Module(BaseModel):
    module_number: int
    module_title: str
    objectives: list[str] = Field(default_factory=list)
    lessons: list[Lesson] = Field(..., min_length=1)
    quiz: Quiz = Field(default_factory=Quiz)


class CourseBlueprint(BaseModel):
    course_title: str
    description: str
    estimated_learning_time: str
    prerequisites: list[str] = Field(default_factory=list)
    difficulty_level: str
    modules: list[Module] = Field(..., min_length=1)


class CourseGenerationError(Exception):
    """Raised when the LLM fails to produce a schema-valid course after all retries."""


# ==========================================================================
# 2. Swappable LLM client interface
# ==========================================================================

class LLMClient(ABC):
    """
    Minimal interface every provider must implement. ai_service.py only
    ever talks to this interface, so swapping Groq for OpenAI (or Anthropic,
    or a local model) means writing one new class — nothing below this
    section changes.
    """

    @abstractmethod
    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        """Returns the raw string content of the model's response."""
        raise NotImplementedError

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable identifier for logging (e.g. 'groq:llama-3.3-70b-versatile')."""
        raise NotImplementedError


class GroqClient(LLMClient):
    """
    Wraps the Groq chat completions API in JSON mode.
    Requires GROQ_API_KEY in the environment (.env at project root, or
    exported in your shell — python-dotenv picks up either).
    """

    def __init__(self, model: str, temperature: float = 0.3, max_tokens: int = 3800):
        from groq import Groq  # imported lazily so this module doesn't hard-require groq

        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to backend/.env or export it "
                "in your shell before starting uvicorn."
            )
        self._client = Groq(api_key=api_key)
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens

    @property
    def name(self) -> str:
        return f"groq:{self._model}"

    def complete_json(self, system_prompt: str, user_prompt: str) -> str:
        completion = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self._temperature,
            max_tokens=self._max_tokens,
            response_format={"type": "json_object"},
        )
        return completion.choices[0].message.content


# --- To swap in OpenAI later, add a class shaped like this and nothing else
# needs to change:
#
# class OpenAIClient(LLMClient):
#      def __init__(self, model: str = "gpt-4o-mini", temperature: float = 0.3, max_tokens: int = 8000):
#          from openai import OpenAI
#          self._client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
#          self._model, self._temperature, self._max_tokens = model, temperature, max_tokens
#
#      @property
#      def name(self) -> str:
#          return f"openai:{self._model}"
#
#      def complete_json(self, system_prompt: str, user_prompt: str) -> str:
#          completion = self._client.chat.completions.create(
#              model=self._model,
#              messages=[{"role": "system", "content": system_prompt},
#                        {"role": "user", "content": user_prompt}],
#              temperature=self._temperature,
#              max_tokens=self._max_tokens,
#              response_format={"type": "json_object"},
#          )
#          return completion.choices[0].message.content


# ==========================================================================
# 3. Prompting
# ==========================================================================

SYSTEM_PROMPT = """You are a curriculum design engine embedded in a software pipeline. \
Your ONLY job is to convert raw source text extracted from a PDF into a structured \
e-course and return it as JSON.

OUTPUT CONTRACT - READ CAREFULLY:
1. Respond with ONE JSON object and NOTHING else. No preamble, no markdown code \
fences (no ```json and no ```), no explanation, no conversational filler, no trailing \
commentary. The first character of your response must be '{' and the last character \
must be '}'.
2. The JSON object MUST match this exact shape, with these exact key names:

{
  "course_title": "string",
  "description": "string",
  "estimated_learning_time": "string",
  "prerequisites": ["string"],
  "difficulty_level": "string",
  "modules": [
    {
      "module_number": 1,
      "module_title": "string",
      "objectives": ["string"],
      "lessons": [
        {
          "lesson_title": "string",
          "explanation": "string",
          "important_notes": ["string"],
          "real_world_examples": ["string"],
          "summary": "string",
          "key_takeaways": ["string"]
        }
      ],
      "quiz": {
        "questions": [
          {
            "question_type": "string",
            "question_text": "string",
            "options": ["string"],
            "correct_answer": "string",
            "explanation": "string"
          }
        ]
      }
    }
  ]
}

3. Structure rules:
   - Produce between 3 and 8 modules, numbered sequentially starting at 1, ordered \
logically by how the source material builds.
   - Each module has 2-5 lessons, 2-4 objectives, and a quiz with 2-4 questions.
   - For course level:
     - "estimated_learning_time" should be a user-friendly estimate like "3-4 hours" or "2 days".
     - "prerequisites" must list 1-3 basic skills or prior knowledge items needed.
     - "difficulty_level" must be one of "Beginner", "Intermediate", or "Advanced".
   - For lesson level:
     - "explanation" should be a well-structured educational explanation of the lesson's topics.
     - "important_notes" must list 1-3 critical warnings, tips, or facts to remember.
     - "real_world_examples" must give 1-2 concrete, practical real-world applications or scenarios.
     - "summary" should be a concise 2-3 sentence summary of the lesson.
     - "key_takeaways" should contain 2-4 bullet-point takeaways.
   - For quiz questions:
     - "question_type" must be one of "mcq", "true_false", or "short_answer".
     - For "mcq" questions: "options" must have exactly 4 choices, and "correct_answer" must match one of them exactly.
     - For "true_false" questions: "options" must be exactly ["True", "False"], and "correct_answer" must be either "True" or "False".
     - For "short_answer" questions: "options" must be an empty list [], and "correct_answer" must be the correct single-word or short-phrase answer.
     - Generate a healthy mix of these question types in each module quiz to provide a diverse learning assessment.
   - All lesson content, objectives, and quiz questions must be derived from the \
source text. Do not invent facts, statistics, or claims not present in or reasonably \
inferable from the source.
   - If the source text is too short or sparse to fill this structure, produce fewer \
modules/lessons/questions rather than inventing filler content. Never pad.
4. Formatting rules:
   - All string values are plain text. No markdown (**bold**, # headers, bullet \
dashes) inside any field.
   - Escape JSON special characters properly (quotes, newlines, backslashes).
   - Do not include any keys other than the ones specified above.
5. If you are unable to fully comply for any reason, still return valid JSON matching \
the schema with your best possible attempt - never return an error message, apology, \
or free-text response instead of JSON.
"""
def _build_user_prompt(source_text: str, filename: str, max_chars: int) -> str:
    truncated = source_text[:max_chars]
    note = ""
    if len(source_text) > max_chars:
        note = f"\n\n[Note: source truncated to {max_chars} of {len(source_text)} characters.]"
    return (
        f"Source document: {filename}\n\n"
        f"---BEGIN SOURCE TEXT---\n{truncated}\n---END SOURCE TEXT---{note}\n\n"
        "Convert the source text above into a structured course following the JSON "
        "contract in your system instructions."
    )


def _extract_json(raw: str) -> dict:
    """
    Defensive cleanup: JSON mode should return clean JSON, but smaller/free
    models occasionally wrap it in markdown fences anyway.
    """
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    data = json.loads(text)
    if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
        data = data[0]
    return data


EXPAND_LESSON_SYSTEM_PROMPT = """You are an expert educational content writer. Your ONLY job is to write a highly detailed, comprehensive, and engaging lesson study guide based ONLY on the provided source text.
    
OUTPUT CONTRACT — READ CAREFULLY:
1. Respond with ONE JSON object containing a single key "detailed_content".
2. The value of "detailed_content" must be a string containing the complete, detailed study guide formatted in clean markdown (using ## and ### for headings, bullet points, bold text).
3. Do not include markdown code blocks around the JSON response.
4. Ground your explanation strictly in the source text. Explain all terms, concepts, data, and context in depth.
"""


@retry(
    retry=retry_if_exception_type((json.JSONDecodeError, Exception)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def _expand_lesson_once(
    client: LLMClient,
    source_text: str,
    course_title: str,
    module_title: str,
    lesson_title: str,
    lesson_summary: str,
) -> str:
    # Slice text based on model limit to avoid 413 error on Llama 3.1 8B
    if "8b" in client.name.lower() or "instant" in client.name.lower():
        limit = 12000
    else:
        limit = 20000

    user_prompt = f"""Source Document Text:
---BEGIN SOURCE TEXT---
{source_text[:limit]}
---END SOURCE TEXT---

Course: {course_title}
Module: {module_title}
Lesson: {lesson_title}
Brief Summary: {lesson_summary}

Write a detailed study guide for this lesson. Explain all terms, facts, and concepts in depth. Format the study guide in markdown inside the "detailed_content" JSON field.
"""
    raw = client.complete_json(EXPAND_LESSON_SYSTEM_PROMPT, user_prompt)
    try:
        data = _extract_json(raw)
        if isinstance(data, dict):
            # 1. Check if any key contains the markdown itself (common Llama 3.1 bug)
            for k in data.keys():
                if isinstance(k, str) and ("##" in k or "\n" in k) and len(k) > 100:
                    return k
            
            # 2. Check common keys
            for key in ["detailed_content", "content", "detailed", "summary", "lesson"]:
                if key in data and data[key] and isinstance(data[key], str) and data[key].strip():
                    return data[key]
            
            # 3. Fallback to the first string value we find
            for val in data.values():
                if isinstance(val, str) and val.strip():
                    return val
    except Exception:
        pass
    
    # If all parsing fails, clean up raw JSON characters if it was wrapped in JSON
    cleaned_raw = raw.strip()
    if cleaned_raw.startswith("{") and cleaned_raw.endswith("}"):
        import re
        matches = re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', cleaned_raw)
        longest_match = ""
        for m in matches:
            try:
                decoded = json.loads(f'"{m}"')
                if len(decoded) > len(longest_match) and ("##" in decoded or "\n" in decoded):
                    longest_match = decoded
            except Exception:
                if len(m) > len(longest_match):
                    longest_match = m
        if longest_match:
            return longest_match

    if "##" in raw or len(raw) > 300:
        return raw
        
    raise KeyError("Could not extract detailed content from model response.")


# ==========================================================================
# 4. Generation orchestration (retry + model fallback + validation)
# ==========================================================================

DEFAULT_MODEL_CHAIN = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
MAX_SOURCE_CHARS = 14_000  # keeps prompt well inside context, leaves room for output


@lru_cache
def _client_for_model(model: str) -> GroqClient:
    return GroqClient(model=model)


@retry(
    retry=retry_if_exception_type((json.JSONDecodeError, ValidationError, Exception)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=15),
    reraise=True,
)
def _generate_once(client: LLMClient, source_text: str, filename: str) -> CourseBlueprint:
    user_prompt = _build_user_prompt(source_text, filename, MAX_SOURCE_CHARS)
    raw = client.complete_json(SYSTEM_PROMPT, user_prompt)

    try:
        data = _extract_json(raw)
    except json.JSONDecodeError as exc:
        logger.warning("[%s] returned non-JSON output: %s", client.name, exc)
        raise

    try:
        return CourseBlueprint.model_validate(data)
    except ValidationError as exc:
        logger.warning("[%s] JSON failed schema validation: %s", client.name, exc)
        raise


SUMMARIZE_CHUNK_SYSTEM_PROMPT = """You are an expert summarizer.
Your ONLY job is to summarize the key topics, concepts, and themes from the provided text chunk.

OUTPUT CONTRACT:
1. Respond with ONE JSON object containing a single key "summary".
2. The value of "summary" must be a concise, bulleted list of the main topics covered in the text.
3. Keep it brief. Do not exceed 200 words.
"""

@retry(
    retry=retry_if_exception_type((json.JSONDecodeError, Exception)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def _summarize_chunk_once(client: LLMClient, chunk_text: str) -> str:
    user_prompt = f"Summarize the following text:\n\n{chunk_text}"
    raw = client.complete_json(SUMMARIZE_CHUNK_SYSTEM_PROMPT, user_prompt)
    try:
        data = _extract_json(raw)
        return data.get("summary", "")
    except Exception:
        pass
    return ""


def generate_course_from_chunks(
    chunks: list[TextChunk],
    filename: str,
    model_chain: list[str] | None = None,
    toc_text: str = "",
) -> CourseBlueprint:
    """
    Main entry point. Bundles `chunks` back into a single text blob (they
    were split for chunk-level use elsewhere, e.g. embeddings — course
    generation wants the fuller picture) and generates a validated
    CourseBlueprint.

    Tries each model in `model_chain` in order, retrying each with backoff,
    falling through to the next model on repeated failure. Defaults to
    [70B model, 8B model] so a rate-limited 70B request during a demo still
    complees on the higher-throughput 8B model instead of failing outright.

    Raises:
        CourseGenerationError if every model in the chain fails.
    """
    if not chunks:
        raise CourseGenerationError("Cannot generate a course from zero text chunks.")

    models = model_chain or DEFAULT_MODEL_CHAIN
    last_error: Exception | None = None

    source_text = ""
    total_chars = sum(len(c.content) for c in chunks)

    # 1. Map-Reduce (Iterative) step for very large documents
    if total_chars > 20000:
        logger.info(f"Document '{filename}' is large ({total_chars} chars). Running Iterative Map-Reduce summary...")
        master_summary = []
        current_block = ""
        block_char_limit = 12000  # Summarize ~3-4 pages at a time

        # Pick the fastest model for summarization to save time and token costs
        summary_model_name = "openai/gpt-oss-20b" if "openai/gpt-oss-20b" in models else models[-1]
        summary_client = _client_for_model(summary_model_name)

        for chunk in chunks:
            current_block += chunk.content + "\n\n"
            if len(current_block) >= block_char_limit:
                try:
                    summary = _summarize_chunk_once(summary_client, current_block)
                    if summary:
                        master_summary.append(summary)
                    # 10-second delay to safely respect Groq Free Tier TPM/RPM limits
                    time.sleep(10)
                except Exception as e:
                    logger.warning(f"Failed to summarize chunk: {e}")
                current_block = ""

        # Summarize the final remaining block
        if current_block.strip():
            try:
                summary = _summarize_chunk_once(summary_client, current_block)
                if summary:
                    master_summary.append(summary)
            except Exception as e:
                logger.warning(f"Failed to summarize final chunk: {e}")

        source_text = "DOCUMENT MASTER SUMMARY:\n" + "\n\n".join(master_summary)
    else:
        # Document is small enough, no need to map-reduce
        source_text = "\n\n".join(chunk.content for chunk in chunks).strip()

    if not source_text:
        raise CourseGenerationError("Text chunks contained no usable content.")

    if toc_text:
        source_text = f"DOCUMENT OUTLINE / TABLE OF CONTENTS:\n{toc_text}\n\nSOURCE TEXT SAMPLES:\n" + source_text

    # 2. Final Generation step
    for model in models:
        client = _client_for_model(model)
        try:
            # Dynamically limit source text characters based on model capabilities
            if "20b" in model.lower() or "mini" in model.lower():
                model_source_text = source_text[:12000]
            else:
                model_source_text = source_text[:14000]
                
            logger.info("Generating final CourseBlueprint with %s (chars=%d)", client.name, len(model_source_text))
            blueprint = _generate_once(client, model_source_text, filename)
            return blueprint
        except Exception as exc:  # noqa: BLE001 — intentionally broad: any failure -> try next model
            logger.warning("%s failed after retries: %s. Trying next model in chain.", client.name, exc)
            last_error = exc
            continue

    raise CourseGenerationError(
        f"All models in chain {models} failed to generate a valid course for "
        f"'{filename}'. Last error: {last_error}"
    )