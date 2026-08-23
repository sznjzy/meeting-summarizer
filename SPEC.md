# Meeting Summarizer — Placement Assignment Build Specification

## 0. Purpose and Priority

Build a polished, reliable Meeting Summarizer for a placement shortlisting assignment.

The company evaluates the submission on four explicit criteria:

1. Transcription accuracy
2. Summary quality
3. LLM prompt effectiveness
4. Code structure

Required deliverables:

- Public GitHub repository
- `main` branch
- README
- Demo video
- Submission as the GitHub repository link

The submission must follow the provided assignment guidelines:

- Do not commit `node_modules`, `.env`, build artifacts, editor folders, or other unnecessary files.
- Keep dependencies minimal.
- Add a dependency only when it is directly required by an implemented feature.
- The repository must run without errors from a clean clone.
- Keep the project structure clear and professional.
- Do not add unnecessary infrastructure or technologies merely to make the project look larger.

### Critical implementation principle

Do not optimize for the number of features.

Optimize for:

> reliable end-to-end execution + excellent transcription + grounded summaries + clean code + graceful failure handling.

A smaller, highly reliable application is preferable to a larger application with fragile or unnecessary features.

---

# 1. Assignment Objective

Build a working pipeline that:

1. Accepts a meeting audio file.
2. Transcribes the audio using Whisper locally through `faster-whisper`.
3. Produces a structured, action-oriented meeting summary using an LLM.
4. Extracts:
   - meeting title
   - key decisions
   - action items
   - action-item owners when explicitly mentioned
   - due dates when explicitly mentioned
   - open questions
5. Performs a second LLM verification pass to check whether generated decisions and action items are grounded in the transcript.
6. Displays the transcript and generated results in a simple, clean frontend.
7. Persists meeting records and processing results in SQLite.
8. Handles invalid input, transcription failures, LLM failures, and partial failures gracefully.

---

# 2. Scope

## 2.1 Must-have functionality

The final application MUST include:

- Audio upload
- Audio validation
- Local Whisper transcription using `faster-whisper`
- Timestamped transcript segments
- Detected language
- Basic transcription confidence/uncertainty information where available
- Structured LLM summary
- Grounding/verification pass
- Groq primary LLM provider
- Gemini fallback provider
- SQLite persistence
- FastAPI backend
- React/Vite frontend
- Processing status
- Results display
- Clear error handling
- README
- Demo video

## 2.2 Deliberately excluded from the core build

Do NOT add these unless the entire core system is already complete, tested, and stable:

- Speaker diarization
- Fake/heuristic speaker identification
- Audio metadata write-back/tagging
- Calendar/ICS export
- Docker
- Redis
- Celery
- PostgreSQL
- Vector databases
- Semantic search
- Complex authentication
- Complex UI frameworks
- Unnecessary third-party utilities

These features do not directly improve the four stated evaluation criteria enough to justify compromising core reliability.

---

# 3. Recommended Tech Stack

| Layer | Technology | Reason |
|---|---|---|
| ASR | `faster-whisper` | Local Whisper implementation; directly satisfies the Whisper requirement and allows engineering control |
| Backend | FastAPI | Simple, structured API with automatic documentation |
| Database | SQLite + SQLAlchemy | Zero-infrastructure persistence suitable for assignment scope |
| Primary LLM | Groq API | Fast inference and OpenAI-compatible API style |
| Fallback LLM | Google Gemini API | Provides resilience if primary LLM fails or is rate-limited |
| Frontend | React + Vite | Simple upload/status/results interface |
| Language | Python + JavaScript/React | Appropriate for the selected stack |

### Dependency rule

Every dependency must have a concrete purpose.

Before adding a package, ask:

> Can this feature be implemented cleanly using the standard library or an already-installed dependency?

If yes, do not add another package.

Do not add packages simply because they are convenient.

---

# 4. Repository Structure

Use this structure:

