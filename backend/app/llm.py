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


def call_groq(system_prompt: str, user_prompt: str) -> str:
    """Call the Groq API and return the raw string response."""
    api_key = settings.groq_api_key or os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ProviderError("GROQ_API_KEY environment variable is not set.")

    client = Groq(api_key=api_key)
    model = os.getenv("GROQ_MODEL", "groq/compound")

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


def call_gemini(system_prompt: str, user_prompt: str) -> str:
    """Call the Gemini API and return the raw string response."""
    api_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ProviderError("GEMINI_API_KEY environment variable is not set.")

    try:
        client = genai.Client(api_key=api_key)
        model = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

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


def call_llm_with_fallback(system_prompt: str, user_prompt: str) -> Tuple[str, str]:
    """
    Attempts to call Groq (Primary). If Groq raises a ProviderError, falls back to Gemini.
    Returns (raw_response_text, provider_name).
    """
    try:
        return call_groq(system_prompt, user_prompt), "groq"
    except ProviderError as e:
        logger.warning(f"Primary provider (Groq) failed: {e}. Falling back to Gemini.")
        return call_gemini(system_prompt, user_prompt), "gemini"


def generate_summary(
    system_prompt: str, user_prompt: str
) -> Tuple[dict[str, Any], str]:
    """
    Generate summary using LLM with fallback, with 1 retry for malformed JSON.
    Returns the parsed dict and the provider used.
    """
    # Attempt 1
    raw_response, provider = call_llm_with_fallback(system_prompt, user_prompt)
    try:
        data = parse_json_response(raw_response)
        from app.schemas import SummaryResult

        SummaryResult.model_validate(data)
        return data, provider
    except Exception as e:
        logger.warning(f"First attempt failed parsing/validation: {e}. Retrying...")

    # Attempt 2
    retry_user_prompt = user_prompt + "\n\n" + SUMMARY_RETRY_INSTRUCTION
    raw_response, provider = call_llm_with_fallback(system_prompt, retry_user_prompt)
    try:
        data = parse_json_response(raw_response)
        from app.schemas import SummaryResult

        SummaryResult.model_validate(data)
        return data, provider
    except Exception as e:
        logger.error(f"Second attempt failed parsing/validation: {e}")
        raise LLMError("Failed to generate valid summary JSON after retries.") from e


def verify_summary(
    transcript_text: str, summary_data: dict[str, Any]
) -> Tuple[dict[str, Any], str]:
    """
    Perform a verification pass to check the generated summary against the transcript.
    Returns the parsed VerificationResult dictionary and the provider used.
    """
    from app.prompts import (
        VERIFICATION_SYSTEM_PROMPT,
        VERIFICATION_USER_PROMPT_TEMPLATE,
    )
    from app.schemas import VerificationResult

    summary_json = json.dumps(summary_data, indent=2)
    user_prompt = VERIFICATION_USER_PROMPT_TEMPLATE.format(
        transcript_text=transcript_text, summary_json=summary_json
    )

    raw_response, provider = call_llm_with_fallback(
        VERIFICATION_SYSTEM_PROMPT, user_prompt
    )
    try:
        data = parse_json_response(raw_response)
        VerificationResult.model_validate(data)
        return data, provider
    except Exception as e:
        logger.error(f"Failed to generate valid verification JSON: {e}")
        raise LLMError("Verification failed due to malformed response.") from e
