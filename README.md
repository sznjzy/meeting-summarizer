# Meeting Summarizer

A full-stack application that transcodes audio, transcribes meetings using faster-whisper, and generates structured meeting summaries and action items using Groq with a Gemini fallback. It also includes an LLM-based verification pass to ensure generated claims are grounded in the transcript.

## Setup Instructions

### Prerequisites
- Python 3.10+
- Node.js 18+
- [FFmpeg](https://ffmpeg.org/download.html) installed and in your system PATH.

### Backend Setup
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
4. Create a `.env` file based on `.env.example`:
   ```bash
   copy .env.example .env
   ```
   Add your `GROQ_API_KEY` and `GEMINI_API_KEY`.
5. Start the FastAPI server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

### Frontend Setup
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

## Usage
- Open your browser to `http://localhost:5173`.
- Select a valid audio file (.mp3, .wav, .m4a) and click "Upload".
- Wait for the processing to finish (upload -> transcription -> summarization -> verification).
- View the meeting summary, decisions, action items, and verification status.
