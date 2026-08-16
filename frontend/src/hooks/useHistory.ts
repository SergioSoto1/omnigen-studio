"use client";

import { useState, useEffect, useCallback } from "react";
import { getHistory, deleteGeneration } from "@/lib/api";
import type { GenerationDetail, HistoryListResponse } from "@/lib/types";

interface UseHistoryReturn {
  items: GenerationDetail[];
  total: number;
  page: number;
  isLoading: boolean;
  error: string | null;
  setPage: (page: number) => void;
  refresh: () => void;
  remove: (id: number) => Promise<void>;
}

export function useHistory(pageSize: number = 20): UseHistoryReturn {
  const [items, setItems] = useState<GenerationDetail[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data: HistoryListResponse = await getHistory(page, pageSize);
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load history");
    } finally {
      setIsLoading(false);
    }
  }, [page, pageSize]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const remove = useCallback(
    async (id: number) => {
      await deleteGeneration(id);
      await fetchData();
    },
    [fetchData]
  );

  return {
    items,
    total,
    page,
    isLoading,
    error,
    setPage,
    refresh: fetchData,
    remove,
  };
}
