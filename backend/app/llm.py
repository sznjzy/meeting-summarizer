"""
backend/app/llm.py

LLM integration for meeting summarization and verification.
"""

import json
import logging
import os
from typing import Any, Tuple
from groq import Groq
from google import genai
from google.genai import types
from app.prompts import SUMMARY_RETRY_INSTRUCTION
from app.config import settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Raised for application-level errors (e.g. max retries exceeded for parsing)."""

    pass


class ProviderError(Exception):
    """Raised when an LLM API call fails completely (e.g., network, auth, rate limit)."""

    pass


def parse_json_response(raw_text: str) -> dict[str, Any]:
    """
    Defensive JSON parsing.
    Strips markdown code blocks if the model erroneously adds them.
    """
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON: {e}. Raw text: {raw_text[:200]}...")
        raise ValueError("Invalid JSON") from e


# Groq client singleton — instantiated once at module load, reused per call.
_groq_client: "Groq | None" = None


def _get_groq_client() -> "Groq":
    global _groq_client
    if _groq_client is None:
        api_key = settings.groq_api_key or os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ProviderError("GROQ_API_KEY environment variable is not set.")
        _groq_client = Groq(api_key=api_key)
    return _groq_client


def call_groq(system_prompt: str, user_prompt: str, quality: str = "fast") -> str:
    """Call the Groq API and return the raw string response."""
    client = _get_groq_client()
    model = settings.groq_model
    if not model:
        if quality == "high":
            model = "openai/gpt-oss-20b"
        else:
            model = "llama-3.1-8b-instant"

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model=model,
            temperature=0.0,
            response_format={"type": "json_object"},
        )
        if not chat_completion.choices:
            raise ProviderError("No choices returned from Groq API.")
        return chat_completion.choices[0].message.content or ""
    except Exception as e:
        logger.error(f"Groq API call failed: {e}")
        raise ProviderError(f"Groq API error: {e}") from e


def call_gemini(system_prompt: str, user_prompt: str, quality: str = "fast") -> str:
    """Call the Gemini API and return the raw string response."""
    api_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ProviderError("GEMINI_API_KEY environment variable is not set.")

    try:
        client = genai.Client(api_key=api_key)
        model = settings.gemini_model
        if not model:
            # Use a consistent gemini model for this account context as 2.0-flash is deprecated
            model = "gemini-3.6-flash"

        response = client.models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )
        return response.text or ""
    except Exception as e:
        logger.error(f"Gemini API call failed: {e}")
        raise ProviderError(f"Gemini API error: {e}") from e


def call_llm_with_fallback(system_prompt: str, user_prompt: str, quality: str = "fast") -> Tuple[str, str]:
    """
    Attempts to call Groq (Primary). If Groq raises a ProviderError, falls back to Gemini.
    Returns (raw_response_text, provider_name).
    """
    try:
        if quality == "fast":
            # For fast quality, prefer Gemini since it is typically faster on this API tier
            try:
                return call_gemini(system_prompt, user_prompt, quality), "gemini"
            except ProviderError as e:
                logger.warning(f"Primary provider (Gemini) failed: {e}. Falling back to Groq.")
                return call_groq(system_prompt, user_prompt, quality), "groq"
        else:
            return call_groq(system_prompt, user_prompt, quality), "groq"
    except ProviderError as e:
        logger.warning(f"Primary provider (Groq) failed: {e}. Falling back to Gemini.")
        return call_gemini(system_prompt, user_prompt, quality), "gemini"


def generate_summary(
    system_prompt: str, user_prompt: str, quality: str = "fast"
) -> Tuple[dict[str, Any], str]:
    """
    Generate summary using LLM with fallback, with 1 retry for malformed JSON.
    Returns the parsed dict and the provider used.
    """
    # Attempt 1
    raw_response, provider = call_llm_with_fallback(system_prompt, user_prompt, quality)
    try:
        data = parse_json_response(raw_response)
        from app.schemas import SummaryResult

        SummaryResult.model_validate(data)
        return data, provider
    except Exception as e:
        logger.warning(f"First attempt failed parsing/validation: {e}. Retrying...")

    # Attempt 2
    retry_user_prompt = user_prompt + "\n\n" + SUMMARY_RETRY_INSTRUCTION
    raw_response, provider = call_llm_with_fallback(system_prompt, retry_user_prompt, quality)
    try:
        data = parse_json_response(raw_response)
        from app.schemas import SummaryResult

        SummaryResult.model_validate(data)
        return data, provider
    except Exception as e:
        logger.error(f"Second attempt failed parsing/validation: {e}")
        raise LLMError("Failed to generate valid summary JSON after retries.") from e


def verify_summary(
    transcript_text: str, summary_data: dict[str, Any], quality: str = "fast"
) -> Tuple[dict[str, Any], str]:
    """
    Perform a verification pass to check the generated summary against the transcript.
    Returns the parsed VerificationResult dictionary and the provider used.
    Includes one retry with a JSON-only reminder on malformed responses.
    """
    from app.prompts import (
        VERIFICATION_SYSTEM_PROMPT,
        VERIFICATION_USER_PROMPT_TEMPLATE,
        VERIFICATION_RETRY_INSTRUCTION,
    )
    from app.schemas import VerificationResult

    summary_json = json.dumps(summary_data, indent=2)
    user_prompt = VERIFICATION_USER_PROMPT_TEMPLATE.format(
        transcript_text=transcript_text, summary_json=summary_json
    )

    # Attempt 1
    raw_response, provider = call_llm_with_fallback(
        VERIFICATION_SYSTEM_PROMPT, user_prompt, quality
    )
    try:
        data = parse_json_response(raw_response)
        VerificationResult.model_validate(data)
        return data, provider
    except Exception as e:
        logger.warning(f"Verification first attempt failed parsing/validation: {e}. Retrying...")

    # Attempt 2 — retry with explicit JSON-only reminder
    retry_user_prompt = user_prompt + "\n\n" + VERIFICATION_RETRY_INSTRUCTION
    raw_response, provider = call_llm_with_fallback(
        VERIFICATION_SYSTEM_PROMPT, retry_user_prompt, quality
    )
    try:
        data = parse_json_response(raw_response)
        VerificationResult.model_validate(data)
        return data, provider
    except Exception as e:
        logger.error(f"Verification second attempt failed parsing/validation: {e}")
        raise LLMError("Verification failed due to malformed response after retry.") from e


def chunk_transcript(text: str, max_words: int, overlap_words: int) -> list[str]:
    """
    Split a long transcript into overlapping word-based chunks.

    Args:
        text: Full transcript text.
        max_words: Maximum words per chunk.
        overlap_words: Words to repeat at the start of each subsequent chunk
                       to preserve cross-boundary context.

    Returns:
        List of chunk strings.
    """
    words = text.split()
    if len(words) <= max_words:
        return [text]

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + max_words, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap_words  # step back by overlap to preserve context

    return chunks


def generate_summary_chunked(
    system_prompt: str,
    transcript_text: str,
    quality: str = "fast",
    max_words: int = 6000,
    overlap_words: int = 150,
) -> tuple[dict, str]:
    """
    Map-reduce summarization for long transcripts.

    1. Split transcript into overlapping chunks.
    2. Summarize each chunk independently (map phase).
    3. Merge all partial summaries into one consolidated final summary (reduce phase).

    Returns the final parsed summary dict and the provider used on the merge step.
    """
    from app.prompts import (
        CHUNK_SUMMARY_SYSTEM_PROMPT,
        CHUNK_SUMMARY_USER_PROMPT_TEMPLATE,
        MERGE_SUMMARY_SYSTEM_PROMPT,
        MERGE_SUMMARY_USER_PROMPT_TEMPLATE,
    )
    import json as _json

    chunks = chunk_transcript(transcript_text, max_words, overlap_words)
    logger.info(
        "Chunked summarization: %d chunks for transcript of %d words.",
        len(chunks), len(transcript_text.split()),
    )

    partial_summaries = []
    last_provider = "unknown"

    for i, chunk in enumerate(chunks):
        chunk_user_prompt = CHUNK_SUMMARY_USER_PROMPT_TEMPLATE.format(chunk_text=chunk)
        raw, provider = call_llm_with_fallback(
            CHUNK_SUMMARY_SYSTEM_PROMPT, chunk_user_prompt, quality
        )
        last_provider = provider
        try:
            partial = parse_json_response(raw)
        except Exception as e:
            logger.warning(
                "Chunk %d/%d: failed to parse — skipping. Error: %s", i + 1, len(chunks), e
            )
            continue
        partial_summaries.append(partial)
        logger.info("Chunk %d/%d summarized via %s.", i + 1, len(chunks), provider)

    if not partial_summaries:
        raise LLMError("All chunks failed to summarize.")

    # Reduce: merge partial summaries into one final JSON
    merge_user_prompt = MERGE_SUMMARY_USER_PROMPT_TEMPLATE.format(
        partial_summaries_json=_json.dumps(partial_summaries, indent=2)
    )
    raw_merged, merge_provider = call_llm_with_fallback(
        MERGE_SUMMARY_SYSTEM_PROMPT, merge_user_prompt, quality
    )
    try:
        merged = parse_json_response(raw_merged)
        from app.schemas import SummaryResult
        SummaryResult.model_validate(merged)
        logger.info("Merge step completed via %s.", merge_provider)
        return merged, merge_provider
    except Exception as e:
        raise LLMError(f"Failed to merge chunk summaries: {e}") from e
