export const isValidImageType = (file) => {
  const validTypes = ['image/jpeg', 'image/png', 'image/jpg'];
  return validTypes.includes(file.type);
};

export const formatPercentage = (value) => {
  return `${value}%`;
};

export const getBackendUrl = () => {
  const savedUrl = localStorage.getItem('backendUrl');
  if (savedUrl) return savedUrl;

  if (window.MMC_BACKEND_URL) return window.MMC_BACKEND_URL;
  
  const hostname = window.location.hostname;
  
  // If running via file:/// protocol, fallback to localhost:5000 directly
  if (window.location.protocol === 'file:' || !hostname) {
    return 'http://localhost:5000';
  }
  
  if (hostname === 'localhost' || hostname === '127.0.0.1') {
    return ''; // Use Vite proxy
  }
  
  return 'https://mmc-trade-api.onrender.com';
};
