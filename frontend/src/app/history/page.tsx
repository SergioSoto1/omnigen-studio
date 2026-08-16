"use client";

import { useHistory } from "@/hooks/useHistory";
import { formatDate, formatDuration } from "@/lib/utils";
import { getFileUrl } from "@/lib/api";
import {
  Trash2,
  ImageIcon,
  VideoIcon,
  Clock,
  ChevronLeft,
  ChevronRight,
  Loader2,
  AlertCircle,
} from "lucide-react";

const TYPE_LABELS: Record<string, string> = {
  text_to_image: "Text → Image",
  image_to_image: "Image → Image",
  text_to_video: "Text → Video",
  image_to_video: "Image → Video",
};

export default function HistoryPage() {
  const { items, total, page, isLoading, error, setPage, remove } =
    useHistory(12);

  const totalPages = Math.ceil(total / 12);

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="px-8 py-6 border-b border-border">
        <h1 className="text-xl font-semibold">History</h1>
        <p className="text-sm text-muted-foreground mt-0.5">
          {total} generation{total !== 1 ? "s" : ""} total
        </p>
      </header>

      {/* Content */}
      <div className="flex-1 px-8 py-8">
        {isLoading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-6 h-6 text-muted-foreground animate-spin" />
          </div>
        ) : error ? (
          <div className="flex flex-col items-center justify-center py-20 text-muted-foreground gap-2">
            <AlertCircle className="w-8 h-8" />
            <p className="text-sm">{error}</p>
          </div>
        ) : items.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-20 text-muted-foreground gap-3">
            <div className="w-16 h-16 rounded-2xl bg-surface border border-border flex items-center justify-center">
              <ImageIcon className="w-8 h-8 text-muted-foreground/50" />
            </div>
            <p className="text-sm">No generations yet</p>
            <p className="text-xs text-muted-foreground/70">
              Create your first generation to see it here
            </p>
          </div>
        ) : (
          <>
            {/* Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {items.map((item, index) => {
                const isVideo = item.generation_type.includes("video");
                const fileUrl = item.file_url
                  ? getFileUrl(item.file_url)
                  : null;

                return (
                  <div
                    key={item.id}
                    className="glass rounded-2xl overflow-hidden group hover:border-border-hover transition-all hover-lift animate-fade-in"
                    style={{ animationDelay: `${index * 50}ms` }}
                  >
                    {/* Thumbnail */}
                    <div className="aspect-video bg-muted/30 relative overflow-hidden">
                      {fileUrl ? (
                        isVideo ? (
                          <video
                            src={fileUrl}
                            className="w-full h-full object-cover"
                            muted
                            onMouseEnter={(e) =>
                              (e.target as HTMLVideoElement).play()
                            }
                            onMouseLeave={(e) => {
                              const v = e.target as HTMLVideoElement;
                              v.pause();
                              v.currentTime = 0;
                            }}
                          />
                        ) : (
                          <img
                            src={fileUrl}
                            alt={item.prompt}
                            className="w-full h-full object-cover"
                          />
                        )
                      ) : (
                        <div className="w-full h-full flex items-center justify-center text-muted-foreground/30">
                          {item.status === "failed" ? (
                            <AlertCircle className="w-8 h-8 text-destructive/50" />
                          ) : (
                            <Loader2 className="w-8 h-8 animate-spin" />
                          )}
                        </div>
                      )}

                      {/* Type Badge */}
                      <div className="absolute top-2 left-2">
                        <div className="flex items-center gap-1 px-2 py-1 rounded-lg bg-black/60 backdrop-blur-sm text-[10px] font-medium text-white/80">
                          {isVideo ? (
                            <VideoIcon className="w-3 h-3" />
                          ) : (
                            <ImageIcon className="w-3 h-3" />
                          )}
                          {TYPE_LABELS[item.generation_type] ||
                            item.generation_type}
                        </div>
                      </div>

                      {/* Status Badge */}
                      {item.status !== "completed" && (
                        <div className="absolute top-2 right-2">
                          <div
                            className={`px-2 py-1 rounded-lg text-[10px] font-medium backdrop-blur-sm ${
                              item.status === "failed"
                                ? "bg-destructive/80 text-white"
                                : "bg-warning/80 text-black"
                            }`}
                          >
                            {item.status}
                          </div>
                        </div>
                      )}

                      {/* Delete Button */}
                      <button
                        onClick={() => remove(item.id)}
                        className="absolute bottom-2 right-2 p-1.5 rounded-lg bg-black/60 text-white opacity-0 group-hover:opacity-100 transition-opacity hover:bg-destructive/80"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    {/* Info */}
                    <div className="p-4 space-y-2">
                      <p className="text-sm line-clamp-2 leading-relaxed">
                        {item.prompt}
                      </p>
                      <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                        <span className="font-medium capitalize">
                          {item.provider} · {item.model}
                        </span>
                        <div className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {item.duration_seconds
                            ? formatDuration(item.duration_seconds)
                            : "—"}
                        </div>
                      </div>
                      <div className="flex items-center justify-between text-[10px] text-muted-foreground/60 pt-1">
                        <span>{formatDate(item.created_at)}</span>
                        {item.estimated_cost !== null && item.estimated_cost !== undefined && (
                          <span className="font-mono text-violet-400 font-medium bg-violet-500/10 px-1.5 py-0.5 rounded border border-violet-500/20">
                            {item.estimated_cost} pts
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-center gap-2 mt-8">
                <button
                  onClick={() => setPage(Math.max(1, page - 1))}
                  disabled={page === 1}
                  className="p-2 rounded-xl bg-surface border border-border hover:bg-surface-hover disabled:opacity-30 disabled:cursor-not-allowed transition-all"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <span className="text-sm text-muted-foreground px-4">
                  Page {page} of {totalPages}
                </span>
                <button
                  onClick={() => setPage(Math.min(totalPages, page + 1))}
                  disabled={page === totalPages}
                  className="p-2 rounded-xl bg-surface border border-border hover:bg-surface-hover disabled:opacity-30 disabled:cursor-not-allowed transition-all"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
