/**
 * api.js
 *
 * All fetch() calls to the backend live here and nowhere else.
 *
 * This means:
 *   - URL construction is in one place.
 *   - Error handling conventions are defined once.
 *   - Components never contain raw fetch() calls.
 *
 * Implemented in Phase 7 when routes exist.
 */

const API_BASE = "/api/meetings";

async function handleResponse(response) {
  if (!response.ok) {
    let errorMessage = "API error";
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorMessage;
    } catch (e) {
      errorMessage = response.statusText;
    }
    throw new Error(errorMessage);
  }
  return response.json();
}

/**
 * Upload an audio file and start processing.
 *
 * @param {File} file
 * @param {string} quality
 * @returns {Promise<{meeting_id: number, status: string}>}
 */
export async function uploadMeeting(file, quality) {
  const formData = new FormData();
  formData.append('file', file);
  if (quality) {
    formData.append('quality', quality);
  }

  const response = await fetch(`${API_BASE}/upload`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(response);
}

/**
 * Poll the processing status of a meeting.
 *
 * @param {number} meetingId
 * @returns {Promise<{meeting_id: number, status: string, error_message?: string}>}
 */
export async function getMeetingStatus(meetingId) {
  const response = await fetch(`${API_BASE}/${meetingId}/status`);
  return handleResponse(response);
}

/**
 * Fetch the full meeting result (transcript, summary, verification).
 *
 * @param {number} meetingId
 * @returns {Promise<object>}
 */
export async function getMeeting(meetingId) {
  const response = await fetch(`${API_BASE}/${meetingId}`);
  return handleResponse(response);
}

/**
 * Fetch the meeting history list.
 *
 * @returns {Promise<Array<{meeting_id: number, filename: string, created_at: string, status: string}>>}
 */
export async function getMeetings() {
  const response = await fetch(API_BASE);
  return handleResponse(response);
}
