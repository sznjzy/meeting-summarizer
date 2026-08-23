import React, { useEffect, useState } from 'react';
import { getMeeting } from '../api';

export default function ResultsView({ meetingId }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
         const response = await getMeeting(meetingId);
         setData(response);
      } catch (err) {
         setError(err.message || "Failed to load meeting results.");
      } finally {
         setLoading(false);
      }
    };
    if (meetingId) fetchData();
  }, [meetingId]);

  if (loading) return <div className="card"><p>Loading results...</p></div>;
  if (error) return <div className="card"><div className="error-message">{error}</div></div>;
  if (!data) return null;

  const {
    filename,
    transcript_text,
    transcript_segments,
    detected_language,
    low_confidence_segments,
    summary,
    verification,
  } = data;

  const title = summary?.meeting_title || filename;

  // Format seconds to MM:SS
  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  // Helper to check if a segment is low confidence
  const isLowConfidence = (segment) => {
    if (!low_confidence_segments) return false;
    // Matching by start time is usually sufficient
    return low_confidence_segments.some(lc => Math.abs(lc.start - segment.start) < 0.1);
  };

  return (
    <div className="results-container">
      {verification && (
        <div className={`card verification-card ${verification.fully_grounded ? 'success' : 'warning'}`}>
          <h3>Verification Status</h3>
          {verification.fully_grounded ? (
            <p className="text-success">✓ Summary verified against transcript</p>
          ) : (
            <div>
              <p className="text-warning">⚠ Review recommended — verification found unsupported claims:</p>
              <ul className="flagged-items-list">
                {verification.flagged_items.map((item, idx) => (
                  <li key={idx}>
                    <strong>Claim:</strong> {item.item}<br/>
                    <strong>Reason:</strong> {item.reason}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      <div className="card">
        <h2>{title}</h2>
        {detected_language && (
          <p className="text-muted">Detected Language: {detected_language.toUpperCase()}</p>
        )}
      </div>

      {summary && (
        <div className="card">
          {summary.key_discussion_points && summary.key_discussion_points.length > 0 && (
            <>
              <h3>Key Discussion Points</h3>
              <ul>
                {summary.key_discussion_points.map((point, idx) => <li key={idx}>{point}</li>)}
              </ul>
            </>
          )}

          <h3 className="mt-md">Decisions</h3>
          {summary.decisions && summary.decisions.length > 0 ? (
            <ul>
              {summary.decisions.map((dec, idx) => <li key={idx}>{dec}</li>)}
            </ul>
          ) : <p className="text-muted">No decisions recorded.</p>}

          <h3 className="mt-md">Action Items</h3>
          {summary.action_items && summary.action_items.length > 0 ? (
            <table className="action-items-table">
              <thead>
                <tr>
                  <th>Task</th>
                  <th>Owner</th>
                  <th>Due Date</th>
                </tr>
              </thead>
              <tbody>
                {summary.action_items.map((ai, idx) => (
                  <tr key={idx}>
                    <td>{ai.task}</td>
                    <td>{ai.owner || 'Unassigned'}</td>
                    <td>{ai.due_date || 'None'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : <p className="text-muted">No action items.</p>}

          <h3 className="mt-md">Open Questions</h3>
          {summary.open_questions && summary.open_questions.length > 0 ? (
             <ul>
               {summary.open_questions.map((oq, idx) => <li key={idx}>{oq}</li>)}
             </ul>
          ) : <p className="text-muted">No open questions.</p>}
        </div>
      )}

      <div className="card">
        <h3>Transcript</h3>
        {transcript_segments && transcript_segments.length > 0 ? (
          <div className="transcript-segments">
            {transcript_segments.map((seg, idx) => {
              const lc = isLowConfidence(seg);
              return (
                <div key={idx} className={`segment ${lc ? 'low-confidence' : ''}`}>
                  <span className="segment-time">[{formatTime(seg.start)} - {formatTime(seg.end)}]</span>
                  <span className="segment-text">{seg.text}</span>
                  {lc && <span className="lc-indicator" title="Low confidence transcription"> (Low Confidence)</span>}
                </div>
              );
            })}
          </div>
        ) : (
          <p>{transcript_text || "No transcript available."}</p>
        )}
      </div>
    </div>
  );
}
