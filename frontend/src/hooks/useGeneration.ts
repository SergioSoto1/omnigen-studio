"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import {
  startGeneration,
  subscribeToJob,
  getJobStatus,
} from "@/lib/api";
import type {
  GenerationRequest,
  GenerationResponse,
  JobStatusResponse,
  GenerationStatus,
} from "@/lib/types";

interface UseGenerationReturn {
  isGenerating: boolean;
  status: GenerationStatus | null;
  progress: number | null;
  result: JobStatusResponse | null;
  error: string | null;
  elapsedSeconds: number;
  generate: (request: GenerationRequest) => Promise<void>;
  reset: () => void;
}

export function useGeneration(): UseGenerationReturn {
  const [isGenerating, setIsGenerating] = useState(false);
  const [status, setStatus] = useState<GenerationStatus | null>(null);
  const [progress, setProgress] = useState<number | null>(null);
  const [result, setResult] = useState<JobStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  const cleanupRef = useRef<(() => void) | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const startTimeRef = useRef<number>(0);

  // Elapsed time counter
  const startTimer = useCallback(() => {
    startTimeRef.current = Date.now();
    setElapsedSeconds(0);
    timerRef.current = setInterval(() => {
      setElapsedSeconds(Math.round((Date.now() - startTimeRef.current) / 1000));
    }, 1000);
  }, []);

  const stopTimer = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      cleanupRef.current?.();
      stopTimer();
    };
  }, [stopTimer]);

  const generate = useCallback(
    async (request: GenerationRequest) => {
      // Reset state
      setIsGenerating(true);
      setStatus("pending");
      setProgress(null);
      setResult(null);
      setError(null);
      startTimer();

      try {
        // 1. Start the generation
        setStatus("submitted");
        const response: GenerationResponse = await startGeneration(request);

        if (response.status === "completed") {
          // Immediate result — fetch full status
          const jobStatus = await getJobStatus(response.id);
          setResult(jobStatus);
          setStatus("completed");
          setProgress(100);
          setIsGenerating(false);
          stopTimer();
          return;
        }

        if (response.status === "failed") {
          throw new Error("Generation failed immediately");
        }

        // 2. Subscribe to SSE for async result
        setStatus("processing");

        const cleanup = subscribeToJob(
          response.id,
          (data: JobStatusResponse) => {
            setStatus(data.status);
            setProgress(data.progress);

            if (data.status === "completed") {
              setResult(data);
              setIsGenerating(false);
              stopTimer();
            } else if (data.status === "failed") {
              setError(data.error_message || "Generation failed");
              setIsGenerating(false);
              stopTimer();
            }
          },
          (sseError: Error) => {
            // SSE failed — fall back to polling
            console.warn("SSE failed, falling back to polling:", sseError);
            pollForResult(response.id);
          }
        );

        cleanupRef.current = cleanup;
      } catch (err) {
        const message = err instanceof Error ? err.message : "Unknown error";
        setError(message);
        setStatus("failed");
        setIsGenerating(false);
        stopTimer();
      }
    },
    [startTimer, stopTimer]
  );

  // Fallback polling when SSE is unavailable
  const pollForResult = useCallback(
    async (generationId: number) => {
      const maxAttempts = 300;
      let attempts = 0;

      const poll = async () => {
        if (attempts >= maxAttempts) {
          setError("Polling timeout — generation may still be processing");
          setIsGenerating(false);
          stopTimer();
          return;
        }

        try {
          const data = await getJobStatus(generationId);
          setStatus(data.status);
          setProgress(data.progress);

          if (data.status === "completed") {
            setResult(data);
            setIsGenerating(false);
            stopTimer();
            return;
          }

          if (data.status === "failed") {
            setError(data.error_message || "Generation failed");
            setIsGenerating(false);
            stopTimer();
            return;
          }

          attempts++;
          setTimeout(poll, 3000);
        } catch {
          attempts++;
          setTimeout(poll, 5000);
        }
      };

      poll();
    },
    [stopTimer]
  );

  const reset = useCallback(() => {
    cleanupRef.current?.();
    cleanupRef.current = null;
    stopTimer();
    setIsGenerating(false);
    setStatus(null);
    setProgress(null);
    setResult(null);
    setError(null);
    setElapsedSeconds(0);
  }, [stopTimer]);

  return {
    isGenerating,
    status,
    progress,
    result,
    error,
    elapsedSeconds,
    generate,
    reset,
  };
}
