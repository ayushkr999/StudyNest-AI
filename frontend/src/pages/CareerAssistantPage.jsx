import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  analyzeCareer,
  deleteCareerAnalysis,
  fetchCareerAnalysisById,
  fetchCareerHistory,
  fetchResumes,
} from '../features/career/careerSlice';
import { addToast } from '../features/ui/uiSlice';
import { Button } from '../components/common/Button';
import { Input } from '../components/common/Input';
import { Badge } from '../components/common/Badge';
import {
  AlertTriangle,
  Award,
  Briefcase,
  CheckCircle2,
  FileCheck2,
  FileText,
  History,
  Lightbulb,
  Sparkles,
  Target,
  Trash2,
  UploadCloud,
  XCircle,
} from 'lucide-react';

export const CareerAssistantPage = () => {
  const dispatch = useDispatch();
  const { resumes, history, currentAnalysis, analyzing, loadingHistory } = useSelector(
    (state) => state.career
  );

  const [jobTitle, setJobTitle] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [resumeMode, setResumeMode] = useState('upload'); // 'upload' | 'existing'
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);

  useEffect(() => {
    dispatch(fetchResumes());
    dispatch(fetchCareerHistory());
  }, [dispatch]);

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
      dispatch(addToast({ message: 'Please upload a PDF resume file.', type: 'error' }));
      return;
    }
    setSelectedFile(file);
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!jobTitle.trim() || jobDescription.trim().length < 30) {
      dispatch(
        addToast({
          message: 'Enter a job title and paste a complete job description (30+ chars).',
          type: 'error',
        })
      );
      return;
    }

    if (resumeMode === 'upload' && !selectedFile) {
      dispatch(addToast({ message: 'Please select a PDF resume to upload.', type: 'error' }));
      return;
    }

    if (resumeMode === 'existing' && !selectedResumeId) {
      dispatch(addToast({ message: 'Please select an existing uploaded resume.', type: 'error' }));
      return;
    }

    let payload;
    if (resumeMode === 'upload') {
      const formData = new FormData();
      formData.append('jobTitle', jobTitle.trim());
      formData.append('companyName', companyName.trim());
      formData.append('jobDescription', jobDescription.trim());
      formData.append('file', selectedFile);
      payload = formData;
    } else {
      payload = {
        jobTitle: jobTitle.trim(),
        companyName: companyName.trim(),
        jobDescription: jobDescription.trim(),
        resumeId: selectedResumeId,
      };
    }

    const res = await dispatch(analyzeCareer(payload));
    if (!res.error) {
      dispatch(addToast({ message: 'Resume vs Job Description analysis complete!', type: 'success' }));
      dispatch(fetchResumes());
    } else {
      dispatch(addToast({ message: res.payload || 'Analysis failed.', type: 'error' }));
    }
  };

  const handleDeleteHistory = async (e, id) => {
    e.stopPropagation();
    await dispatch(deleteCareerAnalysis(id));
    dispatch(addToast({ message: 'Analysis removed from history.', type: 'info' }));
  };

  const score = currentAnalysis?.overallMatchScore ?? 0;
  const breakdown = currentAnalysis?.scoringBreakdown?.components || [];
  const matched = currentAnalysis?.matchedSkills || [];
  const missingMandatory = currentAnalysis?.missingSkills?.mandatory || [];
  const missingPreferred = currentAnalysis?.missingSkills?.preferred || [];
  const partial = currentAnalysis?.partiallyMatchedSkills || [];
  const missingKeywords = currentAnalysis?.missingKeywords || [];
  const suggestions = currentAnalysis?.improvementSuggestions || {};
  const verifiedProfile = currentAnalysis?.extractedResumeProfile || {};

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
          <Briefcase className="w-6 h-6 text-emerald-600 dark:text-emerald-400" />
          <span>AI Career Assistant — JD vs Resume Analysis</span>
        </h1>
        <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">
          Compare your PDF resume against any job description with skill alias normalization, deterministic + semantic scoring, and grounded Groq coaching.
        </p>
      </div>

      {/* Input Form & History Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Input Card */}
        <form
          onSubmit={handleAnalyze}
          className="lg:col-span-2 p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-4"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Target Job Title"
              placeholder="e.g. Full-Stack Backend Engineer"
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

          {/* Resume Selection Mode */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="block text-xs font-semibold uppercase tracking-wider text-neutral-600 dark:text-neutral-400">
                Resume Source (PDF)
              </label>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setResumeMode('upload')}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                    resumeMode === 'upload'
                      ? 'bg-emerald-800 text-white'
                      : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-300'
                  }`}
                >
                  Upload New PDF
                </button>
                {resumes.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setResumeMode('existing')}
                    className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                      resumeMode === 'existing'
                        ? 'bg-emerald-800 text-white'
                        : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-300'
                    }`}
                  >
                    Use Saved Resume ({resumes.length})
                  </button>
                )}
              </div>
            </div>

            {resumeMode === 'upload' ? (
              <label className="flex items-center justify-between px-4 py-3 border-2 border-dashed border-neutral-300 dark:border-neutral-700 rounded-xl cursor-pointer hover:border-emerald-500 transition-colors">
                <div className="flex items-center gap-3">
                  <UploadCloud className="w-5 h-5 text-emerald-600" />
                  <span className="text-xs text-neutral-600 dark:text-neutral-300">
                    {selectedFile ? selectedFile.name : 'Click to select PDF resume (Max 30MB)'}
                  </span>
                </div>
                {selectedFile && <FileCheck2 className="w-4 h-4 text-emerald-500" />}
                <input
                  type="file"
                  accept=".pdf,application/pdf"
                  onChange={handleFileChange}
                  className="sr-only"
                />
              </label>
            ) : (
              <select
                value={selectedResumeId}
                onChange={(e) => setSelectedResumeId(e.target.value)}
                className="w-full rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-900 text-sm px-3 py-2 text-neutral-900 dark:text-neutral-100 focus:outline-none"
              >
                <option value="">Select a previously uploaded resume...</option>
                {resumes.map((r) => (
                  <option key={r._id} value={r._id}>
                    {r.title} ({r.originalName})
                  </option>
                ))}
              </select>
            )}
          </div>

          {/* Job Description */}
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-neutral-600 dark:text-neutral-400 mb-1.5">
              Complete Job Description
            </label>
            <textarea
              rows={7}
              required
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste required skills, preferred qualifications, responsibilities, and keywords..."
              className="w-full rounded-xl border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-900 text-sm p-3 text-neutral-900 dark:text-neutral-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>

          <Button type="submit" variant="accent" isLoading={analyzing} icon={Sparkles}>
            Analyze Resume vs Job Description
          </Button>
        </form>

        {/* Analysis History Card */}
        <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm flex flex-col max-h-[540px]">
          <h3 className="text-sm font-bold text-neutral-900 dark:text-neutral-100 mb-3 flex items-center gap-2">
            <History className="w-4 h-4 text-emerald-600" />
            <span>Recent Analyses ({history.length})</span>
          </h3>

          <div className="flex-1 overflow-y-auto space-y-2.5">
            {loadingHistory ? (
              <p className="text-xs text-neutral-400">Loading history...</p>
            ) : history.length > 0 ? (
              history.map((item) => (
                <div
                  key={item._id}
                  onClick={() => dispatch(fetchCareerAnalysisById(item._id))}
                  className={`p-3 rounded-xl border cursor-pointer transition-all flex items-center justify-between gap-2 ${
                    currentAnalysis?._id === item._id
                      ? 'border-emerald-500 bg-emerald-50/50 dark:bg-emerald-950/30'
                      : 'border-neutral-200 dark:border-neutral-800 hover:border-emerald-400'
                  }`}
                >
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-neutral-900 dark:text-neutral-100 truncate">
                      {item.jobTitle}
                    </p>
                    <p className="text-[11px] text-neutral-400 truncate">
                      {item.companyName || item.resumeRef?.originalName || 'Analysis'}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <Badge
                      variant={
                        item.overallMatchScore >= 75
                          ? 'success'
                          : item.overallMatchScore >= 50
                          ? 'warning'
                          : 'danger'
                      }
                      size="xs"
                    >
                      {item.overallMatchScore}%
                    </Badge>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteHistory(e, item._id)}
                      className="p-1 text-neutral-400 hover:text-red-500"
                      title="Delete Analysis"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))
            ) : (
              <p className="text-xs text-neutral-400 py-8 text-center">
                Run your first JD vs Resume analysis to view match insights and history here.
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Analysis Dashboard Output */}
      {currentAnalysis && (
        <div className="space-y-6">
          {/* Score Overview Banner */}
          <div className="rounded-2xl bg-gradient-to-r from-emerald-900 via-emerald-800 to-teal-900 p-6 text-white shadow-md flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-emerald-300 text-xs font-semibold uppercase tracking-wider">
                <Target className="w-4 h-4" />
                <span>Career Match Report</span>
              </div>
              <h2 className="text-2xl font-extrabold mt-1">
                {currentAnalysis.jobTitle}
                {currentAnalysis.companyName ? ` @ ${currentAnalysis.companyName}` : ''}
              </h2>
              <p className="text-xs text-emerald-100/80 mt-1">
                Resume: {currentAnalysis.resumeRef?.originalName} • {matched.length} Matched •{' '}
                {missingMandatory.length} Missing Mandatory • {partial.length} Partial
              </p>
            </div>

            <div className="flex items-center gap-4 bg-white/10 backdrop-blur-md px-5 py-3 rounded-2xl">
              <Award className="w-8 h-8 text-amber-300" />
              <div>
                <div className="text-3xl font-black">{score}%</div>
                <div className="text-[11px] uppercase tracking-wider text-emerald-200">
                  Overall Match Score
                </div>
              </div>
            </div>
          </div>

          {/* Scoring Breakdown */}
          <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-neutral-900 dark:text-neutral-100">
              Scoring Breakdown ({currentAnalysis.scoringBreakdown?.similarityMethod || 'deterministic'})
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {breakdown.map((comp) => (
                <div
                  key={comp.key}
                  className="p-4 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-200 dark:border-neutral-700 space-y-2"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-neutral-800 dark:text-neutral-200">
                      {comp.label}
                    </span>
                    <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">
                      {comp.earnedPoints}/{comp.maxPoints} pts
                    </span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-neutral-200 dark:bg-neutral-700 overflow-hidden">
                    <div
                      className="h-full bg-emerald-600 rounded-full"
                      style={{ width: `${Math.min(100, comp.percentage)}%` }}
                    />
                  </div>
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400">{comp.details}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Skills Comparison Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Matched Skills */}
            <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-3">
              <h3 className="text-sm font-bold text-emerald-700 dark:text-emerald-400 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4" />
                <span>Matched Skills ({matched.length})</span>
              </h3>
              <div className="space-y-2 max-h-80 overflow-y-auto">
                {matched.length > 0 ? (
                  matched.map((m, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-900 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-neutral-900 dark:text-neutral-100">
                          {m.skill}
                        </span>
                        <Badge variant={m.importance === 'mandatory' ? 'success' : 'info'} size="xs">
                          {m.importance}
                        </Badge>
                      </div>
                      <p className="text-[11px] text-neutral-500">Category: {m.category}</p>
                      {m.evidence && (
                        <p className="text-[11px] text-neutral-600 dark:text-neutral-300 italic">
                          Evidence: "{m.evidence}"
                        </p>
                      )}
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-neutral-400">No direct skill matches detected.</p>
                )}
              </div>
            </div>

            {/* Missing Skills (Mandatory vs Preferred) */}
            <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-4">
              <h3 className="text-sm font-bold text-red-600 dark:text-red-400 flex items-center gap-2">
                <XCircle className="w-4 h-4" />
                <span>Missing Skills ({missingMandatory.length + missingPreferred.length})</span>
              </h3>

              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-neutral-500 mb-2">
                  Mandatory ({missingMandatory.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {missingMandatory.length > 0 ? (
                    missingMandatory.map((s, i) => (
                      <Badge key={i} variant="danger" size="sm">
                        {s.name}
                      </Badge>
                    ))
                  ) : (
                    <span className="text-xs text-emerald-600">All mandatory skills covered!</span>
                  )}
                </div>
              </div>

              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-neutral-500 mb-2">
                  Preferred ({missingPreferred.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {missingPreferred.length > 0 ? (
                    missingPreferred.map((s, i) => (
                      <Badge key={i} variant="warning" size="sm">
                        {s.name}
                      </Badge>
                    ))
                  ) : (
                    <span className="text-xs text-neutral-400">None missing</span>
                  )}
                </div>
              </div>

              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-neutral-500 mb-2">
                  Missing Keywords ({missingKeywords.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {missingKeywords.map((kw, i) => (
                    <Badge key={i} variant="default" size="xs">
                      {kw}
                    </Badge>
                  ))}
                </div>
              </div>
            </div>

            {/* Partially Matched Skills */}
            <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-3">
              <h3 className="text-sm font-bold text-amber-600 dark:text-amber-400 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4" />
                <span>Partially Matched Skills ({partial.length})</span>
              </h3>
              <div className="space-y-2 max-h-80 overflow-y-auto">
                {partial.length > 0 ? (
                  partial.map((p, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl bg-amber-50/50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-neutral-900 dark:text-neutral-100">
                          {p.skill}
                        </span>
                        <Badge variant="warning" size="xs">
                          {p.importance}
                        </Badge>
                      </div>
                      <p className="text-[11px] text-neutral-600 dark:text-neutral-300">{p.reason}</p>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-neutral-400">No partial skill gaps detected.</p>
                )}
              </div>
            </div>
          </div>

          {/* Improvement Suggestions vs Verified Resume Information */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* AI Improvement Suggestions */}
            <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
                  <Lightbulb className="w-4 h-4 text-emerald-600" />
                  <span>AI Resume Improvement Suggestions</span>
                </h3>
                <Badge variant="info" size="xs">
                  Advisory (Non-Fabricated)
                </Badge>
              </div>

              {suggestions.recommendedSkillsToLearn?.length > 0 && (
                <div>
                  <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300 mb-1.5">
                    Recommended Learning Areas
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {suggestions.recommendedSkillsToLearn.map((skill, i) => (
                      <Badge key={i} variant="primary" size="xs">
                        {skill}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}

              {suggestions.bulletPointImprovements?.length > 0 && (
                <div className="space-y-2">
                  <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300">
                    Bullet-Point & Experience Refinements
                  </p>
                  {suggestions.bulletPointImprovements.map((b, i) => (
                    <div
                      key={i}
                      className="p-3 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-200 dark:border-neutral-700 text-xs space-y-1"
                    >
                      <span className="font-bold text-emerald-700 dark:text-emerald-400">
                        {b.targetSection || 'Resume Section'}
                      </span>
                      <p className="text-neutral-800 dark:text-neutral-200">{b.suggestedRewrite}</p>
                      {b.rationale && <p className="text-[11px] text-neutral-400">{b.rationale}</p>}
                    </div>
                  ))}
                </div>
              )}

              {suggestions.professionalSummaryImprovements?.length > 0 && (
                <div>
                  <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300 mb-1">
                    Professional Summary Recommendations
                  </p>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-neutral-600 dark:text-neutral-300">
                    {suggestions.professionalSummaryImprovements.map((item, i) => (
                      <li key={i}>{item}</li>
                    ))}
                  </ul>
                </div>
              )}

              {suggestions.weakAreas?.length > 0 && (
                <div>
                  <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300 mb-1">
                    Detected Resume Gaps
                  </p>
                  <ul className="list-disc pl-4 space-y-1 text-xs text-neutral-600 dark:text-neutral-300">
                    {suggestions.weakAreas.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            {/* Verified Extracted Resume Facts */}
            <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-emerald-600" />
                  <span>Verified Resume Profile</span>
                </h3>
                <Badge variant="success" size="xs">
                  Extracted From PDF
                </Badge>
              </div>

              <div className="space-y-3 text-xs">
                <div>
                  <p className="font-bold text-neutral-700 dark:text-neutral-300 mb-1">
                    Normalized Resume Skills ({currentAnalysis.extractedResumeSkills?.length || 0})
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {(currentAnalysis.extractedResumeSkills || []).map((sk, i) => (
                      <Badge key={i} variant="default" size="xs">
                        {sk.name}
                      </Badge>
                    ))}
                  </div>
                </div>

                {verifiedProfile.projects?.length > 0 && (
                  <div>
                    <p className="font-bold text-neutral-700 dark:text-neutral-300 mb-1">
                      Verified Projects
                    </p>
                    <ul className="list-disc pl-4 space-y-1 text-neutral-600 dark:text-neutral-300">
                      {verifiedProfile.projects.slice(0, 5).map((p, i) => (
                        <li key={i}>{p}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {verifiedProfile.workExperience?.length > 0 && (
                  <div>
                    <p className="font-bold text-neutral-700 dark:text-neutral-300 mb-1">
                      Verified Work Experience
                    </p>
                    <ul className="list-disc pl-4 space-y-1 text-neutral-600 dark:text-neutral-300">
                      {verifiedProfile.workExperience.slice(0, 5).map((w, i) => (
                        <li key={i}>{w}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {verifiedProfile.education?.length > 0 && (
                  <div>
                    <p className="font-bold text-neutral-700 dark:text-neutral-300 mb-1">
                      Verified Education
                    </p>
                    <ul className="list-disc pl-4 space-y-1 text-neutral-600 dark:text-neutral-300">
                      {verifiedProfile.education.slice(0, 4).map((ed, i) => (
                        <li key={i}>{ed}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
