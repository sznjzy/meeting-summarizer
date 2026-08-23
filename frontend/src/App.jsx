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

import React, { useState } from "react";
import "./styles.css";
import UploadForm from "./components/UploadForm";
import ProcessingStatus from "./components/ProcessingStatus";
import ResultsView from "./components/ResultsView";

function App() {
  const [meetingId, setMeetingId] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const [processingConfig, setProcessingConfig] = useState({ quality: 'fast', duration: 0 });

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
  };

  const handleProcessingError = () => {
    setIsProcessing(false);
  };

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>Meeting Summarizer</h1>
        <p>Upload a meeting recording to get a structured summary.</p>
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
          <ResultsView meetingId={meetingId} />
        )}
      </main>
    </div>
  );
}

export default App;
