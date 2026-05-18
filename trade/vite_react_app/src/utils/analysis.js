/**
 * Mock analysis engine that simulates multi-timeframe AI logic.
 * 
 * @param {Object} images - Object containing htfImage, ltfImage, and entryImage
 * @returns {Promise}
 */
export const analyzeImage = async (images) => {
  const formData = new FormData();
  
  // Append all provided timeframe images
  Object.entries(images).forEach(([tf, file]) => {
    if (file) {
      formData.append(tf, file);
    }
  });

  // ─── BACKEND URL CONFIG ───────────────────────────────────────────────────────
  const BACKEND_URL = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
      ? ''
      : (window.MMC_BACKEND_URL || 'https://mmc-trade-api.onrender.com'); // Put your Render URL here
  // ──────────────────────────────────────────────────────────────────────────────

  const response = await fetch(BACKEND_URL + '/api/analyze-image', {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.message || 'Analysis failed on server');
  }

  return response.json();
};

export const isValidImageType = (file) => {
  const validTypes = ['image/jpeg', 'image/png', 'image/jpg'];
  return validTypes.includes(file.type);
};

export const isValidFileSize = (file, maxSizeMB = 5) => {
  const maxSizeInBytes = maxSizeMB * 1024 * 1024;
  return file.size <= maxSizeInBytes;
};
