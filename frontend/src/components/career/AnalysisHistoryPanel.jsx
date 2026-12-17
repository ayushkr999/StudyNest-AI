import React from 'react';
import { Badge } from '../common/Badge';
import { Skeleton } from '../common/Skeleton';
import { Calendar, History, Loader2, Trash2 } from 'lucide-react';

export const AnalysisHistoryPanel = ({
  history = [],
  currentAnalysisId,
  loadingHistory = false,
  loadingDetail = false,
  deletingAnalysisId = null,
  onSelectAnalysis,
  onDeleteAnalysis,
}) => {
  return (
    <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm flex flex-col max-h-[580px]">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
          <History className="w-4 h-4 text-emerald-600" />
          <span>Analysis History ({history.length})</span>
        </h3>
        {loadingDetail && <Loader2 className="w-4 h-4 text-emerald-600 animate-spin" />}
      </div>

      <div className="flex-1 overflow-y-auto space-y-2.5 pr-1">
        {loadingHistory ? (
          <div className="space-y-2.5">
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-16 w-full" />
          </div>
        ) : history.length > 0 ? (
          history.map((item) => {
            const isActive = currentAnalysisId === item._id;
            const isDeleting = deletingAnalysisId === item._id;
            const dateStr = item.analyzedAt || item.createdAt;
            return (
              <div
                key={item._id}
                onClick={() => onSelectAnalysis?.(item._id)}
                className={`p-3 rounded-xl border cursor-pointer transition-all flex items-center justify-between gap-2 ${
                  isActive
                    ? 'border-emerald-500 bg-emerald-50/50 dark:bg-emerald-950/30'
                    : 'border-neutral-200 dark:border-neutral-800 hover:border-emerald-400'
                }`}
              >
                <div className="min-w-0 space-y-0.5">
                  <p className="text-xs font-bold text-neutral-900 dark:text-neutral-100 truncate">
                    {item.jobTitle}
                    {item.companyName ? ` • ${item.companyName}` : ''}
                  </p>
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400 truncate">
                    {item.resumeRef?.originalName || 'Resume Analysis'}
                  </p>
                  {dateStr && (
                    <p className="text-[10px] text-neutral-400 flex items-center gap-1">
                      <Calendar className="w-3 h-3" />
                      <span>{new Date(dateStr).toLocaleDateString()}</span>
                    </p>
                  )}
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
                    disabled={isDeleting}
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteAnalysis?.(item._id);
                    }}
                    className="p-1 text-neutral-400 hover:text-red-500 transition-colors disabled:opacity-50"
                    title="Delete Analysis"
                    aria-label={`Delete analysis for ${item.jobTitle}`}
                  >
                    {isDeleting ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Trash2 className="w-3.5 h-3.5" />
                    )}
                  </button>
                </div>
              </div>
            );
          })
        ) : (
          <div className="py-10 text-center space-y-1.5">
            <p className="text-xs font-semibold text-neutral-600 dark:text-neutral-300">
              No analyses saved yet
            </p>
            <p className="text-[11px] text-neutral-400">
              Run your first resume vs job description match to save insights here.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
