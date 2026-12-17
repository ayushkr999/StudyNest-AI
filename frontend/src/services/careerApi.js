import api from './api';

export const careerApi = {
  async listResumes() {
    const res = await api.get('/career/resumes');
    return res.data;
  },

  async uploadResume(file, title) {
    const formData = new FormData();
    formData.append('file', file);
    if (title && title.trim()) {
      formData.append('title', title.trim());
    }
    const res = await api.post('/career/resumes', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },

  async deleteResume(id) {
    await api.delete(`/career/resumes/${id}`);
    return id;
  },

  async analyzeJobVsResume(payload) {
    const isFormData = payload instanceof FormData;
    const res = await api.post('/career/analyze', payload, {
      headers: isFormData
        ? { 'Content-Type': 'multipart/form-data' }
        : { 'Content-Type': 'application/json' },
    });
    return res.data;
  },

  async getHistory() {
    const res = await api.get('/career/history');
    return res.data;
  },

  async getAnalysisById(id) {
    const res = await api.get(`/career/${id}`);
    return res.data;
  },

  async deleteAnalysis(id) {
    await api.delete(`/career/${id}`);
    return id;
  },
};
