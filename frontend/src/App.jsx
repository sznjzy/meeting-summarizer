/**
 * App.jsx
 *
 * Root component. Composes the three main sections:
 *   1. UploadForm        — accept and submit audio file
 *   2. ProcessingStatus  — poll and display pipeline progress
 *   3. ResultsView       — display transcript, summary, verification
 *
 * State management is local React state only (no external library needed).
 *
 * Implemented in Phase 7. This scaffold renders a placeholder so the
 * Vite dev server starts without errors.
 */

import React, { useState, useEffect } from "react";
import "./styles.css";
import UploadForm from "./components/UploadForm";
import ProcessingStatus from "./components/ProcessingStatus";
import ResultsView from "./components/ResultsView";

function App() {
  const [meetingId, setMeetingId] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const [processingConfig, setProcessingConfig] = useState({ quality: 'fast', duration: 0 });
  useEffect(() => {
    // Basic routing for shareable permalink
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    if (id) {
      setMeetingId(id);
      setIsDone(true);
    }
  }, []);

  const resetToNew = () => {
    setMeetingId(null);
    setIsDone(false);
    setProcessingConfig({ quality: 'fast', duration: 0 });
    window.history.pushState({}, '', '/');
  };

  const handleUploadStart = (config) => {
    setMeetingId(null);
    setProcessingConfig(config);
    setIsProcessing(true);
    setIsDone(false);
  };

  const handleUploadSuccess = (id) => {
    setMeetingId(id);
  };

  const handleUploadError = () => {
    setIsProcessing(false);
  };

  const handleProcessingComplete = () => {
    setIsProcessing(false);
    setIsDone(true);
    window.history.pushState({}, '', `/?id=${meetingId}`);
  };

  const handleProcessingError = () => {
    setIsProcessing(false);
  };

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>[MEETING<br />SUMMARIZER]</h1>
        <div className="header-meta">
          <p>Transcribe, summarize, and extract action items.</p>
        </div>
      </header>

      <main>
        {!isProcessing && !isDone && (
          <UploadForm
            onUploadStart={handleUploadStart}
            onUploadSuccess={handleUploadSuccess}
            onUploadError={handleUploadError}
          />
        )}

        {isProcessing && meetingId && (
          <ProcessingStatus
            meetingId={meetingId}
            config={processingConfig}
            onComplete={handleProcessingComplete}
            onError={handleProcessingError}
          />
        )}

        {isDone && meetingId && (
          <>
            <div style={{ marginBottom: 'var(--sp-lg)', borderBottom: '1px solid var(--border)', paddingBottom: 'var(--sp-lg)' }}>
              <button className="btn" onClick={resetToNew}>
                ← New Meeting
              </button>
            </div>
            <ResultsView meetingId={meetingId} />
          </>
        )}
      </main>
    </div>
  );
}

export default App;
