import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// Experiments
export const createExperiment = (data) => api.post('/experiments', data).then(r => r.data);
export const listExperiments = () => api.get('/experiments').then(r => r.data);
export const getExperiment = (id) => api.get(`/experiments/${id}`).then(r => r.data);
export const getProgress = (id) => api.get(`/experiments/${id}/progress`).then(r => r.data);
export const getRounds = (id) => api.get(`/experiments/${id}/rounds`).then(r => r.data);
export const deleteExperiment = (id) => api.delete(`/experiments/${id}`).then(r => r.data);
export const getSummaryStats = () => api.get('/stats/summary').then(r => r.data);

export default api;
