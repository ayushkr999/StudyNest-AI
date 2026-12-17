import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { careerApi } from '../../services/careerApi';

export const fetchResumes = createAsyncThunk(
  'career/fetchResumes',
  async (_, { rejectWithValue }) => {
    try {
      return await careerApi.listResumes();
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const uploadResume = createAsyncThunk(
  'career/uploadResume',
  async ({ file, title }, { rejectWithValue }) => {
    try {
      return await careerApi.uploadResume(file, title);
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const deleteResume = createAsyncThunk(
  'career/deleteResume',
  async (id, { rejectWithValue }) => {
    try {
      return await careerApi.deleteResume(id);
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const analyzeCareer = createAsyncThunk(
  'career/analyzeCareer',
  async (payload, { rejectWithValue }) => {
    try {
      return await careerApi.analyzeJobVsResume(payload);
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const fetchCareerHistory = createAsyncThunk(
  'career/fetchCareerHistory',
  async (_, { rejectWithValue }) => {
    try {
      return await careerApi.getHistory();
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const fetchCareerAnalysisById = createAsyncThunk(
  'career/fetchCareerAnalysisById',
  async (id, { rejectWithValue }) => {
    try {
      return await careerApi.getAnalysisById(id);
    } catch (err) {
      return rejectWithValue(err.message);
    }
  }
);

export const deleteCareerAnalysis = createAsyncThunk(
  'career/deleteCareerAnalysis',
  async (id, { rejectWithValue }) => {
    try {
      return await careerApi.deleteAnalysis(id);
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
    loadingResumes: false,
    uploadingResume: false,
    deletingResumeId: null,
    analyzing: false,
    loadingHistory: false,
    loadingDetail: false,
    deletingAnalysisId: null,
    error: null,
  },
  reducers: {
    clearCurrentAnalysis: (state) => {
      state.currentAnalysis = null;
    },
    clearCareerError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchResumes.pending, (state) => {
        state.loadingResumes = true;
      })
      .addCase(fetchResumes.fulfilled, (state, action) => {
        state.loadingResumes = false;
        state.resumes = action.payload || [];
      })
      .addCase(fetchResumes.rejected, (state, action) => {
        state.loadingResumes = false;
        state.error = action.payload;
      })
      .addCase(uploadResume.pending, (state) => {
        state.uploadingResume = true;
        state.error = null;
      })
      .addCase(uploadResume.fulfilled, (state, action) => {
        state.uploadingResume = false;
        if (action.payload) {
          state.resumes = [
            action.payload,
            ...state.resumes.filter((r) => r._id !== action.payload._id),
          ];
        }
      })
      .addCase(uploadResume.rejected, (state, action) => {
        state.uploadingResume = false;
        state.error = action.payload;
      })
      .addCase(deleteResume.pending, (state, action) => {
        state.deletingResumeId = action.meta.arg;
      })
      .addCase(deleteResume.fulfilled, (state, action) => {
        state.deletingResumeId = null;
        state.resumes = state.resumes.filter((r) => r._id !== action.payload);
      })
      .addCase(deleteResume.rejected, (state, action) => {
        state.deletingResumeId = null;
        state.error = action.payload;
      })
      .addCase(analyzeCareer.pending, (state) => {
        state.analyzing = true;
        state.error = null;
      })
      .addCase(analyzeCareer.fulfilled, (state, action) => {
        state.analyzing = false;
        state.currentAnalysis = action.payload;
        if (action.payload) {
          state.history = [
            action.payload,
            ...state.history.filter((h) => h._id !== action.payload._id),
          ];
        }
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
        state.history = action.payload || [];
      })
      .addCase(fetchCareerHistory.rejected, (state, action) => {
        state.loadingHistory = false;
        state.error = action.payload;
      })
      .addCase(fetchCareerAnalysisById.pending, (state) => {
        state.loadingDetail = true;
        state.error = null;
      })
      .addCase(fetchCareerAnalysisById.fulfilled, (state, action) => {
        state.loadingDetail = false;
        state.currentAnalysis = action.payload;
      })
      .addCase(fetchCareerAnalysisById.rejected, (state, action) => {
        state.loadingDetail = false;
        state.error = action.payload;
      })
      .addCase(deleteCareerAnalysis.pending, (state, action) => {
        state.deletingAnalysisId = action.meta.arg;
      })
      .addCase(deleteCareerAnalysis.fulfilled, (state, action) => {
        state.deletingAnalysisId = null;
        state.history = state.history.filter((a) => a._id !== action.payload);
        if (state.currentAnalysis?._id === action.payload) {
          state.currentAnalysis = null;
        }
      })
      .addCase(deleteCareerAnalysis.rejected, (state, action) => {
        state.deletingAnalysisId = null;
        state.error = action.payload;
      });
  },
});

export const { clearCurrentAnalysis, clearCareerError } = careerSlice.actions;
export default careerSlice.reducer;
