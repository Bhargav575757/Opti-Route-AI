import api from './api';

export const usageService = {
  getSummary: async (params = {}) => {
    const response = await api.get('/usage/summary', { params });
    return response.data;
  },
  getLimits: async () => {
    const response = await api.get('/usage/limits');
    return response.data;
  },
  updateLimits: async (data) => {
    const response = await api.put('/usage/limits', data);
    return response.data;
  },
  getHistory: async (params = {}) => {
    const response = await api.get('/usage/history', { params });
    return response.data;
  },
};
