import React, { useState, useEffect, useRef } from 'react';
import { uploadMeeting } from '../api';

export default function UploadForm({ onUploadStart, onUploadSuccess, onUploadError }) {
  const [file, setFile] = useState(null);
  const [quality, setQuality] = useState('fast');
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState(null);
  const audioUrlRef = useRef(null);

  useEffect(() => {
    return () => {
      if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
    };
  }, []);

  const handleFileChange = (e) => {
    setError(null);
    if (e.target.files && e.target.files.length > 0) {
      setFile(e.target.files[0]);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setError(null);
    const dropped = e.dataTransfer.files[0];
    if (dropped) setFile(dropped);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) { setError("Please select a file."); return; }

    const validTypes = ['.mp3', '.wav', '.m4a'];
    const filename = file.name.toLowerCase();
    if (!validTypes.some(ext => filename.endsWith(ext))) {
      setError("Unsupported format. Use mp3, wav, or m4a.");
      return;
    }

    setIsUploading(true);
    setError(null);

    const audioUrl = URL.createObjectURL(file);
    audioUrlRef.current = audioUrl;
    const audio = new Audio(audioUrl);

    const proceed = async (duration) => {
      URL.revokeObjectURL(audioUrl);
      audioUrlRef.current = null;
      onUploadStart({ quality, duration });
      try {
        const response = await uploadMeeting(file, quality);
        onUploadSuccess(response.meeting_id);
      } catch (err) {
        setError(err.message || "Upload failed. Please try again.");
        onUploadError();
      } finally {
        setIsUploading(false);
      }
    };

    audio.onloadedmetadata = () => proceed(audio.duration);
    audio.onerror = () => proceed(0);
  };

  const formatBytes = (bytes) => {
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="card">
      <h2>Upload Meeting</h2>
      <form onSubmit={handleSubmit}>

        {/* Drop zone */}
        <div className="form-group">
          <div
            className={`file-input-wrapper ${file ? 'file-selected' : ''}`}
            onDrop={handleDrop}
            onDragOver={(e) => e.preventDefault()}
          >
            <input
              type="file"
              accept=".mp3,.wav,.m4a"
              onChange={handleFileChange}
              disabled={isUploading}
            />
            <span className="file-input-label">
              {file ? (
                <>
                  <strong>↳ {file.name}</strong>
                  {formatBytes(file.size)} · mp3/wav/m4a
                </>
              ) : (
                <>
                  <strong>Drop audio file here</strong>
                  or click to browse · mp3, wav, m4a
                </>
              )}
            </span>
          </div>
        </div>

        {/* Quality selector */}
        <div className="form-group quality-group">
          <span className="quality-label">Processing Quality</span>
          <div className="radio-options">
            <div className="radio-option">
              <input
                type="radio"
                id="quality-fast"
                name="quality"
                value="fast"
                checked={quality === 'fast'}
                onChange={(e) => setQuality(e.target.value)}
                disabled={isUploading}
              />
              <label htmlFor="quality-fast">
                <span className="radio-name">Fast</span>
                <span className="radio-desc">Quick result · greedy decode · standard summary</span>
              </label>
            </div>
            <div className="radio-option">
              <input
                type="radio"
                id="quality-high"
                name="quality"
                value="high"
                checked={quality === 'high'}
                onChange={(e) => setQuality(e.target.value)}
                disabled={isUploading}
              />
              <label htmlFor="quality-high">
                <span className="radio-name">Accurate</span>
                <span className="radio-desc">Beam search · sentiment · next steps · meeting type</span>
              </label>
            </div>
          </div>
        </div>

        {error && <div className="error-message">{error}</div>}

        <button
          type="submit"
          disabled={!file || isUploading}
          className="btn btn-primary"
        >
          {isUploading ? '// Processing...' : '→ Upload and Process'}
        </button>
      </form>
    </div>
  );
}
