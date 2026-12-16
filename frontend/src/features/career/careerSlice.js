import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../../services/api';

export const fetchResumes = createAsyncThunk('career/fetchResumes', async (_, { rejectWithValue }) => {
  try {
    const res = await api.get('/career/resumes');
    return res.data;
  } catch (err) {
    return rejectWithValue(err.message);
  }
});

export const deleteResume = createAsyncThunk('career/deleteResume', async (id, { rejectWithValue }) => {
  try {
    await api.delete(`/career/resumes/${id}`);
    return id;
  } catch (err) {
    return rejectWithValue(err.message);
  }
});

export const analyzeCareer = createAsyncThunk('career/analyzeCareer', async (payload, { rejectWithValue }) => {
  try {
    const isFormData = payload instanceof FormData;
    const res = await api.post('/career/analyze', payload, {
      headers: isFormData ? { 'Content-Type': 'multipart/form-data' } : { 'Content-Type': 'application/json' },
    });
    return res.data;
  } catch (err) {
    return rejectWithValue(err.message);
  }
});

export const fetchCareerHistory = createAsyncThunk('career/fetchCareerHistory', async (_, { rejectWithValue }) => {
  try {
    const res = await api.get('/career/history');
    return res.data;
  } catch (err) {
    return rejectWithValue(err.message);
  }
});

export const fetchCareerAnalysisById = createAsyncThunk(
  'career/fetchCareerAnalysisById',
  async (id, { rejectWithValue }) => {
    try {
      const res = await api.get(`/career/${id}`);
      return res.data;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const deleteCareerAnalysis = createAsyncThunk(
  'career/deleteCareerAnalysis',
  async (id, { rejectWithValue }) => {
    try {
      await api.delete(`/career/${id}`);
      return id;
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

const careerSlice = createSlice({
  name: 'career',
  initialState: {
    resumes: [],
    history: [],
    currentAnalysis: null,
    analyzing: false,
    loadingHistory: false,
    loadingDetail: false,
    error: null,
  },
  reducers: {
    clearCurrentAnalysis: (state) => {
      state.currentAnalysis = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchResumes.fulfilled, (state, action) => {
        state.resumes = action.payload;
      })
      .addCase(deleteResume.fulfilled, (state, action) => {
        state.resumes = state.resumes.filter((r) => r._id !== action.payload);
      })
      .addCase(analyzeCareer.pending, (state) => {
        state.analyzing = true;
        state.error = null;
      })
      .addCase(analyzeCareer.fulfilled, (state, action) => {
        state.analyzing = false;
        state.currentAnalysis = action.payload;
        state.history.unshift(action.payload);
      })
      .addCase(analyzeCareer.rejected, (state, action) => {
        state.analyzing = false;
        state.error = action.payload;
      })
      .addCase(fetchCareerHistory.pending, (state) => {
        state.loadingHistory = true;
      })
      .addCase(fetchCareerHistory.fulfilled, (state, action) => {
        state.loadingHistory = false;
        state.history = action.payload;
      })
      .addCase(fetchCareerHistory.rejected, (state, action) => {
        state.loadingHistory = false;
        state.error = action.payload;
      })
      .addCase(fetchCareerAnalysisById.pending, (state) => {
        state.loadingDetail = true;
      })
      .addCase(fetchCareerAnalysisById.fulfilled, (state, action) => {
        state.loadingDetail = false;
        state.currentAnalysis = action.payload;
      })
      .addCase(fetchCareerAnalysisById.rejected, (state, action) => {
        state.loadingDetail = false;
        state.error = action.payload;
      })
      .addCase(deleteCareerAnalysis.fulfilled, (state, action) => {
        state.history = state.history.filter((a) => a._id !== action.payload);
        if (state.currentAnalysis?._id === action.payload) {
          state.currentAnalysis = null;
        }
      });
  },
});

export const { clearCurrentAnalysis } = careerSlice.actions;
export default careerSlice.reducer;
