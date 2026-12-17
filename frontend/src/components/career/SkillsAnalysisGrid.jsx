import React from 'react';
import { Badge } from '../common/Badge';
import { AlertTriangle, CheckCircle2, Tag, XCircle } from 'lucide-react';

export const SkillsAnalysisGrid = ({ analysis }) => {
  if (!analysis) return null;

  const matched = analysis.matchedSkills || [];
  const missingMandatory = analysis.missingSkills?.mandatory || [];
  const missingPreferred = analysis.missingSkills?.preferred || [];
  const partial = analysis.partiallyMatchedSkills || [];
  const missingKeywords = analysis.missingKeywords || [];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* 1. Matched Skills (Green) */}
        <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-3">
          <h3 className="text-sm font-bold text-emerald-700 dark:text-emerald-400 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" />
            <span>Matched Skills ({matched.length})</span>
          </h3>
          <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
            {matched.length > 0 ? (
              matched.map((m, idx) => (
                <div
                  key={`${m.skill}-${idx}`}
                  className="p-3 rounded-xl bg-emerald-50/60 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-900 text-xs space-y-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-emerald-500 shrink-0" />
                      {m.skill}
                    </span>
                    <Badge variant={m.importance === 'mandatory' ? 'success' : 'info'} size="xs">
                      {m.importance}
                    </Badge>
                  </div>
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400">
                    Category: {m.category}
                  </p>
                  {m.evidence && (
                    <p className="text-[11px] text-neutral-600 dark:text-neutral-300 italic">
                      Evidence: &ldquo;{m.evidence}&rdquo;
                    </p>
                  )}
                </div>
              ))
            ) : (
              <p className="text-xs text-neutral-400 py-4">
                No direct skill matches detected.
              </p>
            )}
          </div>
        </div>

        {/* 2. Missing Skills (Red) */}
        <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-4">
          <h3 className="text-sm font-bold text-red-600 dark:text-red-400 flex items-center gap-2">
            <XCircle className="w-4 h-4" />
            <span>Missing Skills ({missingMandatory.length + missingPreferred.length})</span>
          </h3>

          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-neutral-500 dark:text-neutral-400 mb-2">
              Mandatory Requirements ({missingMandatory.length})
            </p>
            <div className="flex flex-wrap gap-1.5">
              {missingMandatory.length > 0 ? (
                missingMandatory.map((s, i) => (
                  <Badge key={`${s.name}-${i}`} variant="danger" size="sm">
                    {s.name}
                  </Badge>
                ))
              ) : (
                <span className="text-xs text-emerald-600 dark:text-emerald-400">
                  All detected mandatory skills are covered!
                </span>
              )}
            </div>
          </div>

          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-neutral-500 dark:text-neutral-400 mb-2">
              Preferred Qualifications ({missingPreferred.length})
            </p>
            <div className="flex flex-wrap gap-1.5">
              {missingPreferred.length > 0 ? (
                missingPreferred.map((s, i) => (
                  <Badge key={`${s.name}-${i}`} variant="danger" size="sm" className="opacity-85">
                    {s.name}
                  </Badge>
                ))
              ) : (
                <span className="text-xs text-neutral-400">No missing preferred skills</span>
              )}
            </div>
          </div>
        </div>

        {/* 3. Partially Matched Skills (Yellow/Amber) */}
        <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-3">
          <h3 className="text-sm font-bold text-amber-600 dark:text-amber-400 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4" />
            <span>Partially Matched Skills ({partial.length})</span>
          </h3>
          <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
            {partial.length > 0 ? (
              partial.map((p, idx) => (
                <div
                  key={`${p.skill}-${idx}`}
                  className="p-3 rounded-xl bg-amber-50/60 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900 text-xs space-y-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-amber-500 shrink-0" />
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
              <p className="text-xs text-neutral-400 py-4">No partial skill gaps detected.</p>
            )}
          </div>
        </div>
      </div>

      {/* Missing Keyword Suggestions */}
      <div className="p-5 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs font-bold text-neutral-800 dark:text-neutral-200 shrink-0">
          <Tag className="w-4 h-4 text-emerald-600" />
          <span>Missing Job Keywords ({missingKeywords.length})</span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {missingKeywords.length > 0 ? (
            missingKeywords.map((kw, i) => (
              <Badge key={`${kw}-${i}`} variant="default" size="xs">
                {kw}
              </Badge>
            ))
          ) : (
            <span className="text-xs text-emerald-600 dark:text-emerald-400">
              All extracted job keywords appear in your resume!
            </span>
          )}
        </div>
      </div>
    </div>
  );
};
