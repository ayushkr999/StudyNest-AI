import React, { useRef, useState } from 'react';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { Skeleton } from '../common/Skeleton';
import {
  CheckCircle2,
  FileCheck2,
  FileText,
  Loader2,
  RefreshCw,
  Trash2,
  UploadCloud,
} from 'lucide-react';

const formatBytes = (bytes) => {
  if (!bytes || bytes <= 0) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

export const ResumeManager = ({
  resumes = [],
  selectedResumeId,
  onSelectResume,
  pendingFile,
  onSelectPendingFile,
  onUploadAndSave,
  onDeleteResume,
  loadingResumes = false,
  uploadingResume = false,
  deletingResumeId = null,
  onValidationError,
}) => {
  const fileInputRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);

  const selectedResume = resumes.find((r) => r._id === selectedResumeId) || null;

  const validateAndAcceptFile = async (file) => {
    if (!file) return;
    const isPdf =
      file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf');
    if (!isPdf) {
      onValidationError?.('Only PDF resume files are supported.');
      return;
    }
    if (file.size > 30 * 1024 * 1024) {
      onValidationError?.('Resume PDF must be under 30MB.');
      return;
    }

    onSelectPendingFile?.(file);
    if (onUploadAndSave) {
      await onUploadAndSave(file);
    }
  };

  const handleFileInputChange = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    await validateAndAcceptFile(file);
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    await validateAndAcceptFile(file);
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label className="block text-xs font-semibold uppercase tracking-wider text-neutral-600 dark:text-neutral-400">
          Resume Management (PDF)
        </label>
        {selectedResume && (
          <Badge variant="success" size="xs">
            Ready: {selectedResume.originalName}
          </Badge>
        )}
      </div>

      {/* Dropzone / Upload Box */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => !uploadingResume && fileInputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if ((e.key === 'Enter' || e.key === ' ') && !uploadingResume) {
            e.preventDefault();
            fileInputRef.current?.click();
          }
        }}
        className={`flex items-center justify-between gap-3 px-4 py-3.5 border-2 border-dashed rounded-xl transition-colors cursor-pointer ${
          dragOver
            ? 'border-emerald-500 bg-emerald-50/60 dark:bg-emerald-950/30'
            : 'border-neutral-300 dark:border-neutral-700 hover:border-emerald-500 bg-neutral-50/60 dark:bg-neutral-800/30'
        } ${uploadingResume ? 'opacity-75 cursor-wait' : ''}`}
      >
        <div className="flex items-center gap-3 min-w-0">
          {uploadingResume ? (
            <Loader2 className="w-5 h-5 text-emerald-600 animate-spin shrink-0" />
          ) : selectedResume || pendingFile ? (
            <FileCheck2 className="w-5 h-5 text-emerald-600 shrink-0" />
          ) : (
            <UploadCloud className="w-5 h-5 text-emerald-600 shrink-0" />
          )}
          <div className="min-w-0">
            <p className="text-xs font-semibold text-neutral-800 dark:text-neutral-200 truncate">
              {uploadingResume
                ? 'Extracting and normalizing PDF resume...'
                : pendingFile
                ? pendingFile.name
                : selectedResume
                ? `Active Resume: ${selectedResume.originalName}`
                : 'Upload PDF resume or drop file here (Max 30MB)'}
            </p>
            <p className="text-[11px] text-neutral-500 dark:text-neutral-400">
              {uploadingResume
                ? 'PyMuPDF text extraction & skill normalization in progress'
                : selectedResume
                ? `${selectedResume.normalizedSkills?.length || 0} normalized skills extracted • Click to replace`
                : 'Saved resumes can be reused across multiple job descriptions'}
            </p>
          </div>
        </div>

        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={uploadingResume}
          onClick={(e) => {
            e.stopPropagation();
            fileInputRef.current?.click();
          }}
          icon={selectedResume || pendingFile ? RefreshCw : UploadCloud}
        >
          {selectedResume || pendingFile ? 'Replace' : 'Upload PDF'}
        </Button>

        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          onChange={handleFileInputChange}
          className="sr-only"
          aria-label="Upload PDF resume"
        />
      </div>

      {/* Saved Resumes List */}
      {loadingResumes ? (
        <div className="space-y-2">
          <Skeleton className="h-11 w-full" />
          <Skeleton className="h-11 w-full" />
        </div>
      ) : resumes.length > 0 ? (
        <div className="space-y-1.5">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
            Saved Resumes ({resumes.length})
          </p>
          <div className="max-h-40 overflow-y-auto space-y-1.5 pr-1">
            {resumes.map((resume) => {
              const isSelected = resume._id === selectedResumeId;
              const isDeleting = deletingResumeId === resume._id;
              return (
                <div
                  key={resume._id}
                  onClick={() => onSelectResume(resume._id)}
                  className={`flex items-center justify-between gap-2 px-3 py-2 rounded-xl border text-xs cursor-pointer transition-all ${
                    isSelected
                      ? 'border-emerald-500 bg-emerald-50/70 dark:bg-emerald-950/30'
                      : 'border-neutral-200 dark:border-neutral-800 hover:border-emerald-400 bg-white dark:bg-neutral-900'
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    {isSelected ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                    ) : (
                      <FileText className="w-4 h-4 text-neutral-400 shrink-0" />
                    )}
                    <div className="min-w-0">
                      <p className="font-semibold text-neutral-900 dark:text-neutral-100 truncate">
                        {resume.originalName || resume.title}
                      </p>
                      <p className="text-[11px] text-neutral-500 dark:text-neutral-400 truncate">
                        {resume.normalizedSkills?.length || 0} skills
                        {resume.fileSize ? ` • ${formatBytes(resume.fileSize)}` : ''}
                        {resume.createdAt
                          ? ` • ${new Date(resume.createdAt).toLocaleDateString()}`
                          : ''}
                      </p>
                    </div>
                  </div>

                  <button
                    type="button"
                    disabled={isDeleting}
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteResume?.(resume._id);
                    }}
                    className="p-1.5 rounded-lg text-neutral-400 hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors disabled:opacity-50"
                    title="Remove resume"
                    aria-label={`Remove ${resume.originalName || resume.title}`}
                  >
                    {isDeleting ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Trash2 className="w-3.5 h-3.5" />
                    )}
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        !pendingFile && (
          <p className="text-[11px] text-neutral-500 dark:text-neutral-400">
            No saved resumes yet. Upload a PDF above to parse and save your resume.
          </p>
        )
      )}
    </div>
  );
};