```text
meeting-summarizer/
│
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── db.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── transcription.py
│   │   ├── summarizer.py
│   │   ├── prompts.py
│   │   └── processing.py
│   │
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── components/
│   │   │   ├── UploadForm.jsx
│   │   │   ├── ProcessingStatus.jsx
│   │   │   └── ResultsView.jsx
│   │   └── styles.css
│   │
│   ├── package.json
│   └── vite.config.js
│
├── tests/
│   ├── test_summarizer.py
│   ├── test_processing.py
│   └── test_api.py
│
├── .gitignore
├── README.md
└── demo/
    └── README.md
```

Keep the structure understandable.

Do not create files solely to make the repository look more complex.

---

# 5. Backend Architecture

Use the following flow:

```text
                 ┌─────────────────────┐
                 │    Audio Upload     │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ Validate Audio File │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ Save Meeting Record │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │  Faster-Whisper     │
                 │    Transcription    │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ Transcript Quality  │
                 │ / Language Info     │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ LLM Summary Pass    │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ LLM Verification    │
                 │ / Grounding Pass    │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ Store Final Results │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌─────────────────────┐
                 │ React Results View  │
                 └─────────────────────┘
```

---

# 6. API Endpoints

Implement only endpoints that are actually required.

## 6.1 Upload

```text
POST /api/meetings/upload
```

Purpose:

- Accept audio file
- Validate it
- Create meeting record
- Start background processing
- Return meeting ID

Expected response:

```json
{
  "meeting_id": 1,
  "status": "pending"
}
```

Use FastAPI `BackgroundTasks`.

Do NOT introduce Celery, Redis, or another task queue.

---

## 6.2 Processing status

```text
GET /api/meetings/{id}/status
```

Return:

```json
{
  "meeting_id": 1,
  "status": "transcribing"
}
```

Valid states:

```text
pending
transcribing
summarizing
verifying
done
failed
```

If failed, also return a safe user-facing error message.

---

## 6.3 Meeting result

```text
GET /api/meetings/{id}
```

Return:

- meeting information
- transcript
- transcript segments
- detected language
- summary
- verification result
- processing status
- error information if applicable

---

## 6.4 Meeting history

```text
GET /api/meetings
```

Return a lightweight list:

- ID
- filename
- created time
- status

This is optional UI functionality but the backend endpoint is useful if implemented cleanly.

Do not build a complicated dashboard.

---

# 7. Processing Pipeline

The processing flow must be:

```text
Upload
  ↓
Validate
  ↓
Create DB record
  ↓
status = transcribing
  ↓
Whisper transcription
  ↓
Store transcript
  ↓
status = summarizing
  ↓
Primary LLM summary
  ↓
Fallback to Gemini if necessary
  ↓
status = verifying
  ↓
Grounding verification
  ↓
Store verification notes
  ↓
status = done
```

If a stage fails:

```text
status = failed
error_message = safe explanation
```

Do not discard successful earlier results.

For example:

If transcription succeeds but summarization fails:

- Keep the transcript.
- Store the failure.
- Mark the meeting as failed.
- Allow the user to understand what succeeded and what failed.

---

# 8. Transcription

## 8.1 Library

Use:

```text
faster-whisper
```

Do not use multiple ASR libraries.

## 8.2 Model

Start with:

```python
WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)
```

If local hardware is too slow, allow configuration through an environment variable and document the `base` model option.

Example:

```text
WHISPER_MODEL_SIZE=small
```

The model must be loaded once and reused.

Do NOT reload the Whisper model for every request.

## 8.3 Transcript information

For each segment store:

```json
{
  "start": 0.0,
  "end": 4.2,
  "text": "We need to finish the report by Friday.",
  "avg_logprob": -0.35
}
```

Also store:

- complete transcript
- detected language
- language probability where available
- segment timestamps
- uncertainty information where available

## 8.4 Confidence / uncertainty

Use `avg_logprob` from `faster-whisper` as an uncertainty indicator.

Do NOT claim that this is a scientifically calibrated probability.

Use wording such as:

> Low-confidence transcription segment

rather than:

> 72% accurate

A configurable threshold may be used, for example:

```text
avg_logprob < -0.8
```

Flag these segments for user review.

This is directly relevant to the transcription-accuracy evaluation criterion.

---

# 9. Audio Validation

Before transcription:

- Verify that an uploaded file is an allowed audio format.
- Reject obviously invalid file types.
- Reject empty files.
- Handle corrupted audio gracefully.
- Avoid exposing raw server stack traces to the user.

