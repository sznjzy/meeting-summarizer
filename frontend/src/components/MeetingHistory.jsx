import React, { useState, useEffect } from 'react';
import { getMeetings } from '../api';

function MeetingHistory({ onSelectMeeting }) {
  const [meetings, setMeetings] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function fetchMeetings() {
      try {
        const data = await getMeetings();
        setMeetings(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setIsLoading(false);
      }
    }
    fetchMeetings();
  }, []);

  if (isLoading) {
    return <div className="card">Loading history...</div>;
  }

  if (error) {
    return <div className="card text-error">Failed to load history: {error}</div>;
  }

  if (meetings.length === 0) {
    return <div className="card text-dim">No past meetings found.</div>;
  }

  return (
    <div className="card">
      <h2>History</h2>
      <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
        {meetings.map((m) => (
          <li key={m.meeting_id} style={{ marginBottom: '1rem', borderBottom: '1px solid var(--border)', paddingBottom: '1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <strong>{m.filename}</strong>
                <div className="text-dim" style={{ fontSize: '0.8rem', marginTop: '0.25rem' }}>
                  {new Date(m.created_at).toLocaleString()}
                </div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <span className={`badge badge-${m.status === 'completed' ? 'verified' : 'unverified'}`}>
                  {m.status.toUpperCase()}
                </span>
                <button
                  className="btn"
                  onClick={() => onSelectMeeting(m.meeting_id)}
                  disabled={m.status !== 'completed'}
                >
                  View →
                </button>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default MeetingHistory;
