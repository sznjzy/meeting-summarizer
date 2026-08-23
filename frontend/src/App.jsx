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
import MeetingHistory from "./components/MeetingHistory";

function App() {
  const [meetingId, setMeetingId] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const [processingConfig, setProcessingConfig] = useState({ quality: 'fast', duration: 0 });
  const [showHistory, setShowHistory] = useState(false);

  useEffect(() => {
    // Basic routing for shareable permalink
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    if (id) {
      setMeetingId(id);
      setIsDone(true);
    }
  }, []);

  const navigateToMeeting = (id) => {
    setMeetingId(id);
    setIsDone(true);
    setShowHistory(false);
    window.history.pushState({}, '', `/?id=${id}`);
  };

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
        {!isProcessing && !isDone && !showHistory && (
          <>
            <div style={{ marginBottom: 'var(--sp-lg)' }}>
              <button className="btn" onClick={() => setShowHistory(true)}>
                View History →
              </button>
            </div>
            <UploadForm
              onUploadStart={handleUploadStart}
              onUploadSuccess={handleUploadSuccess}
              onUploadError={handleUploadError}
            />
          </>
        )}

        {!isProcessing && !isDone && showHistory && (
          <>
            <div style={{ marginBottom: 'var(--sp-lg)' }}>
              <button className="btn" onClick={() => setShowHistory(false)}>
                ← Back to Upload
              </button>
            </div>
            <MeetingHistory onSelectMeeting={navigateToMeeting} />
          </>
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