Support common formats such as:

```text
mp3
wav
m4a
```

Document the requirement for FFmpeg because `faster-whisper` depends on it for common audio decoding workflows.

---

# 10. Long Audio Handling

Do not assume every meeting is a 1-minute recording.

At minimum:

- Record tested audio duration in README.
- Avoid loading unnecessary copies of the complete audio into memory.
- Handle transcription exceptions.
- Keep processing status visible.
- Do not crash the server if a long file fails.

If reliable chunked transcription can be implemented without significantly increasing complexity, use it.

Otherwise, document the tested duration range honestly.

Do NOT add a complex distributed processing architecture for this assignment.

---

# 11. Database

Use:

```text
SQLite
SQLAlchemy
```

A single `Meeting` model is sufficient for the assignment unless separation into multiple models genuinely improves the code.

Recommended fields:

```text
id
filename
status
created_at
processing_started_at
processing_completed_at

transcript_text
transcript_segments
detected_language
low_confidence_segments

summary_json
verification_notes

llm_provider_used

error_message
```

Optional:

```text
file_hash
```

Use SHA-256 deduplication only if it can be implemented cleanly without distracting from the core pipeline.

Do not add a separate database server.

---

# 12. LLM Summarization

The summary must be structured.

Required schema:

```json
{
  "meeting_title": "string",
  "decisions": [
    "string"
  ],
  "action_items": [
    {
      "task": "string",
      "owner": "string or null",
      "due_date": "string or null"
    }
  ],
  "open_questions": [
    "string"
  ]
}
```

---

# 13. Summarization Prompt

Use a strong grounding-first prompt.

System instruction:

```text
You are a precise meeting-notes assistant.

Your job is to summarize the meeting transcript accurately.

Only report information that is explicitly stated or directly supported by the transcript.

Do not invent facts, names, deadlines, decisions, responsibilities, or outcomes.

If an owner is not explicitly mentioned, return null.

If a due date is not explicitly mentioned, return null.

If something is unresolved or ambiguous, place it under open_questions rather than guessing.

Do not use outside knowledge.

Return only valid JSON matching the requested schema.
```

User instruction:

```text
Analyze the following meeting transcript.

Return exactly this JSON structure:

{
  "meeting_title": "string",
  "decisions": ["string"],
  "action_items": [
    {
      "task": "string",
      "owner": "string or null",
      "due_date": "string or null"
    }
  ],
  "open_questions": ["string"]
}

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

"""
{transcript_text}
"""
```

Keep prompts in `prompts.py`, not scattered through application code.

---

# 14. LLM Provider Strategy

Use:

```text
Primary: Groq
Fallback: Google Gemini
```

Flow:

```text
Groq
  │
  ├── success → use result
  │
  └── failure → Gemini
                   │
                   ├── success → use result
                   └── failure → mark processing failed
```

Fallback should be used for genuine provider failures such as:

- rate limiting
- timeout
- temporary API failure

Do not silently switch providers for malformed application logic.

Store:

```text
llm_provider_used
```

so the result is traceable.

---

# 15. Defensive JSON Parsing

LLMs can return malformed JSON.

The backend must:

1. Request JSON-only output.
2. Parse the response.
3. Validate the expected schema.
4. Handle markdown fences if a provider incorrectly adds them.
5. Retry once with a corrective instruction if parsing fails.
6. Fail gracefully if the second attempt also fails.

Never pass unchecked LLM output directly into the frontend.

---

# 16. Verification / Grounding Pass

After summary generation, make a second LLM call.

Its purpose is NOT to generate another summary.

Its purpose is to check whether the generated summary is supported by the transcript.

Prompt:

```text
You are a fact-checking assistant.

Verify whether each decision and action item in the generated meeting summary is supported by the original transcript.

Do not rewrite the summary.

Flag claims that are unsupported, invented, or materially stronger than what the transcript says.

Return only valid JSON:

{
  "fully_grounded": true,
  "flagged_items": [
    {
      "item": "string",
      "reason": "string"
    }
  ]
}

Original transcript:

"""
{transcript_text}
"""

Generated summary:

"""
{summary_json}
"""
```

