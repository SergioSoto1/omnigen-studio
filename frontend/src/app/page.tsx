"use client";

import { GenerationForm } from "@/components/GenerationForm";
import { GenerationResult } from "@/components/GenerationResult";
import { ProgressIndicator } from "@/components/ProgressIndicator";
import { useGeneration } from "@/hooks/useGeneration";
import type { GenerationRequest } from "@/lib/types";

export default function HomePage() {
  const {
    isGenerating,
    status,
    progress,
    result,
    error,
    elapsedSeconds,
    generate,
    reset,
  } = useGeneration();

  const handleGenerate = (request: GenerationRequest) => {
    generate(request);
  };

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="px-8 py-6 border-b border-border">
        <h1 className="text-xl font-semibold">New Generation</h1>
        <p className="text-sm text-muted-foreground mt-0.5">
          Create images and videos using AI providers
        </p>
      </header>

      {/* Content */}
      <div className="flex-1 px-8 py-8 max-w-2xl mx-auto w-full">
        {/* Generation Form */}
        <div className="glass rounded-2xl p-6 shadow-xl shadow-black/20">
          <GenerationForm
            onGenerate={handleGenerate}
            isGenerating={isGenerating}
          />
        </div>

        {/* Progress / Result Area */}
        <div className="mt-8 space-y-6">
          {/* Progress Indicator */}
          {status && status !== "completed" && (
            <div className="glass rounded-2xl p-5 shadow-xl shadow-black/20">
              <ProgressIndicator
                status={status}
                progress={progress}
                elapsedSeconds={elapsedSeconds}
                error={error}
              />
            </div>
          )}

          {/* Result */}
          {result && result.file_url && (
            <div>
              <GenerationResult result={result} />

              <button
                onClick={reset}
                className="mt-4 text-sm text-muted-foreground hover:text-foreground transition-colors underline underline-offset-4"
              >
                Generate another
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
