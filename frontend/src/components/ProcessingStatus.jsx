import React, { useEffect, useState, useRef } from 'react';
import { getMeetingStatus } from '../api';

// Stage weights that reflect real processing time proportions
// Transcription takes the longest (~70% of total time), LLM calls are fast
const STAGE_CONFIG = {
  pending:      { progress: 2,   label: "Queued" },
  transcribing: { progress: 10,  label: "Transcribing audio..." },
  summarizing:  { progress: 80,  label: "Generating summary..." },
  verifying:    { progress: 93,  label: "Verifying accuracy..." },
  done:         { progress: 100, label: "Complete" },
  failed:       { progress: 100, label: "Failed" },
};

// Time budget per stage as a fraction of total estimated time
// Transcription dominates; LLM stages are fast
const STAGE_TIME_FRACTIONS = {
  pending:      0.0,
  transcribing: 0.75,  // 75% of time in transcription
  summarizing:  0.18,  // 18% in summarization
  verifying:    0.07,  // 7% in verification
};

export default function ProcessingStatus({ meetingId, config, onComplete, onError }) {
  const [status, setStatus] = useState("pending");
  const [errorMessage, setErrorMessage] = useState(null);
  const [elapsedTime, setElapsedTime] = useState(0);
  const [stageElapsed, setStageElapsed] = useState(0);
  const [currentStage, setCurrentStage] = useState("pending");
  const pollCountRef = useRef(0);
  const stageStartRef = useRef(Date.now());
  const MAX_POLLS = 720;

  // Estimate total time from audio duration + quality
  const durationSeconds = config?.duration || 0;
  const isHighQuality = config?.quality === 'high';
  const effectiveDuration = durationSeconds > 0 ? durationSeconds : 300;

  // RTF (real-time factor): high uses beam_size=5, fast uses beam_size=1
  // High quality whisper: ~0.35x RTF + ~25s LLM overhead
  // Fast quality whisper: ~0.12x RTF + ~10s LLM overhead
  const estimatedTotalSeconds = isHighQuality
    ? Math.ceil(effectiveDuration * 0.35 + 25)
    : Math.ceil(effectiveDuration * 0.12 + 10);

  // When stage changes, reset stage timer
  useEffect(() => {
    stageStartRef.current = Date.now();
    setStageElapsed(0);
    setCurrentStage(status);
  }, [status]);

  // Global elapsed timer
  useEffect(() => {
    if (status === "done" || status === "failed") return;
    const timer = setInterval(() => {
      setElapsedTime(prev => prev + 1);
      setStageElapsed(Math.floor((Date.now() - stageStartRef.current) / 1000));
    }, 1000);
    return () => clearInterval(timer);
  }, [status]);

  // Progress calculation: interpolate smoothly within current stage band
  const calcProgress = () => {
    if (status === "done") return 100;
    if (status === "failed") return 100;

    const stageBase = STAGE_CONFIG[status]?.progress ?? 0;
    const stages = Object.keys(STAGE_TIME_FRACTIONS);
    const stageIdx = stages.indexOf(status);
    const nextStage = stages[stageIdx + 1];
    const nextBase = nextStage ? STAGE_CONFIG[nextStage]?.progress ?? stageBase : 100;

    // How long this stage is expected to take
    const stageBudget = estimatedTotalSeconds * (STAGE_TIME_FRACTIONS[status] ?? 0.1);
    if (stageBudget === 0) return stageBase;

    // Interpolate within the stage's band, capping at 98% of the next stage's start
    const withinStage = Math.min(0.95, stageElapsed / stageBudget);
    return Math.round(stageBase + withinStage * (nextBase - stageBase));
  };

  const currentProgress = calcProgress();

  // Remaining time: total estimated minus elapsed, but never go below 1s while processing
  const remainingSeconds = status === "done" || status === "failed"
    ? 0
    : Math.max(1, estimatedTotalSeconds - elapsedTime);

  const formatTime = (s) => {
    if (s < 60) return `${s}s`;
    return `${Math.floor(s / 60)}m ${s % 60}s`;
  };

  // Poll for status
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
    return () => { if (timeoutId) clearTimeout(timeoutId); };
  }, [meetingId, onComplete, onError]);

  if (!meetingId) return null;

  const stageLabel = STAGE_CONFIG[status]?.label ?? status;

  return (
    <div className="card">
      <h2>Processing</h2>

      <div className="progress-container">
        <div
          className={`progress-bar ${status === "failed" ? "failed" : ""}`}
          style={{ width: `${currentProgress}%`, transition: "width 1s linear" }}
        ></div>
      </div>

      <div className="progress-label-row">
        <span className="progress-pct">{currentProgress}%</span>
        {status !== "done" && status !== "failed" && (
          <span className="progress-eta">~{formatTime(remainingSeconds)} remaining</span>
        )}
        {status === "done" && <span style={{ color: 'var(--success)' }}>Complete</span>}
      </div>

      <div className="status-indicator">
        <p>
          <strong>$ {stageLabel}</strong>
          {status !== "done" && status !== "failed" && (
            <span className="text-muted"> [{formatTime(elapsedTime)} elapsed]</span>
          )}
        </p>
        {status === "failed" && (
          <div className="error-message" style={{ marginTop: 'var(--sp-sm)' }}>
            {errorMessage}
          </div>
        )}
      </div>
    </div>
  );
}