Store:

```json
{
  "fully_grounded": true,
  "flagged_items": []
}
```

If issues are found, DO NOT silently remove them.

Display a clear verification warning in the UI.

This is an important demonstration of responsible LLM usage.

---

# 17. Frontend

Use React + Vite.

Keep the UI simple and professional.

It should contain:

## Upload section

- Audio file picker
- Upload button
- Supported format information
- Error message area

## Processing section

Show:

```text
Uploading...
Transcribing...
Summarizing...
Verifying...
Completed
```

Use polling every 2–3 seconds.

Do not implement WebSockets unless there is a concrete need.

## Results section

Display:

### Meeting title

### Transcript

Scrollable/collapsible transcript.

Low-confidence segments should have a subtle visual indicator.

### Key decisions

Bullet list.

### Action items

Table:

| Task | Owner | Due Date |
|---|---|---|

### Open questions

Bullet list.

### Verification

Show something such as:

```text
✓ Summary grounded in transcript
```

or:

```text
⚠ Verification found items requiring review
```

If flagged items exist, show:

- item
- reason

Do not hide verification failures.

---

# 18. UI Design Principle

This is not a design competition.

Use:

- clean spacing
- readable typography
- clear section hierarchy
- responsive layout
- simple error messages
- subtle status indicators

Do not add:

- unnecessary animations
- complex charts
- large UI libraries
- excessive dependencies
- decorative features that do not improve usability

The frontend should make the evaluator immediately understand the product.

---

# 19. Error Handling Requirements

The application must gracefully handle:

### Invalid file

Example:

```text
Please upload a supported audio file.
```

### Empty file

```text
The uploaded file is empty.
```

### Corrupted audio

```text
The audio could not be processed. Please try another file.
```

### Whisper failure

```text
Transcription failed. Please try again.
```

### Groq failure

Automatically attempt Gemini fallback.

### Both LLM providers fail

Show a clear processing failure.

### Invalid LLM JSON

Retry once, then fail gracefully.

### Frontend polling failure

Stop polling and show a useful error.

Never expose:

- API keys
- stack traces
- internal filesystem paths
- raw provider errors containing sensitive information

---

# 20. Testing

Testing is valuable because code structure is explicitly evaluated.

Do not try to achieve artificial 100% coverage.

Create focused tests for important logic.

Recommended tests:

```text
test_invalid_audio_rejected
test_empty_audio_rejected
test_summary_json_parsing
test_malformed_json_retry
test_summary_schema_validation
test_groq_failure_falls_back_to_gemini
test_verification_result_parsing
test_partial_processing_failure_preserves_transcript
```

Mock external LLM APIs in unit tests.

Do NOT make the test suite depend on live API calls.

If time permits, add a small API test for the upload/status flow.

---

# 21. Optional Differentiators

Only consider these AFTER the complete core system works.

Priority order:

### High value

1. Low-confidence transcript highlighting
2. Focused automated tests
3. Meeting history
4. SHA-256 deduplication

### Medium value

5. Markdown summary export
6. Editable summary with human review

### Low priority / skip unless genuinely useful

7. Audio metadata tagging
8. ICS export
9. Speaker heuristics
10. Semantic search
11. Docker

Do not implement all of them.

A polished core product plus a few meaningful engineering decisions is better than a feature-heavy fragile product.

---

# 22. Speaker Diarization Policy

Do NOT implement fake speaker diarization.

Do not label people as:

```text
Speaker A
Speaker B
```

based only on pauses or other weak heuristics and present that as actual speaker identification.

If true diarization is not implemented, say so honestly in the README.

Do not add `pyannote.audio` merely to claim diarization unless there is enough time to implement and test it properly.

---

# 23. README Requirements

README must contain:

## 1. Project Overview

Explain:

- what the application does
- why it exists
- core pipeline

## 2. Features

List actual implemented features only.

Do not claim features that were not implemented.

## 3. Architecture

Show:

```text
Audio
 ↓
Faster-Whisper
 ↓
Transcript
 ↓
LLM Summary
 ↓
LLM Verification
 ↓
SQLite
 ↓
React UI
```

## 4. Tech Stack

Explain why each technology was selected.

## 5. Setup

