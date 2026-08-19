import React, { useState } from 'react';
import { uploadMeeting } from '../api';

export default function UploadForm({ onUploadStart, onUploadSuccess, onUploadError }) {
  const [file, setFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState(null);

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
    onUploadStart();

    try {
      const response = await uploadMeeting(file);
      onUploadSuccess(response.meeting_id);
    } catch (err) {
      setError(err.message || "Failed to upload file. Please try again.");
      onUploadError();
    } finally {
      setIsUploading(false);
    }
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
