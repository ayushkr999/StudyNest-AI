import React from 'react';
import { Award, Cpu, Layers, Target } from 'lucide-react';
import { Badge } from '../common/Badge';

const CircularScoreRing = ({ score }) => {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  const strokeColor =
    clamped >= 75
      ? '#10b981'
      : clamped >= 50
      ? '#f59e0b'
      : '#ef4444';

  const labelText =
    clamped >= 75 ? 'Strong Match' : clamped >= 50 ? 'Moderate Match' : 'Needs Improvement';

  return (
    <div className="flex items-center gap-4 bg-white/10 backdrop-blur-md px-5 py-3.5 rounded-2xl border border-white/15 shrink-0">
      <div className="relative w-24 h-24 flex items-center justify-center">
        <svg className="w-24 h-24 -rotate-90" viewBox="0 0 104 104" aria-label={`Match score ${clamped}%`}>
          <circle
            cx="52"
            cy="52"
            r={radius}
            fill="none"
            stroke="rgba(255,255,255,0.2)"
            strokeWidth="8"
          />
          <circle
            cx="52"
            cy="52"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xl font-extrabold text-white">{clamped}%</span>
        </div>
      </div>

      <div>
        <div className="flex items-center gap-1.5 text-emerald-200 text-xs font-semibold uppercase tracking-wider">
          <Award className="w-4 h-4 text-amber-300" />
          <span>Overall Match</span>
        </div>
        <p className="text-sm font-bold text-white mt-0.5">{labelText}</p>
        <p className="text-[11px] text-emerald-100/80 mt-0.5">
          Weighted deterministic + semantic score
        </p>
      </div>
    </div>
  );
};

export const MatchScoreBanner = ({ analysis }) => {
  if (!analysis) return null;

  const score = analysis.overallMatchScore ?? 0;
  const breakdown = analysis.scoringBreakdown || {};
  const components = breakdown.components || [];
  const matched = analysis.matchedSkills || [];
  const missingMandatory = analysis.missingSkills?.mandatory || [];
  const partial = analysis.partiallyMatchedSkills || [];

  const semanticComp = components.find((c) => c.key === 'semanticRelevance');
  const deterministicComps = components.filter((c) => c.key !== 'semanticRelevance');
  const detEarned = deterministicComps.reduce((sum, c) => sum + (Number(c.earnedPoints) || 0), 0);
  const detMax = deterministicComps.reduce((sum, c) => sum + (Number(c.maxPoints) || 0), 0);
  const deterministicPct = detMax > 0 ? Math.round((detEarned / detMax) * 100) : null;

  const semanticPct =
    semanticComp && typeof semanticComp.percentage === 'number'
      ? semanticComp.percentage
      : typeof analysis.semanticSimilarity === 'number'
      ? Math.round(analysis.semanticSimilarity * 100)
      : null;

  const similarityMethodLabel =
    breakdown.similarityMethod === 'gemini-embeddings'
      ? 'Gemini Embeddings'
      : breakdown.similarityMethod || 'Lexical Fallback';

  return (
    <div className="rounded-2xl bg-gradient-to-r from-emerald-900 via-emerald-800 to-teal-900 p-6 text-white shadow-md flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
      <div className="space-y-2">
        <div className="flex items-center gap-2 text-emerald-300 text-xs font-semibold uppercase tracking-wider">
          <Target className="w-4 h-4" />
          <span>Resume Match Score</span>
        </div>
        <h2 className="text-2xl font-extrabold tracking-tight">
          {analysis.jobTitle}
          {analysis.companyName ? ` @ ${analysis.companyName}` : ''}
        </h2>
        <p className="text-xs text-emerald-100/85">
          Resume: {analysis.resumeRef?.originalName || 'Uploaded PDF'} • {matched.length} Matched •{' '}
          {missingMandatory.length} Missing Mandatory • {partial.length} Partial
        </p>

        {/* Deterministic vs Semantic Score Summary */}
        <div className="pt-2 flex flex-wrap gap-3">
          {deterministicPct !== null && (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/10 border border-white/15 text-xs">
              <Layers className="w-3.5 h-3.5 text-emerald-300" />
              <span className="text-emerald-100">Deterministic Match:</span>
              <span className="font-bold text-white">
                {deterministicPct}% ({detEarned.toFixed(1)}/{detMax} pts)
              </span>
            </div>
          )}
          {semanticPct !== null && (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/10 border border-white/15 text-xs">
              <Cpu className="w-3.5 h-3.5 text-sky-300" />
              <span className="text-emerald-100">Semantic Match ({similarityMethodLabel}):</span>
              <span className="font-bold text-white">
                {semanticPct}%
                {typeof analysis.semanticSimilarity === 'number'
                  ? ` (cosine ${analysis.semanticSimilarity.toFixed(2)})`
                  : ''}
              </span>
            </div>
          )}
        </div>
      </div>

      <CircularScoreRing score={score} />
    </div>
  );
};

export const MatchScoreOverview = ({ analysis, includeBanner = true }) => {
  if (!analysis) return null;

  const breakdown = analysis.scoringBreakdown || {};
  const components = breakdown.components || [];
  const similarityMethodLabel =
    breakdown.similarityMethod === 'gemini-embeddings'
      ? 'Gemini Embeddings'
      : breakdown.similarityMethod || 'Lexical Fallback';

  return (
    <div className="space-y-6">
      {includeBanner && <MatchScoreBanner analysis={analysis} />}

      {/* Detailed Scoring Breakdown */}
      <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-neutral-900 dark:text-neutral-100">
            Skill Gap &amp; Detailed Scoring Breakdown
          </h3>
          <Badge variant="info" size="xs">
            Method: {breakdown.method || 'deterministic-plus-semantic'} ({similarityMethodLabel})
          </Badge>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {components.map((comp) => (
            <div
              key={comp.key}
              className="p-4 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-200 dark:border-neutral-700 space-y-2"
            >
              <div className="flex items-center justify-between text-xs gap-2">
                <span className="font-bold text-neutral-800 dark:text-neutral-200">
                  {comp.label}
                </span>
                <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400 shrink-0">
                  {comp.earnedPoints}/{comp.maxPoints} pts ({comp.percentage}%)
                </span>
              </div>
              <div className="w-full h-2 rounded-full bg-neutral-200 dark:bg-neutral-700 overflow-hidden">
                <div
                  className="h-full bg-emerald-600 rounded-full transition-all duration-500"
                  style={{ width: `${Math.max(0, Math.min(100, comp.percentage || 0))}%` }}
                />
              </div>
              <p className="text-[11px] text-neutral-500 dark:text-neutral-400">{comp.details}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
