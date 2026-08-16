"use client";

import { Download, ExternalLink } from "lucide-react";
import { getFileUrl } from "@/lib/api";
import { formatDuration } from "@/lib/utils";
import type { JobStatusResponse } from "@/lib/types";

interface GenerationResultProps {
  result: JobStatusResponse;
}

export function GenerationResult({ result }: GenerationResultProps) {
  if (!result.file_url) return null;

  const fullUrl = getFileUrl(result.file_url);
  const isVideo =
    fullUrl.includes(".mp4") ||
    fullUrl.includes(".webm") ||
    fullUrl.includes("video");

  return (
    <div className="animate-fade-in space-y-4">
      {/* Media Display */}
      <div className="rounded-2xl overflow-hidden border border-border bg-surface shadow-2xl shadow-violet-500/5">
        {isVideo ? (
          <video
            src={fullUrl}
            controls
            autoPlay
            loop
            className="w-full max-h-[500px] object-contain bg-black"
          />
        ) : (
          <img
            src={fullUrl}
            alt="Generated image"
            className="w-full max-h-[500px] object-contain bg-black"
          />
        )}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-3">
        <a
          href={fullUrl}
          download
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-surface hover:bg-surface-hover border border-border hover:border-border-hover text-sm font-medium transition-all hover-lift"
        >
          <Download className="w-4 h-4" />
          Download
        </a>
        <a
          href={fullUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-surface hover:bg-surface-hover border border-border hover:border-border-hover text-sm font-medium transition-all hover-lift"
        >
          <ExternalLink className="w-4 h-4" />
          Open Full Size
        </a>

        {result.elapsed_seconds && (
          <span className="ml-auto text-xs text-muted-foreground">
            Generated in {formatDuration(result.elapsed_seconds)}
          </span>
        )}
      </div>
    </div>
  );
}
