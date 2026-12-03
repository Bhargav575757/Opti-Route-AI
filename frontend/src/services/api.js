import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Automatically inject Authorization Bearer token if available
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('optiroute_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Handle 401 unauthorized responses gracefully
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Clear token if invalid or expired
      if (localStorage.getItem('optiroute_token')) {
        localStorage.removeItem('optiroute_token');
        localStorage.removeItem('optiroute_user');
      }
    }
    return Promise.reject(error);
  }
);

export default api;
