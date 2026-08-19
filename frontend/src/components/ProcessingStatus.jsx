import React, { useEffect, useState } from 'react';
import { getMeetingStatus } from '../api';

export default function ProcessingStatus({ meetingId, onComplete, onError }) {
  const [status, setStatus] = useState("pending");
  const [errorMessage, setErrorMessage] = useState(null);

  useEffect(() => {
    if (!meetingId) return;

    let timeoutId;
    const pollStatus = async () => {
      try {
        const response = await getMeetingStatus(meetingId);
        setStatus(response.status);

        if (response.status === "failed") {
           setErrorMessage(response.error_message || "Processing failed.");
           onError();
        } else if (response.status === "done") {
           onComplete();
        } else {
           timeoutId = setTimeout(pollStatus, 2500);
        }
      } catch (err) {
        setErrorMessage(err.message || "Failed to fetch status.");
        setStatus("failed");
        onError();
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
      <div className="status-indicator">
        <p>Current Stage: <strong>{status.charAt(0).toUpperCase() + status.slice(1)}</strong></p>
        {status !== "done" && status !== "failed" && <p className="text-muted">Please wait...</p>}
        {status === "failed" && (
           <div className="error-message">
             <strong>Error:</strong> {errorMessage}
           </div>
        )}
      </div>
    </div>
  );
}
