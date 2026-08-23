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
      if (audioUrlRef.current) {
        URL.revokeObjectURL(audioUrlRef.current);
      }
    };
  }, []);

  const handleFileChange = (e) => {
    setError(null);
    if (e.target.files && e.target.files.length > 0) {
      setFile(e.target.files[0]);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a file to upload.");
      return;
    }

    // Client side validation
    const validTypes = ['.mp3', '.wav', '.m4a'];
    const filename = file.name.toLowerCase();
    const isValid = validTypes.some(ext => filename.endsWith(ext));
    if (!isValid) {
       setError("Please upload a supported audio file (mp3, wav, m4a).");
       return;
    }

    setIsUploading(true);
    setError(null);

    // Get exact audio duration before uploading
    const audioUrl = URL.createObjectURL(file);
    audioUrlRef.current = audioUrl;
    const audio = new Audio(audioUrl);
    
    audio.onloadedmetadata = async () => {
      URL.revokeObjectURL(audioUrl);
      audioUrlRef.current = null;
      const duration = audio.duration;
      onUploadStart({ quality, duration });

      try {
        const response = await uploadMeeting(file, quality);
        onUploadSuccess(response.meeting_id);
      } catch (err) {
        setError(err.message || "Failed to upload file. Please try again.");
        onUploadError();
      } finally {
        setIsUploading(false);
      }
    };
    
    // In case loading metadata fails, fallback to uploading immediately
    audio.onerror = async () => {
      URL.revokeObjectURL(audioUrl);
      audioUrlRef.current = null;
      onUploadStart({ quality, duration: 0 }); // Fallback
      try {
        const response = await uploadMeeting(file, quality);
        onUploadSuccess(response.meeting_id);
      } catch (err) {
        setError(err.message || "Failed to upload file. Please try again.");
        onUploadError();
      } finally {
        setIsUploading(false);
      }
    };
  };

  return (
    <div className="card">
      <h2>Upload Meeting</h2>
      <form onSubmit={handleSubmit} className="upload-form">
        <div className="form-group">
          <input
            type="file"
            accept=".mp3,.wav,.m4a"
            onChange={handleFileChange}
            disabled={isUploading}
            className="file-input"
          />
        </div>
        
        <div className="form-group quality-group">
          <label className="quality-label">Processing Quality:</label>
          <div className="radio-options">
            <label>
              <input
                type="radio"
                name="quality"
                value="fast"
                checked={quality === 'fast'}
                onChange={(e) => setQuality(e.target.value)}
                disabled={isUploading}
              />
              Fast
            </label>
            <label>
              <input
                type="radio"
                name="quality"
                value="high"
                checked={quality === 'high'}
                onChange={(e) => setQuality(e.target.value)}
                disabled={isUploading}
              />
              Accurate
            </label>
          </div>
        </div>

        {error && <div className="error-message">{error}</div>}
        <button
          type="submit"
          disabled={!file || isUploading}
          className="btn btn-primary"
        >
          {isUploading ? "Uploading..." : "Upload and Process"}
        </button>
      </form>
    </div>
  );
}
