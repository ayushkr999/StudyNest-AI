import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  analyzeCareer,
  clearCareerError,
  deleteCareerAnalysis,
  deleteResume,
  fetchCareerAnalysisById,
  fetchCareerHistory,
  fetchResumes,
  uploadResume,
} from '../features/career/careerSlice';
import { addToast } from '../features/ui/uiSlice';
import { Button } from '../components/common/Button';
import { Input } from '../components/common/Input';
import { EmptyState } from '../components/common/EmptyState';
import { CardSkeleton, Skeleton } from '../components/common/Skeleton';
import { ResumeManager } from '../components/career/ResumeManager';
import { MatchScoreBanner, MatchScoreOverview } from '../components/career/MatchScoreOverview';
import { SkillsAnalysisGrid } from '../components/career/SkillsAnalysisGrid';
import { CareerCoachingPanel } from '../components/career/CareerCoachingPanel';
import { AnalysisHistoryPanel } from '../components/career/AnalysisHistoryPanel';
import { AlertCircle, Briefcase, Sparkles, Upload, X } from 'lucide-react';

export const CareerAssistantPage = () => {
  const dispatch = useDispatch();
  const {
    resumes,
    history,
    currentAnalysis,
    loadingResumes,
    uploadingResume,
    deletingResumeId,
    analyzing,
    loadingHistory,
    loadingDetail,
    deletingAnalysisId,
    error,
  } = useSelector((state) => state.career);

  const [jobTitle, setJobTitle] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [pendingFile, setPendingFile] = useState(null);

  useEffect(() => {
    dispatch(fetchResumes());
    dispatch(fetchCareerHistory());
  }, [dispatch]);

  // Auto-select latest saved resume when list loads and none is chosen
  useEffect(() => {
    if (!selectedResumeId && resumes.length > 0) {
      setSelectedResumeId(resumes[0]._id);
    } else if (selectedResumeId && !resumes.some((r) => r._id === selectedResumeId)) {
      setSelectedResumeId(resumes[0]?._id || '');
    }
  }, [resumes, selectedResumeId]);

  const handleUploadAndSaveResume = async (file) => {
    const res = await dispatch(uploadResume({ file }));
    if (!res.error && res.payload?._id) {
      setSelectedResumeId(res.payload._id);
      setPendingFile(null);
      dispatch(
        addToast({
          message: `Resume "${res.payload.originalName}" parsed and saved!`,
          type: 'success',
        })
      );
    } else {
      dispatch(
        addToast({
          message: res.payload || 'Failed to parse uploaded resume PDF.',
          type: 'error',
        })
      );
    }
  };

  const handleDeleteResume = async (id) => {
    const res = await dispatch(deleteResume(id));
    if (!res.error) {
      if (selectedResumeId === id) {
        setSelectedResumeId('');
      }
      dispatch(addToast({ message: 'Resume removed.', type: 'info' }));
    } else {
      dispatch(addToast({ message: res.payload || 'Failed to remove resume.', type: 'error' }));
    }
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    dispatch(clearCareerError());

    if (!jobTitle.trim() || jobTitle.trim().length < 2) {
      dispatch(
        addToast({
          message: 'Please enter a target job title (at least 2 characters).',
          type: 'error',
        })
      );
      return;
    }

    if (jobDescription.trim().length < 30) {
      dispatch(
        addToast({
          message: 'Please paste a complete job description (at least 30 characters).',
          type: 'error',
        })
      );
      return;
    }

    if (!selectedResumeId && !pendingFile) {
      dispatch(
        addToast({
          message: 'Please upload a PDF resume or select a saved resume first.',
          type: 'error',
        })
      );
      return;
    }

    let payload;
    if (selectedResumeId) {
      payload = {
        jobTitle: jobTitle.trim(),
        companyName: companyName.trim(),
        jobDescription: jobDescription.trim(),
        resumeId: selectedResumeId,
      };
    } else {
      const formData = new FormData();
      formData.append('jobTitle', jobTitle.trim());
      formData.append('companyName', companyName.trim());
      formData.append('jobDescription', jobDescription.trim());
      formData.append('file', pendingFile);
      payload = formData;
    }

    const res = await dispatch(analyzeCareer(payload));
    if (!res.error) {
      dispatch(
        addToast({
          message: 'Resume vs Job Description analysis complete!',
          type: 'success',
        })
      );
      if (pendingFile) {
        setPendingFile(null);
        dispatch(fetchResumes());
      }
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      dispatch(addToast({ message: res.payload || 'Analysis failed.', type: 'error' }));
    }
  };

  const handleJdFileUpload = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    if (!/\.(txt|md)$/i.test(file.name) && !file.type.startsWith('text/')) {
      dispatch(addToast({ message: 'Upload a .txt or .md job description file, or paste text directly.', type: 'error' }));
      return;
    }
    const text = await file.text();
    setJobDescription(text.slice(0, 25000));
    dispatch(addToast({ message: `Loaded job description from ${file.name}.`, type: 'info' }));
  };

  const handleDeleteHistory = async (id) => {
    const res = await dispatch(deleteCareerAnalysis(id));
    if (!res.error) {
      dispatch(addToast({ message: 'Analysis removed from history.', type: 'info' }));
    } else {
      dispatch(addToast({ message: res.payload || 'Failed to delete analysis.', type: 'error' }));
    }
  };

  const jdCharCount = jobDescription.trim().length;

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100 flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600 dark:text-emerald-400 flex items-center justify-center shrink-0">
            <Briefcase className="w-5 h-5" />
          </div>
          <span>AI Career Assistant</span>
        </h1>
        <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1.5">
          Analyze your resume against job descriptions using AI.
        </p>
      </div>

      {/* Prominent Match Score Banner Above the Fold */}
      {!analyzing && !loadingDetail && currentAnalysis && (
        <MatchScoreBanner analysis={currentAnalysis} />
      )}

      {/* API Error Alert */}
      {error && (
        <div className="flex items-center justify-between gap-3 p-4 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-xs text-red-700 dark:text-red-300">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={() => dispatch(clearCareerError())}
            className="p-1 rounded-lg hover:bg-red-100 dark:hover:bg-red-900/40"
            aria-label="Dismiss error"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Main Input & History Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Resume Management + Job Description Input */}
        <form
          onSubmit={handleAnalyze}
          className="lg:col-span-2 p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-5"
        >
          <ResumeManager
            resumes={resumes}
            selectedResumeId={selectedResumeId}
            onSelectResume={(id) => {
              setSelectedResumeId(id);
              setPendingFile(null);
            }}
            pendingFile={pendingFile}
            onSelectPendingFile={(file) => setPendingFile(file)}
            onUploadAndSave={handleUploadAndSaveResume}
            onDeleteResume={handleDeleteResume}
            loadingResumes={loadingResumes}
            uploadingResume={uploadingResume}
            deletingResumeId={deletingResumeId}
            onValidationError={(msg) =>
              dispatch(addToast({ message: msg, type: 'error' }))
            }
          />

          <div className="border-t border-neutral-200 dark:border-neutral-800 pt-4 space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label="Target Job Title"
                placeholder="e.g. Backend Software Engineer"
                required
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
              />
              <Input
                label="Company Name (Optional)"
                placeholder="e.g. Acme Tech"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
              />
            </div>

            <div>
              <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                <label className="block text-xs font-semibold uppercase tracking-wider text-neutral-600 dark:text-neutral-400">
                  Target Job Description
                </label>
                <div className="flex items-center gap-3">
                  <label className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-emerald-600 dark:text-emerald-400 cursor-pointer hover:underline">
                    <Upload className="w-3.5 h-3.5" />
                    <span>Upload JD (.txt/.md)</span>
                    <input
                      type="file"
                      accept=".txt,.md,text/plain"
                      onChange={handleJdFileUpload}
                      className="sr-only"
                    />
                  </label>
                  <span
                    className={`text-[11px] font-medium ${
                      jdCharCount >= 30
                        ? 'text-emerald-600 dark:text-emerald-400'
                        : 'text-neutral-400'
                    }`}
                  >
                    {jdCharCount} / 30+ chars required
                  </span>
                </div>
              </div>
              <textarea
                rows={7}
                required
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                placeholder="Paste the complete job description including required skills, preferred qualifications, responsibilities, and tools..."
                className="w-full rounded-xl border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-900 text-sm p-3 text-neutral-900 dark:text-neutral-100 placeholder-neutral-400 focus:outline-none focus:ring-2 focus:ring-emerald-500 transition-colors"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-[11px] text-neutral-500 dark:text-neutral-400">
                {uploadingResume
                  ? 'Parsing resume PDF before analysis...'
                  : 'All scores and skills come directly from your verified PDF & job description.'}
              </p>
              <Button
                type="submit"
                variant="accent"
                isLoading={analyzing}
                disabled={uploadingResume || (!selectedResumeId && !pendingFile)}
                icon={Sparkles}
              >
                Analyze Resume
              </Button>
            </div>
          </div>
        </form>

        {/* Right: Analysis History */}
        <AnalysisHistoryPanel
          history={history}
          currentAnalysisId={currentAnalysis?._id}
          loadingHistory={loadingHistory}
          loadingDetail={loadingDetail}
          deletingAnalysisId={deletingAnalysisId}
          onSelectAnalysis={(id) => dispatch(fetchCareerAnalysisById(id))}
          onDeleteAnalysis={handleDeleteHistory}
        />
      </div>

      {/* Analysis Results / Loading Skeletons / Empty State */}
      {analyzing || loadingDetail ? (
        <div className="space-y-6" aria-label="Loading analysis results">
          <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 space-y-4">
            <Skeleton className="h-8 w-1/3" />
            <Skeleton className="h-4 w-1/2" />
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
              <Skeleton className="h-20 w-full" />
              <Skeleton className="h-20 w-full" />
              <Skeleton className="h-20 w-full" />
            </div>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <CardSkeleton />
            <CardSkeleton />
            <CardSkeleton />
          </div>
        </div>
      ) : currentAnalysis ? (
        <div className="space-y-6">
          <MatchScoreOverview analysis={currentAnalysis} includeBanner={false} />
          <SkillsAnalysisGrid analysis={currentAnalysis} />
          <CareerCoachingPanel analysis={currentAnalysis} />
        </div>
      ) : (
        <EmptyState
          icon={Briefcase}
          title="No Resume Analysis Selected"
          description="Upload a PDF resume (or select a saved resume), paste a target job description, and click Analyze Resume to inspect your match score, missing skills, and Groq coaching."
        />
      )}
    </div>
  );
};
