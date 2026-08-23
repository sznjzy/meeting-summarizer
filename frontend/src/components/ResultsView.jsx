import React, { useEffect, useState } from 'react';
import { getMeeting } from '../api';

export default function ResultsView({ meetingId }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");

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

  if (loading) return <div className="card"><p className="text-muted">// Loading results...</p></div>;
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

  const isLowConfidence = (segment) => {
    if (!low_confidence_segments) return false;
    return low_confidence_segments.some(lc => Math.abs(lc.start - segment.start) < 0.1);
  };

  const isActionVerified = (taskText) => {
    if (!verification || !verification.flagged_items) return true;
    // If the task text appears in any flagged item, it's unverified.
    // Basic substring check for simplicity.
    return !verification.flagged_items.some(flag => flag.item.includes(taskText) || taskText.includes(flag.item));
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  const generateMarkdown = () => {
    let md = `# ${title}\n\n`;
    if (summary) {
      if (summary.key_discussion_points?.length) {
        md += `## Key Discussion Points\n${summary.key_discussion_points.map(p => `- ${p}`).join('\n')}\n\n`;
      }
      if (summary.decisions?.length) {
        md += `## Decisions\n${summary.decisions.map(d => `- ${d}`).join('\n')}\n\n`;
      }
      if (summary.action_items?.length) {
        md += `## Action Items\n${summary.action_items.map(ai => `- [ ] ${ai.task} (Owner: ${ai.owner || 'None'}, Due: ${ai.due_date || 'None'})`).join('\n')}\n\n`;
      }
      if (summary.open_questions?.length) {
        md += `## Open Questions\n${summary.open_questions.map(q => `- ${q}`).join('\n')}\n\n`;
      }
      if (summary.next_steps?.length) {
        md += `## Next Steps\n${summary.next_steps.map(ns => `- ${ns}`).join('\n')}\n\n`;
      }
    }
    return md;
  };

  const exportFile = (content, ext) => {
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `meeting_${meetingId}_summary.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Calculate Stats
  const durationSec = transcript_segments?.length > 0 
    ? transcript_segments[transcript_segments.length - 1].end - transcript_segments[0].start
    : 0;
  const wordCount = transcript_text ? transcript_text.split(/\s+/).length : 0;
  const actionCount = summary?.action_items?.length || 0;
  const decisionCount = summary?.decisions?.length || 0;

  const audioUrl = `http://localhost:8000/uploads/${meetingId}_${filename}`;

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
        
        <div className="meeting-meta" style={{ marginBottom: '1rem' }}>
          {detected_language && <span className="meta-badge lang-badge">LANG: {detected_language.toUpperCase()}</span>}
          {summary?.meeting_type && <span className="meta-badge type-badge">TYPE: {summary.meeting_type}</span>}
          {summary?.sentiment && <span className="meta-badge sentiment-badge">TONE: {summary.sentiment}</span>}
          {summary?.topics && summary.topics.map((t, i) => (
            <span key={i} className="meta-badge type-badge">#{t}</span>
          ))}
        </div>

        <div style={{ display: 'flex', gap: '2rem', marginBottom: '1rem', flexWrap: 'wrap', borderTop: '1px solid var(--border)', borderBottom: '1px solid var(--border)', padding: '1rem 0' }}>
          <div><strong>DURATION:</strong> {formatTime(durationSec)}</div>
          <div><strong>WORDS:</strong> {wordCount}</div>
          <div><strong>ACTIONS:</strong> {actionCount}</div>
          <div><strong>DECISIONS:</strong> {decisionCount}</div>
        </div>

        <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem', alignItems: 'center' }}>
          <audio controls src={audioUrl} style={{ flexGrow: 1, height: '40px' }} />
          <button className="btn" onClick={() => exportFile(generateMarkdown(), 'md')}>Export MD</button>
          <button className="btn" onClick={() => exportFile(generateMarkdown(), 'txt')}>Export TXT</button>
        </div>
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

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1.5rem' }}>
            <h3 style={{ margin: 0 }}>Decisions</h3>
            {summary.decisions?.length > 0 && (
              <button className="btn" style={{ padding: '0.25rem 0.5rem', fontSize: '0.8rem' }} onClick={() => copyToClipboard(summary.decisions.map(d=>`- ${d}`).join('\n'))}>[COPY]</button>
            )}
          </div>
          {summary.decisions && summary.decisions.length > 0 ? (
            <ul>
              {summary.decisions.map((dec, idx) => <li key={idx}>{dec}</li>)}
            </ul>
          ) : <p className="text-muted">No decisions recorded.</p>}

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1.5rem' }}>
            <h3 style={{ margin: 0 }}>Action Items</h3>
            {summary.action_items?.length > 0 && (
              <button className="btn" style={{ padding: '0.25rem 0.5rem', fontSize: '0.8rem' }} onClick={() => copyToClipboard(summary.action_items.map(a=>`- [ ] ${a.task}`).join('\n'))}>[COPY]</button>
            )}
          </div>
          {summary.action_items && summary.action_items.length > 0 ? (
            <table className="action-items-table">
              <thead>
                <tr>
                  <th>Task</th>
                  <th>Owner</th>
                  <th>Due Date</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {summary.action_items.map((ai, idx) => {
                  const verified = isActionVerified(ai.task);
                  return (
                    <tr key={idx}>
                      <td>{ai.task}</td>
                      <td>{ai.owner || 'Unassigned'}</td>
                      <td>{ai.due_date || 'None'}</td>
                      <td>
                        <span className={`badge badge-${verified ? 'verified' : 'unverified'}`}>
                          {verified ? '✓ VERIFIED' : '⚠ UNVERIFIED'}
                        </span>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          ) : <p className="text-muted">No action items.</p>}

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1.5rem' }}>
            <h3 style={{ margin: 0 }}>Open Questions</h3>
            {summary.open_questions?.length > 0 && (
              <button className="btn" style={{ padding: '0.25rem 0.5rem', fontSize: '0.8rem' }} onClick={() => copyToClipboard(summary.open_questions.map(q=>`- ${q}`).join('\n'))}>[COPY]</button>
            )}
          </div>
          {summary.open_questions && summary.open_questions.length > 0 ? (
             <ul>
               {summary.open_questions.map((oq, idx) => <li key={idx}>{oq}</li>)}
             </ul>
          ) : <p className="text-muted">No open questions.</p>}

          {summary.next_steps && summary.next_steps.length > 0 && (
            <>
              <h3 className="mt-md">Next Steps</h3>
              <ul className="next-steps-list">
                {summary.next_steps.map((step, idx) => <li key={idx}>{step}</li>)}
              </ul>
            </>
          )}
        </div>
      )}

      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h3 style={{ margin: 0 }}>Transcript</h3>
          <input 
            type="text" 
            placeholder="Search transcript..." 
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{ padding: '0.5rem', border: '1px solid var(--border)', background: 'transparent', color: 'var(--text)', width: '250px', fontFamily: 'inherit' }}
          />
        </div>
        {transcript_segments && transcript_segments.length > 0 ? (
          <div className="transcript-segments">
            {transcript_segments
              .filter(seg => seg.text.toLowerCase().includes(searchQuery.toLowerCase()))
              .map((seg, idx) => {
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
