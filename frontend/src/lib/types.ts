/**
 * TypeScript interfaces matching the backend schemas.
 * All types are shared between components.
 */

// ── Enums ────────────────────────────────────────────────────────

export type GenerationStatus =
  | "pending"
  | "submitted"
  | "processing"
  | "completed"
  | "failed";

export type GenerationType =
  | "text_to_image"
  | "image_to_image"
  | "text_to_video"
  | "image_to_video";

// ── Provider & Model ─────────────────────────────────────────────

export interface ModelInfo {
  id: string;
  name: string;
  description: string;
  supports_image: boolean;
  supports_video: boolean;
  supports_image_to_image: boolean;
  supports_image_to_video: boolean;
  default_aspect_ratio: string;
  max_prompt_length: number;
}

export interface ProviderInfo {
  id: string;
  name: string;
  description: string;
  is_configured: boolean;
  models: ModelInfo[];
}

// ── Generation ───────────────────────────────────────────────────

export interface GenerationRequest {
  provider: string;
  model: string;
  prompt: string;
  generation_type: GenerationType;
  negative_prompt?: string;
  aspect_ratio?: string;
  duration?: number;
  image_data?: string;
}

export interface GenerationResponse {
  id: number;
  status: GenerationStatus;
  message: string;
}

export interface JobStatusResponse {
  generation_id: number;
  status: GenerationStatus;
  progress: number | null;
  file_url: string | null;
  error_message: string | null;
  elapsed_seconds: number | null;
}

export interface GenerationDetail {
  id: number;
  provider: string;
  model: string;
  prompt: string;
  generation_type: GenerationType;
  status: GenerationStatus;
  file_url: string | null;
  thumbnail_url: string | null;
  parameters: Record<string, unknown> | null;
  error_message: string | null;
  duration_seconds: number | null;
  estimated_cost: number | null;
  created_at: string;
  completed_at: string | null;
}

export interface HistoryListResponse {
  items: GenerationDetail[];
  total: number;
  page: number;
  page_size: number;
}