Include:

```bash
pip install -r backend/requirements.txt
```

and:

```bash
cd frontend
npm install
npm run dev
```

Explain FFmpeg installation.

Explain environment variables.

## 6. Environment Variables

Provide `.env.example`.

Example:

```text
GROQ_API_KEY=
GEMINI_API_KEY=
WHISPER_MODEL_SIZE=small
DATABASE_URL=sqlite:///./meetings.db
```

Never commit the real `.env`.

## 7. Running the Backend

Example:

```bash
cd backend
uvicorn app.main:app --reload
```

Use the actual import path produced by the implementation.

## 8. Usage

Explain:

```text
Upload audio
→ wait for processing
→ transcription
→ summary
→ verification
→ review results
```

## 9. Design Decisions

Explicitly explain:

- why local Whisper was selected
- why `faster-whisper` was selected
- why structured JSON was used
- why the two-pass LLM architecture was used
- why grounding verification was added
- why Groq is primary
- why Gemini is fallback
- why SQLite is sufficient
- why unnecessary infrastructure was avoided

## 10. Limitations

Be honest about:

- tested audio duration
- supported formats
- language coverage
- absence of true speaker diarization
- local CPU processing time
- any other meaningful limitations

## 11. Testing

Explain how to run tests.

## 12. Demo Video

Add the final demo link.

---

# 24. Demo Video

Target approximately 2–3 minutes.

Show:

1. Application startup
2. Audio upload
3. Processing status
4. Transcript
5. Summary
6. Action items
7. Verification result
8. One low-confidence segment if implemented
9. One error/edge case
10. Brief explanation of architecture

Do not spend most of the video talking.

The evaluator should SEE the working product.

Suggested sequence:

```text
00:00 — Introduce project
00:15 — Upload meeting audio
00:30 — Processing
01:00 — Transcript
01:20 — Decisions/action items
01:45 — Verification
02:00 — Edge-case handling
02:20 — Architecture/design decisions
```

---

# 25. GitHub Requirements

Before pushing:

Check that the repository does NOT contain:

```text
node_modules/
.env
.venv/
__pycache__/
dist/
build/
.idea/
.vscode/
database files
temporary audio files
large test recordings
API keys
```

Use a proper `.gitignore`.

The branch must be:

```text
main
```

Repository must be public.

Do not commit secrets.

---

# 26. Secret Safety

Before making the repository public:

Check Git history for accidentally committed secrets.

For example:

```bash
git log -p
```

Search for:

```text
GROQ_API_KEY
GEMINI_API_KEY
```

If a secret was ever committed, `.gitignore` is NOT enough.

Remove it from history and rotate the exposed key.

---

# 27. Dependency Review Before Submission

Before final submission:

Review:

```text
backend/requirements.txt
frontend/package.json
```

For every dependency ask:

> What feature in this assignment requires this package?

If there is no strong answer, remove it.

Do not add:

- Celery
- Redis
- PostgreSQL
- Docker
- `pyannote`
- vector databases
- `ics`
- audio metadata libraries
- UI libraries

unless the corresponding feature is actually implemented, tested, and worth the added complexity.

Minimal dependencies are a requirement, not a suggestion.

---

# 28. Final Quality Checklist

## Core functionality

- [ ] Audio upload works
- [ ] Invalid files are rejected
- [ ] Whisper transcription works
- [ ] Transcript contains timestamps
- [ ] Language detection works
- [ ] Low-confidence segments are identified if implemented
- [ ] LLM summary works
- [ ] Action items are extracted
- [ ] Owners are not hallucinated
- [ ] Due dates are not hallucinated
- [ ] Open questions are extracted
- [ ] Verification pass works
- [ ] Groq fallback to Gemini works
- [ ] SQLite persistence works
- [ ] Frontend displays results

## Reliability

- [ ] Corrupt audio handled
- [ ] Empty audio handled
- [ ] Whisper failure handled
- [ ] LLM failure handled
- [ ] Invalid JSON handled
- [ ] Partial processing results are preserved
- [ ] No raw stack traces shown to users

## Code quality

