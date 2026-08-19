"""
backend/app/prompts.py

All LLM prompt strings live here and nowhere else (SPEC.md §13).

This module contains only string constants.
No application logic, no API calls, no imports of application modules.

Populated in Phase 4 (summary prompts) and Phase 5 (verification prompt).
"""

# ---------------------------------------------------------------------------
# Summary prompts  (Phase 4)
# ---------------------------------------------------------------------------

SUMMARY_SYSTEM_PROMPT: str = """You are a precise meeting-notes assistant.

Your job is to summarize the meeting transcript accurately.

Only report information that is explicitly stated or directly supported by the transcript.

Do not invent facts, names, deadlines, decisions, responsibilities, or outcomes.

If an owner is not explicitly mentioned, return null.

If a due date is not explicitly mentioned, return null.

If something is unresolved or ambiguous, place it under open_questions rather than guessing.

Do not use outside knowledge.

Return only valid JSON matching the requested schema."""

SUMMARY_USER_PROMPT_TEMPLATE: str = """Analyze the following meeting transcript.

Return exactly this JSON structure:

{{
  "meeting_title": "string",
  "decisions": ["string"],
  "action_items": [
    {{
      "task": "string",
      "owner": "string or null",
      "due_date": "string or null"
    }}
  ],
  "open_questions": ["string"]
}}

Rules:

1. Decisions must be decisions actually made in the meeting.
2. Action items must represent tasks actually assigned or explicitly committed to.
3. Never invent an owner.
4. Never invent a deadline.
5. If no owner is mentioned, use null.
6. If no due date is mentioned, use null.
7. Unresolved or ambiguous points belong in open_questions.
8. Do not add information from outside the transcript.
9. Return only JSON.
10. Do not wrap the JSON in markdown code fences.

Transcript:

\"\"\"
{transcript_text}
\"\"\""""

SUMMARY_RETRY_INSTRUCTION: str = """Your previous response was malformed.
Ensure you return ONLY valid JSON matching the exact schema requested, with no markdown formatting, text explanations, or trailing commas."""

# ---------------------------------------------------------------------------
# Verification / grounding prompts  (Phase 5)
# ---------------------------------------------------------------------------

VERIFICATION_SYSTEM_PROMPT: str = """You are a fact-checking assistant.

Verify whether each decision and action item in the generated meeting summary is supported by the original transcript.

Do not rewrite the summary.

Flag claims that are unsupported, invented, or materially stronger than what the transcript says.

Return only valid JSON:

{{
  "fully_grounded": true,
  "flagged_items": [
    {{
      "item": "string",
      "reason": "string"
    }}
  ]
}}"""

VERIFICATION_USER_PROMPT_TEMPLATE: str = """Original transcript:

\"\"\"
{transcript_text}
\"\"\"

Generated summary:

\"\"\"
{summary_json}
\"\"\""""
