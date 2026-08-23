# Meeting Summarizer

## 1. Project Overview
A full-stack application that accepts meeting audio, transcribes it using faster-whisper, and generates structured meeting summaries and action items. It leverages a primary LLM (Groq) with a fallback (Gemini) and includes an LLM-based verification pass to ensure generated claims are grounded in the transcript.

## 2. Features
- Audio upload and local transcription (supports .mp3, .wav, .m4a)
- **Selectable Quality Modes:** Choose between "Fast" (greedy decode, standard summary) and "Accurate" (beam search, detailed LLM insights).
- Local transcription using `faster-whisper`
- **Chunked Summarization:** Automatically handles very long meetings by recursively chunking the transcript.
- **Low-Confidence Annotation:** Flags uncertain transcription segments to the LLM to prevent hallucinations.
- Structured meeting summary, action items, and topic extraction
- Automatic LLM fallback from Groq to Gemini on provider failures
- LLM verification pass to ground claims in the transcript (Verifies Action Items)
- SQLite database to store meetings and results
- Modern Brutalist React UI for uploading and viewing results
- **Real-time Processing Updates:** Live progress bar with estimated time remaining and stage indicators.
- **Shareable Permalinks:** Reload specific meeting results instantly via URL
- **Embedded Audio Player:** Listen to the meeting while reading the transcript
- **Markdown/TXT Export:** Instantly download the summary to your computer
- **Meeting Stats:** Quick view of duration, word count, actions, and decisions
- **Transcript Search:** Instantly filter transcript segments by keyword
- **One-Click Copy:** Easily copy sections (Decisions, Action Items) to clipboard

## 3. Architecture / Processing Pipeline
Audio → faster-whisper → Transcript → Groq → Gemini fallback → Structured Summary → LLM Verification → SQLite → React UI

## 4. Tech Stack
- **Backend:** FastAPI, Python, SQLite, SQLAlchemy, faster-whisper, python-multipart
- **LLM Integration:** Groq (primary), Gemini (fallback)
- **Frontend:** React, Vite

## 5. Project Structure
```text
.
├── backend/
│   ├── app/                 # FastAPI application (routes, db, llm, models, schemas)
│   ├── requirements.txt     # Python dependencies
│   └── .env.example         # Example environment variables
├── frontend/
│   ├── src/                 # React frontend source code
│   ├── package.json         # Node dependencies
│   └── vite.config.js       # Vite configuration
└── tests/                   # Backend tests (API, LLM, processing)
```

## 6. Prerequisites
- Python 3.10+
- Node.js 18+
- [FFmpeg](https://ffmpeg.org/download.html) installed and in your system PATH.

## 7. Backend Setup
1. Navigate to the backend directory:

```bash
cd backend
```

2. Create and activate a virtual environment:

```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

## 8. Frontend Setup
1. Navigate to the frontend directory:

```bash
cd frontend
```

2. Install dependencies:

```bash
npm install
```

3. Start the Vite development server:

```bash
npm run dev
```

## 9. Environment Variables
Create a `.env` file in the `backend` directory based on `.env.example`:

```bash
copy .env.example .env
```

Key variables include:
- `GROQ_API_KEY`: API key for Groq (Primary LLM)
- `GEMINI_API_KEY`: API key for Gemini (Fallback LLM)
- `WHISPER_MODEL_SIZE`: Whisper model size (e.g., `small` or `base`)
- `DATABASE_URL`: SQLite database URL
- `MAX_UPLOAD_BYTES`: Maximum audio file size limit
- `LOW_CONFIDENCE_THRESHOLD`: Threshold for flagging low-confidence transcription segments

## 10. Usage
1. Start the FastAPI server (from the `backend` directory):

```bash
uvicorn app.main:app --reload --port 8000
```

2. Open your browser to `http://localhost:5173`.
3. Select a valid audio file (.mp3, .wav, .m4a) and click "Upload".
4. Wait for the processing to finish (upload -> transcription -> summarization -> verification).
5. View the meeting summary, decisions, action items, and verification status.

## 11. LLM Architecture
- **Groq is primary:** The application attempts to use Groq for all generations.
- **Gemini is fallback:** If Groq fails due to provider-level errors (e.g., network, auth, rate limit), the application automatically falls back to Gemini.
- **Chunked Summarization:** Handles arbitrarily long meetings by recursively chunking the transcript if it exceeds the maximum context window, merging intermediate summaries into a final coherent document.
- **Retry Logic:** For malformed or invalid schema responses, the application uses retry logic with updated instructions rather than silently switching providers.

## 12. Verification / Grounding
A secondary LLM verification pass is performed after summarization. It checks the generated summary against the raw transcript to ensure accuracy and grounding, producing a verification result that is saved and displayed to the user.

## 13. Testing
Backend functionality is tested using `pytest`. The `tests/` directory contains:
- `test_api.py`: Tests for API endpoints.
- `test_llm.py`: Tests for LLM integration, parsing, and fallback logic.
- `test_processing.py`: Tests for the transcription and data pipeline.

## 14. Error Handling
- **LLM Errors:** Custom `ProviderError` for API failures triggering fallback, and `LLMError` for unrecoverable validation/parsing issues.
- **File Uploads:** Size constraints are enforced based on `MAX_UPLOAD_BYTES`.
- **Defensive JSON Parsing:** Strips markdown code blocks if the model erroneously adds them to its JSON output.

## 15. Limitations
- **No Speaker Diarization:** Transcripts do not identify separate speakers.
- **Local Deployment Only:** This project uses a SQLite database and local Vite server; it is not configured for production deployment.

## 16. Demo Video
https://github.com/sznjzy/meeting-summarizer/raw/main/demo/demo.mp4
