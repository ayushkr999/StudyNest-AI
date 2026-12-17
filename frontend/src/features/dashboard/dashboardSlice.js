import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../../services/api';
import { analyzeCareer, deleteCareerAnalysis } from '../career/careerSlice';

export const fetchDashboardData = createAsyncThunk(
  'dashboard/fetchDashboardData',
  async (_, { rejectWithValue }) => {
    try {
      const res = await api.get('/dashboard');
      return res.data;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

const dashboardSlice = createSlice({
  name: 'dashboard',
  initialState: {
    data: null,
    loading: false,
    error: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchDashboardData.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchDashboardData.fulfilled, (state, action) => {
        state.loading = false;
        state.data = action.payload;
      })
      .addCase(fetchDashboardData.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(analyzeCareer.fulfilled, (state, action) => {
        if (state.data?.metrics && action.payload) {
          state.data.metrics.latestResumeMatchScore = action.payload.overallMatchScore;
          state.data.metrics.latestResumeJobTitle = action.payload.jobTitle;
          state.data.metrics.totalCareerAnalyses =
            (state.data.metrics.totalCareerAnalyses || 0) + 1;
          state.data.latestCareerAnalysis = action.payload;
        }
      })
      .addCase(deleteCareerAnalysis.fulfilled, (state, action) => {
        if (
          state.data?.latestCareerAnalysis?._id &&
          state.data.latestCareerAnalysis._id === action.payload
        ) {
          state.data.latestCareerAnalysis = null;
          if (state.data.metrics) {
            state.data.metrics.latestResumeMatchScore = null;
            state.data.metrics.latestResumeJobTitle = null;
          }
        }
      });
  },
});

export default dashboardSlice.reducer;
