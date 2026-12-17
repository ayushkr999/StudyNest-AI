import React from 'react';
import { Badge } from '../common/Badge';
import { FileText, Lightbulb, ShieldCheck } from 'lucide-react';

export const CareerCoachingPanel = ({ analysis }) => {
  if (!analysis) return null;

  const suggestions = analysis.improvementSuggestions || {};
  const verifiedProfile = analysis.extractedResumeProfile || {};
  const isGroqGrounded = suggestions.source !== 'deterministic-grounded';

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* AI Improvement Coaching (Groq Non-Fabricating) */}
      <div className="p-6 rounded-2xl bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
            <Lightbulb className="w-4 h-4 text-emerald-600" />
            <span>AI Resume Improvement Coaching</span>
          </h3>
          <Badge variant="info" size="xs">
            {isGroqGrounded ? 'Groq Advisory (Non-Fabricated)' : 'Grounded Advisory'}
          </Badge>
        </div>

        {suggestions.recommendedSkillsToLearn?.length > 0 && (
          <div>
            <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300 mb-1.5">
              Missing Skills to Learn
            </p>
            <div className="flex flex-wrap gap-1.5">
              {suggestions.recommendedSkillsToLearn.map((skill, i) => (
                <Badge key={`${skill}-${i}`} variant="primary" size="xs">
                  {skill}
                </Badge>
              ))}
            </div>
          </div>
        )}

        {suggestions.missingKeywordSuggestions?.length > 0 && (
          <div>
            <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300 mb-1.5">
              Important Keywords to Consider
            </p>
            <div className="flex flex-wrap gap-1.5">
              {suggestions.missingKeywordSuggestions.map((kw, i) => (
                <Badge key={`${kw}-${i}`} variant="default" size="xs">
                  {kw}
                </Badge>
              ))}
            </div>
          </div>
        )}

        {suggestions.bulletPointImprovements?.length > 0 && (
          <div className="space-y-2">
            <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300">
              Resume Improvement Suggestions
            </p>
            {suggestions.bulletPointImprovements.map((b, i) => (
              <div
                key={i}
                className="p-3 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-200 dark:border-neutral-700 text-xs space-y-1"
              >
                <span className="font-bold text-emerald-700 dark:text-emerald-400">
                  {b.targetSection || 'Resume Section'}
                </span>
                {b.currentContext && (
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400">
                    Based on: {b.currentContext}
                  </p>
                )}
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

        {suggestions.relevantProjectRecommendations?.length > 0 && (
          <div>
            <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300 mb-1">
              Actionable Project Recommendations
            </p>
            <ul className="list-disc pl-4 space-y-1 text-xs text-neutral-600 dark:text-neutral-300">
              {suggestions.relevantProjectRecommendations.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
          </div>
        )}

        {suggestions.experienceFramingSuggestions?.length > 0 && (
          <div>
            <p className="text-xs font-bold text-neutral-700 dark:text-neutral-300 mb-1">
              Experience Framing Guidance
            </p>
            <ul className="list-disc pl-4 space-y-1 text-xs text-neutral-600 dark:text-neutral-300">
              {suggestions.experienceFramingSuggestions.map((item, i) => (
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
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
            <FileText className="w-4 h-4 text-emerald-600" />
            <span>Verified Resume Profile</span>
          </h3>
          <Badge variant="success" size="xs">
            <ShieldCheck className="w-3 h-3 mr-1" />
            Extracted From PDF
          </Badge>
        </div>

        <div className="space-y-3 text-xs">
          <div>
            <p className="font-bold text-neutral-700 dark:text-neutral-300 mb-1.5">
              Normalized Resume Skills ({analysis.extractedResumeSkills?.length || 0})
            </p>
            <div className="flex flex-wrap gap-1.5">
              {(analysis.extractedResumeSkills || []).map((sk, i) => (
                <Badge key={`${sk.name}-${i}`} variant="default" size="xs">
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

          {verifiedProfile.certifications?.length > 0 && (
            <div>
              <p className="font-bold text-neutral-700 dark:text-neutral-300 mb-1">
                Verified Certifications
              </p>
              <ul className="list-disc pl-4 space-y-1 text-neutral-600 dark:text-neutral-300">
                {verifiedProfile.certifications.slice(0, 4).map((cert, i) => (
                  <li key={i}>{cert}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
