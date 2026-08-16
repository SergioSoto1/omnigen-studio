"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import {
  ImageIcon,
  VideoIcon,
  Upload,
  X,
  Sparkles,
  Loader2,
  ChevronDown,
} from "lucide-react";
import { getProviders } from "@/lib/api";
import { fileToBase64 } from "@/lib/utils";
import type {
  ProviderInfo,
  ModelInfo,
  GenerationRequest,
  GenerationType,
} from "@/lib/types";

interface GenerationFormProps {
  onGenerate: (request: GenerationRequest) => void;
  isGenerating: boolean;
}

const ASPECT_RATIOS = ["1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3"];

export function GenerationForm({ onGenerate, isGenerating }: GenerationFormProps) {
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<string>("");
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [generationType, setGenerationType] = useState<"image" | "video">("image");
  const [prompt, setPrompt] = useState("");
  const [negativePrompt, setNegativePrompt] = useState("");
  const [aspectRatio, setAspectRatio] = useState("16:9");
  const [duration, setDuration] = useState(5);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Load providers on mount
  useEffect(() => {
    getProviders()
      .then((data) => {
        setProviders(data);
        if (data.length > 0) {
          setSelectedProvider(data[0].id);
        }
      })
      .catch(console.error);
  }, []);

  // Auto-select first valid model when provider or type changes
  useEffect(() => {
    const provider = providers.find((p) => p.id === selectedProvider);
    if (!provider) return;

    const validModels = provider.models.filter((m) =>
      generationType === "image" ? m.supports_image : m.supports_video
    );

    if (validModels.length > 0) {
      setSelectedModel(validModels[0].id);
    } else {
      setSelectedModel("");
    }
  }, [selectedProvider, generationType, providers]);

  const currentProvider = providers.find((p) => p.id === selectedProvider);
  const currentModels =
    currentProvider?.models.filter((m) =>
      generationType === "image" ? m.supports_image : m.supports_video
    ) ?? [];
  const currentModel = currentModels.find((m) => m.id === selectedModel);

  const handleImageUpload = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;
      setImageFile(file);
      setImagePreview(URL.createObjectURL(file));
    },
    []
  );

  const clearImage = useCallback(() => {
    setImageFile(null);
    setImagePreview(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || !selectedModel || !selectedProvider) return;

    let imageData: string | undefined;
    if (imageFile) {
      imageData = await fileToBase64(imageFile);
    }

    let genType: GenerationType;
    if (generationType === "image") {
      genType = imageData ? "image_to_image" : "text_to_image";
    } else {
      genType = imageData ? "image_to_video" : "text_to_video";
    }

    onGenerate({
      provider: selectedProvider,
      model: selectedModel,
      prompt: prompt.trim(),
      generation_type: genType,
      negative_prompt: negativePrompt.trim() || undefined,
      aspect_ratio: aspectRatio,
      duration: generationType === "video" ? duration : undefined,
      image_data: imageData,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      {/* Provider & Model Row */}
      <div className="grid grid-cols-2 gap-3">
        {/* Provider Selector */}
        <div className="space-y-1.5">
          <label className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
            Provider
          </label>
          <div className="relative">
            <select
              id="provider-select"
              value={selectedProvider}
              onChange={(e) => setSelectedProvider(e.target.value)}
              className="w-full appearance-none bg-surface hover:bg-surface-hover border border-border hover:border-border-hover rounded-xl px-4 py-2.5 text-sm text-foreground transition-all cursor-pointer focus:outline-none focus:ring-2 focus:ring-accent/30 focus:border-accent/50"
            >
              {providers.map((p) => (
                <option key={p.id} value={p.id} disabled={!p.is_configured}>
                  {p.name} {!p.is_configured ? "(not configured)" : ""}
                </option>
              ))}
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground pointer-events-none" />
          </div>
        </div>

        {/* Model Selector */}
        <div className="space-y-1.5">
          <label className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
            Model
          </label>
          <div className="relative">
            <select
              id="model-select"
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="w-full appearance-none bg-surface hover:bg-surface-hover border border-border hover:border-border-hover rounded-xl px-4 py-2.5 text-sm text-foreground transition-all cursor-pointer focus:outline-none focus:ring-2 focus:ring-accent/30 focus:border-accent/50"
              disabled={currentModels.length === 0}
            >
              {currentModels.length === 0 ? (
                <option value="">No models available</option>
              ) : (
                currentModels.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name}
                  </option>
                ))
              )}
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground pointer-events-none" />
          </div>
        </div>
      </div>

      {/* Generation Type Toggle */}
      <div className="space-y-1.5">
        <label className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
          Type
        </label>
        <div className="flex gap-2 p-1 bg-surface rounded-xl border border-border">
          <button
            type="button"
            id="type-image-btn"
            onClick={() => setGenerationType("image")}
            className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
              generationType === "image"
                ? "bg-gradient-to-r from-violet-600/80 to-purple-600/80 text-white shadow-lg shadow-violet-500/10"
                : "text-muted-foreground hover:text-white"
            }`}
          >
            <ImageIcon className="w-4 h-4" />
            Image
          </button>
          <button
            type="button"
            id="type-video-btn"
            onClick={() => setGenerationType("video")}
            className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
              generationType === "video"
                ? "bg-gradient-to-r from-violet-600/80 to-purple-600/80 text-white shadow-lg shadow-violet-500/10"
                : "text-muted-foreground hover:text-white"
            }`}
          >
            <VideoIcon className="w-4 h-4" />
            Video
          </button>
        </div>
      </div>

      {/* Prompt */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <label className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
            Prompt
          </label>
          <span className="text-[11px] text-muted-foreground">
            {prompt.length}/{currentModel?.max_prompt_length ?? 2000}
          </span>
        </div>
        <textarea
          id="prompt-input"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Describe what you want to generate..."
          rows={4}
          maxLength={currentModel?.max_prompt_length ?? 2000}
          className="w-full bg-surface hover:bg-surface-hover border border-border hover:border-border-hover rounded-xl px-4 py-3 text-sm text-foreground placeholder:text-muted-foreground/50 resize-none transition-all focus:outline-none focus:ring-2 focus:ring-accent/30 focus:border-accent/50"
        />
      </div>

      {/* Image Upload */}
      <div className="space-y-1.5">
        <label className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
          Reference Image{" "}
          <span className="text-muted-foreground/60">(optional)</span>
        </label>

        {imagePreview ? (
          <div className="relative group rounded-xl overflow-hidden border border-border">
            <img
              src={imagePreview}
              alt="Upload preview"
              className="w-full h-32 object-cover"
            />
            <button
              type="button"
              onClick={clearImage}
              className="absolute top-2 right-2 p-1.5 rounded-lg bg-black/60 text-white opacity-0 group-hover:opacity-100 transition-opacity hover:bg-black/80"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <button
            type="button"
            id="image-upload-btn"
            onClick={() => fileInputRef.current?.click()}
            className="w-full flex items-center justify-center gap-2 py-6 border-2 border-dashed border-border hover:border-border-hover rounded-xl text-sm text-muted-foreground hover:text-foreground transition-all"
          >
            <Upload className="w-4 h-4" />
            Click to upload an image
          </button>
        )}

        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleImageUpload}
          className="hidden"
        />
      </div>

      {/* Advanced Options */}
      <button
        type="button"
        onClick={() => setShowAdvanced(!showAdvanced)}
        className="flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
      >
        <ChevronDown
          className={`w-3.5 h-3.5 transition-transform ${showAdvanced ? "rotate-180" : ""}`}
        />
        Advanced Options
      </button>

      {showAdvanced && (
        <div className="space-y-4 animate-fade-in">
          {/* Aspect Ratio */}
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
              Aspect Ratio
            </label>
            <div className="flex gap-2 flex-wrap">
              {ASPECT_RATIOS.map((ratio) => (
                <button
                  key={ratio}
                  type="button"
                  onClick={() => setAspectRatio(ratio)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                    aspectRatio === ratio
                      ? "bg-accent text-accent-foreground"
                      : "bg-surface hover:bg-surface-hover text-muted-foreground border border-border"
                  }`}
                >
                  {ratio}
                </button>
              ))}
            </div>
          </div>

          {/* Negative Prompt */}
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
              Negative Prompt
            </label>
            <input
              id="negative-prompt-input"
              type="text"
              value={negativePrompt}
              onChange={(e) => setNegativePrompt(e.target.value)}
              placeholder="What to avoid..."
              className="w-full bg-surface hover:bg-surface-hover border border-border hover:border-border-hover rounded-xl px-4 py-2.5 text-sm text-foreground placeholder:text-muted-foreground/50 transition-all focus:outline-none focus:ring-2 focus:ring-accent/30 focus:border-accent/50"
            />
          </div>

          {/* Video Duration */}
          {generationType === "video" && (
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Duration (seconds): {duration}s
              </label>
              <input
                type="range"
                min={1}
                max={30}
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value))}
                className="w-full accent-violet-500"
              />
            </div>
          )}
        </div>
      )}

      {/* Generate Button */}
      <button
        type="submit"
        id="generate-btn"
        disabled={isGenerating || !prompt.trim() || !selectedModel}
        className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-gradient-to-r from-violet-600 to-purple-600 text-white text-sm font-semibold transition-all duration-200 hover:from-violet-500 hover:to-purple-500 disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:from-violet-600 disabled:hover:to-purple-600 shadow-lg shadow-violet-500/20 hover:shadow-violet-500/40"
      >
        {isGenerating ? (
          <>
            <Loader2 className="w-4 h-4 animate-spin" />
            Generating...
          </>
        ) : (
          <>
            <Sparkles className="w-4 h-4" />
            Generate
          </>
        )}
      </button>
    </form>
  );
}
