"use client";

import { Loader2 } from "lucide-react";
import { formatDuration } from "@/lib/utils";
import type { GenerationStatus } from "@/lib/types";

interface ProgressIndicatorProps {
  status: GenerationStatus;
  progress: number | null;
  elapsedSeconds: number;
  error: string | null;
}

const STATUS_LABELS: Record<string, string> = {
  pending: "Preparing...",
  submitted: "Submitting to provider...",
  processing: "Generating...",
  completed: "Complete!",
  failed: "Failed",
};

export function ProgressIndicator({
  status,
  progress,
  elapsedSeconds,
  error,
}: ProgressIndicatorProps) {
  const isFailed = status === "failed";
  const isComplete = status === "completed";
  const isActive = !isFailed && !isComplete;

  return (
    <div className="animate-fade-in space-y-3">
      {/* Status Row */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {isActive && (
            <Loader2 className="w-4 h-4 text-violet-400 animate-spin" />
          )}
          {isComplete && (
            <div className="w-4 h-4 rounded-full bg-success flex items-center justify-center">
              <svg className="w-2.5 h-2.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
              </svg>
            </div>
          )}
          {isFailed && (
            <div className="w-4 h-4 rounded-full bg-destructive flex items-center justify-center">
              <svg className="w-2.5 h-2.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </div>
          )}
          <span
            className={`text-sm font-medium ${
              isFailed ? "text-destructive" : isComplete ? "text-success" : "text-foreground"
            }`}
          >
            {STATUS_LABELS[status] || status}
          </span>
        </div>
        <span className="text-xs text-muted-foreground font-mono">
          {formatDuration(elapsedSeconds)}
        </span>
      </div>

      {/* Progress Bar */}
      {isActive && (
        <div className="h-1.5 bg-surface rounded-full overflow-hidden">
          {progress !== null ? (
            <div
              className="h-full bg-gradient-to-r from-violet-500 to-purple-500 rounded-full transition-all duration-500 ease-out"
              style={{ width: `${Math.min(progress, 100)}%` }}
            />
          ) : (
            <div className="h-full animate-shimmer rounded-full" />
          )}
        </div>
      )}

      {/* Error message */}
      {isFailed && error && (
        <div className="p-3 rounded-xl bg-destructive/10 border border-destructive/20 text-sm text-destructive">
          {error}
        </div>
      )}
    </div>
  );
}