- [ ] Clear modules
- [ ] No duplicated logic
- [ ] Prompts separated from application code
- [ ] Configuration separated from application code
- [ ] External API calls isolated
- [ ] Tests for important logic
- [ ] No unnecessary dependencies

## GitHub

- [ ] Repository public
- [ ] Branch is `main`
- [ ] `.env` absent
- [ ] API keys absent
- [ ] `node_modules` absent
- [ ] `.venv` absent
- [ ] build artifacts absent
- [ ] temporary files absent
- [ ] unnecessary audio files absent
- [ ] README complete

## Demo

- [ ] Demo video recorded
- [ ] Happy path shown
- [ ] Edge case shown
- [ ] Final link added to README

---

# 29. Build Order

Antigravity MUST follow this order.

Do not jump to optional features before the core pipeline is stable.

## Phase 1 — Project scaffold

1. Create repository structure.
2. Create FastAPI application.
3. Create React/Vite frontend.
4. Create SQLite/SQLAlchemy setup.
5. Create configuration system.
6. Create `.env.example`.
7. Create `.gitignore`.

## Phase 2 — Backend core

8. Implement audio upload.
9. Implement validation.
10. Create Meeting database record.
11. Implement processing status.
12. Implement background processing skeleton.

## Phase 3 — Transcription

13. Integrate `faster-whisper`.
14. Load the model once.
15. Implement timestamped segments.
16. Store language detection.
17. Store uncertainty information.
18. Test using real short audio.

Do not proceed until transcription is reliable.

## Phase 4 — LLM summary

19. Implement prompt templates.
20. Implement Groq client.
21. Implement structured JSON parsing.
22. Validate summary schema.
23. Implement retry for malformed JSON.
24. Store summary.

## Phase 5 — Verification

25. Implement grounding prompt.
26. Send transcript + summary to verification model.
27. Parse verification response.
28. Store verification notes.
29. Display verification result.

## Phase 6 — Fallback

30. Implement Gemini fallback.
31. Test simulated Groq failure.
32. Confirm Gemini result follows the same schema.

## Phase 7 — Frontend

33. Implement upload form.
34. Implement processing status.
35. Implement polling.
36. Implement transcript view.
37. Implement summary view.
38. Implement action-item table.
39. Implement open-question view.
40. Implement verification display.
41. Implement low-confidence highlighting if available.

## Phase 8 — Robustness

42. Test invalid file.
43. Test empty file.
44. Test corrupted file.
45. Test silent/empty transcript.
46. Test LLM failure.
47. Test malformed JSON.
48. Test partial processing failure.
49. Test longer audio within the supported range.

## Phase 9 — Tests

50. Add focused unit tests.
51. Mock external APIs.
52. Run all tests from a clean environment.

## Phase 10 — Optional polish

Only now consider:

- meeting history
- deduplication
- Markdown export
- editable summary

Stop adding features once the application is polished.

## Phase 11 — Documentation

53. Write README.
54. Document architecture.
55. Document setup.
56. Document dependencies.
57. Document design decisions.
58. Document limitations.
59. Add demo link.

## Phase 12 — Final submission audit

60. Test from a clean clone.
61. Check Git history for secrets.
62. Check `.gitignore`.
63. Review dependencies.
64. Confirm `main` branch.
65. Make repository public.
66. Record demo.
67. Submit GitHub link through the provided submission form before the deadline.

---

# 30. Final Instruction to Antigravity

Treat the four company evaluation criteria as the optimization target:

```text
TRANSCRIPTION ACCURACY
        ↓
SUMMARY QUALITY
        ↓
PROMPT EFFECTIVENESS
        ↓
CODE STRUCTURE
```

Do not add complexity for appearance.

Do not claim capabilities that are not actually implemented.

Do not hallucinate meeting information.

Do not hide verification failures.

Do not hide errors.

Do not add unnecessary dependencies.

Do not commit secrets.

Do not sacrifice the core pipeline for optional features.

The final result should feel like a small but genuinely engineered product:

> Upload meeting audio → accurately transcribe it → generate grounded structured meeting notes → verify the LLM output → clearly present the results → handle failures professionally.

The evaluator should be able to clone the repository, follow the README, run the application, upload an audio file, and understand the engineering decisions without needing to inspect a complicated infrastructure setup.
