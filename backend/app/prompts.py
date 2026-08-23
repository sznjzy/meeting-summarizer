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

Segments marked [LOW CONFIDENCE] in the transcript may be inaccurate due to poor audio quality. Do not base key decisions or action items solely on these segments.

Return only valid JSON matching the requested schema.

Example:
Transcript:
\"\"\"
We agreed to launch the new feature by end of Q3. Sarah will handle the marketing copy. We still haven't decided on the pricing model.
\"\"\"
Output:
{
  "meeting_title": "Product Launch Planning",
  "key_discussion_points": [
    "Q3 feature launch timeline",
    "Marketing copy ownership",
    "Pricing model discussion"
  ],
  "decisions": [
    "Launch the new feature by end of Q3"
  ],
  "action_items": [
    {
      "task": "Handle the marketing copy",
      "owner": "Sarah",
      "due_date": null
    }
  ],
  "open_questions": [
    "What pricing model should be used for the new feature?"
  ]
}"""

SUMMARY_USER_PROMPT_TEMPLATE: str = """Analyze the following meeting transcript.

Return exactly this JSON structure:

{{
  "meeting_title": "string",
  "key_discussion_points": ["string"],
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

1. Key discussion points are the main topics talked about in the meeting (not necessarily decided upon).
2. Decisions must be decisions actually made in the meeting.
3. Action items must represent tasks actually assigned or explicitly committed to.
4. Never invent an owner.
5. Never invent a deadline.
6. If no owner is mentioned, use null.
7. If no due date is mentioned, use null.
8. Unresolved or ambiguous points belong in open_questions.
9. Do not add information from outside the transcript.
10. Segments marked [LOW CONFIDENCE] may be inaccurate — do not make strong claims based solely on them.
11. Return only JSON.
12. Do not wrap the JSON in markdown code fences.

Transcript:

\"\"\"
{transcript_text}
\"\"\""""

HIGH_QUALITY_SUMMARY_USER_PROMPT_TEMPLATE: str = """Analyze the following meeting transcript in detail.

Return exactly this JSON structure (all fields required):

{{
  "meeting_title": "string",
  "meeting_type": "string (e.g. planning, status update, retrospective, decision, brainstorm, kickoff)",
  "sentiment": "string (e.g. constructive, tense, neutral, enthusiastic, cautious)",
  "topics": ["string (3-5 high-level themes or keywords)"],
  "key_discussion_points": ["string"],
  "decisions": ["string"],
  "action_items": [
    {{
      "task": "string",
      "owner": "string or null",
      "due_date": "string or null"
    }}
  ],
  "open_questions": ["string"],
  "next_steps": ["string (broader team or project follow-ups implied by the discussion, not just assigned tasks)"]
}}

Rules:

1. meeting_type: classify what kind of meeting this was based on the content.
2. sentiment: describe the overall tone and atmosphere of the meeting.
3. topics: extract 3-5 high-level themes or keywords that represent the core subject matter of the meeting.
4. Key discussion points are the main topics talked about (not necessarily decided upon).
5. Decisions must be decisions actually made in the meeting.
6. Action items must represent tasks actually assigned or explicitly committed to.
7. next_steps: include implied follow-ups, dependencies, or broader recommendations even if not explicitly assigned to someone.
8. Never invent an owner or deadline.
9. If no owner is mentioned, use null. If no due date is mentioned, use null.
10. Unresolved or ambiguous points belong in open_questions.
11. Do not add information from outside the transcript.
12. Segments marked [LOW CONFIDENCE] may be inaccurate — do not make strong claims based solely on them.
13. Return only JSON. Do not wrap in markdown code fences.

Transcript:

\"\"\"
{transcript_text}
\"\"\""""

SUMMARY_RETRY_INSTRUCTION: str = """Your previous response was malformed.
Ensure you return ONLY valid JSON matching the exact schema requested, with no markdown formatting, text explanations, or trailing commas."""

# ---------------------------------------------------------------------------
# Chunk summarization prompts  (used when transcript exceeds CHUNK_THRESHOLD_WORDS)
# ---------------------------------------------------------------------------

CHUNK_SUMMARY_SYSTEM_PROMPT: str = """You are a precise meeting-notes assistant summarizing one section of a longer meeting transcript.

Extract all decisions, action items, key discussion points, and open questions that appear in this section.

Only report information explicitly stated in this section.

Do not invent facts, names, deadlines, or outcomes.

Segments marked [LOW CONFIDENCE] may be inaccurate — do not make strong claims based solely on them.

Return only valid JSON:

{
  "key_discussion_points": ["string"],
  "decisions": ["string"],
  "action_items": [
    {
      "task": "string",
      "owner": "string or null",
      "due_date": "string or null"
    }
  ],
  "open_questions": ["string"]
}"""

CHUNK_SUMMARY_USER_PROMPT_TEMPLATE: str = """Transcript section:

\"\"\"
{chunk_text}
\"\"\"

Return ONLY valid JSON. No markdown, no text, no code fences."""

MERGE_SUMMARY_SYSTEM_PROMPT: str = """You are a precise meeting-notes assistant.

You will receive a series of partial summaries from different sections of the same meeting.

Merge them into a single, deduplicated, coherent summary. Remove redundant items.

Return only valid JSON:

{
  "meeting_title": "string",
  "key_discussion_points": ["string"],
  "decisions": ["string"],
  "action_items": [
    {
      "task": "string",
      "owner": "string or null",
      "due_date": "string or null"
    }
  ],
  "open_questions": ["string"]
}"""

MERGE_SUMMARY_USER_PROMPT_TEMPLATE: str = """Partial summaries from meeting sections:

{partial_summaries_json}

Merge these into one complete, deduplicated summary JSON. Return ONLY valid JSON. No markdown, no text, no code fences."""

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
\"\"\"

Return ONLY valid JSON. Do not include any explanation, reasoning, or markdown code fences."""

VERIFICATION_RETRY_INSTRUCTION: str = """Your previous response was not valid JSON.
Return ONLY a raw JSON object with keys 'fully_grounded' (boolean) and 'flagged_items' (array).
No markdown, no text, no code fences. Just the JSON object."""
