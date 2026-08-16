/**
 * API client for communicating with the OmniGen AI backend.
 *
 * All requests go through these functions so we have a single
 * place to handle errors, base URL, and headers.
 */

import type {
  GenerationDetail,
  GenerationRequest,
  GenerationResponse,
  HistoryListResponse,
  JobStatusResponse,
  ProviderInfo,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ── Helpers ──────────────────────────────────────────────────────

async function fetchJSON<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(error.detail || `API error: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

// ── Providers ────────────────────────────────────────────────────

export async function getProviders(): Promise<ProviderInfo[]> {
  return fetchJSON<ProviderInfo[]>("/api/providers");
}

// ── Generation ───────────────────────────────────────────────────

export async function startGeneration(
  request: GenerationRequest
): Promise<GenerationResponse> {
  return fetchJSON<GenerationResponse>("/api/generate", {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export async function getJobStatus(
  generationId: number
): Promise<JobStatusResponse> {
  return fetchJSON<JobStatusResponse>(`/api/jobs/${generationId}`);
}

/**
 * Subscribe to SSE events for a generation job.
 * Returns a cleanup function to close the connection.
 */
export function subscribeToJob(
  generationId: number,
  onUpdate: (data: JobStatusResponse) => void,
  onError?: (error: Error) => void
): () => void {
  const url = `${API_BASE}/api/jobs/${generationId}/stream`;
  const eventSource = new EventSource(url);

  eventSource.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data) as JobStatusResponse;
      onUpdate(data);

      // Close on terminal states
      if (data.status === "completed" || data.status === "failed") {
        eventSource.close();
      }
    } catch (err) {
      console.error("SSE parse error:", err);
    }
  };

  eventSource.onerror = () => {
    const error = new Error("SSE connection error");
    onError?.(error);
    eventSource.close();
  };

  return () => eventSource.close();
}

// ── History ──────────────────────────────────────────────────────

export async function getHistory(
  page: number = 1,
  pageSize: number = 20,
  provider?: string,
  generationType?: string
): Promise<HistoryListResponse> {
  const params = new URLSearchParams({
    page: page.toString(),
    page_size: pageSize.toString(),
  });
  if (provider) params.set("provider", provider);
  if (generationType) params.set("generation_type", generationType);

  return fetchJSON<HistoryListResponse>(`/api/history?${params}`);
}

export async function getGeneration(id: number): Promise<GenerationDetail> {
  return fetchJSON<GenerationDetail>(`/api/history/${id}`);
}

export async function deleteGeneration(id: number): Promise<void> {
  await fetchJSON(`/api/history/${id}`, { method: "DELETE" });
}

// ── Files ────────────────────────────────────────────────────────

export function getFileUrl(path: string): string {
  if (path.startsWith("http")) return path;
  return `${API_BASE}${path}`;
}
