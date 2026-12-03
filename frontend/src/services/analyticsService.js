import api from './api';

export const analyticsService = {
  getOverview: async (startDate = '', endDate = '') => {
    const params = new URLSearchParams();
    if (startDate) params.set('start_date', startDate);
    if (endDate) params.set('end_date', endDate);
    const qs = params.toString();
    const response = await api.get(`/analytics/overview${qs ? `?${qs}` : ''}`);
    return response.data;
  },
  getRecentRequests: async (limit = 20) => {
    const response = await api.get(`/analytics/recent-requests?limit=${limit}`);
    return response.data;
  }
};
