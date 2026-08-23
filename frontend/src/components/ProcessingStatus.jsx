import React, { useEffect, useState, useRef } from 'react';
import { getMeetingStatus } from '../api';

export default function ProcessingStatus({ meetingId, config, onComplete, onError }) {
  const [status, setStatus] = useState("pending");
  const [errorMessage, setErrorMessage] = useState(null);
  const [elapsedTime, setElapsedTime] = useState(0);
  const pollCountRef = useRef(0);
  const MAX_POLLS = 720; // 30 minutes at 2.5s intervals

  // Calculate estimated time based on actual audio duration
  const durationSeconds = config?.duration || 0;
  const isHighQuality = config?.quality === 'high';
  
  // Base cost per second of audio + constant overhead
  // If duration is 0 (fallback), assume 5 minutes (300s)
  const effectiveDuration = durationSeconds > 0 ? durationSeconds : 300;
  const estimatedTotalSeconds = isHighQuality 
    ? Math.ceil(effectiveDuration * 0.3 + 15) // RTF ~0.3 + 15s overhead
    : Math.ceil(effectiveDuration * 0.1 + 5); // RTF ~0.1 + 5s overhead

  const remainingSeconds = Math.max(0, estimatedTotalSeconds - elapsedTime);

  // Map status to progress percentage
  const getProgress = (currentStatus) => {
    switch (currentStatus) {
      case "pending": return 5;
      case "transcribing": return 15;
      case "summarizing": return 75;
      case "verifying": return 90;
      case "done": return 100;
      case "failed": return 100;
      default: return 0;
    }
  };

  // Combine stage-based and time-based progress for a smooth, non-blocking bar
  const timeBasedProgress = Math.min(95, (elapsedTime / estimatedTotalSeconds) * 100);
  const currentProgress = status === "done" || status === "failed" 
    ? getProgress(status)
    : Math.max(getProgress(status), timeBasedProgress);

  // Timer for elapsed time
  useEffect(() => {
    if (status === "done" || status === "failed") return;
    const timer = setInterval(() => {
      setElapsedTime(prev => prev + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [status]);

  useEffect(() => {
    if (!meetingId) return;

    let timeoutId;

    const pollStatus = async () => {
      if (pollCountRef.current > MAX_POLLS) {
        setStatus("failed");
        setErrorMessage("Processing timed out. Please try uploading again.");
        onError();
        return;
      }
      
      pollCountRef.current += 1;

      try {
        const data = await getMeetingStatus(meetingId);
        setStatus(data.status);

        if (data.status === "done") {
          onComplete(meetingId);
        } else if (data.status === "failed") {
          setErrorMessage(data.error_message || "Processing failed.");
          onError();
        } else {
          timeoutId = setTimeout(pollStatus, 2500);
        }
      } catch (err) {
        setErrorMessage("Failed to check status. Retrying...");
        timeoutId = setTimeout(pollStatus, 5000);
      }
    };

    pollStatus();

    return () => {
      if (timeoutId) clearTimeout(timeoutId);
    };
  }, [meetingId, onComplete, onError]);

  if (!meetingId) return null;

  return (
    <div className="card">
      <h2>Processing Status</h2>
      
      <div className="progress-container">
        <div 
          className={`progress-bar ${status === "failed" ? "failed" : ""}`} 
          style={{ width: `${currentProgress}%` }}
        ></div>
      </div>

      <div className="status-indicator">
        <p>Current Stage: <strong>{status.charAt(0).toUpperCase() + status.slice(1)}</strong></p>
        {status !== "done" && status !== "failed" && (
          <p className="text-muted">
            Please wait... (Elapsed: {elapsedTime}s | Estimated remaining: ~{remainingSeconds}s)
          </p>
        )}
        {status === "failed" && (
           <div className="error-message">
             <strong>Error:</strong> {errorMessage}
           </div>
        )}
      </div>
    </div>
  );
}
