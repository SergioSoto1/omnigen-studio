"use client";

import { useEffect, useState } from "react";
import { getProviders } from "@/lib/api";
import type { ProviderInfo } from "@/lib/types";
import {
  CheckCircle2,
  XCircle,
  Shield,
  Server,
  Loader2,
} from "lucide-react";

export default function SettingsPage() {
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [backendStatus, setBackendStatus] = useState<"online" | "offline" | "checking">("checking");

  useEffect(() => {
    const loadData = async () => {
      try {
        const data = await getProviders();
        setProviders(data);
        setBackendStatus("online");
      } catch {
        setBackendStatus("offline");
      } finally {
        setIsLoading(false);
      }
    };
    loadData();
  }, []);

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="px-8 py-6 border-b border-border">
        <h1 className="text-xl font-semibold">Settings</h1>
        <p className="text-sm text-muted-foreground mt-0.5">
          System status and provider configuration
        </p>
      </header>

      {/* Content */}
      <div className="flex-1 px-8 py-8 max-w-2xl space-y-8">
        {/* Backend Status */}
        <section className="glass rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Server className="w-5 h-5 text-muted-foreground" />
            <h2 className="text-base font-semibold">Backend Status</h2>
          </div>

          <div className="flex items-center gap-3 p-4 rounded-xl bg-surface border border-border">
            {backendStatus === "checking" ? (
              <Loader2 className="w-5 h-5 text-muted-foreground animate-spin" />
            ) : backendStatus === "online" ? (
              <div className="w-3 h-3 rounded-full bg-success animate-pulse" />
            ) : (
              <div className="w-3 h-3 rounded-full bg-destructive" />
            )}
            <div>
              <p className="text-sm font-medium">
                {backendStatus === "checking"
                  ? "Checking..."
                  : backendStatus === "online"
                  ? "Backend is running"
                  : "Backend is offline"}
              </p>
              <p className="text-xs text-muted-foreground">
                http://localhost:8000
              </p>
            </div>
          </div>
        </section>

        {/* Providers */}
        <section className="glass rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-muted-foreground" />
            <h2 className="text-base font-semibold">Providers</h2>
          </div>

          <p className="text-xs text-muted-foreground">
            API keys are configured in the backend <code className="text-violet-400">.env</code> file. They are never exposed to the frontend.
          </p>

          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-5 h-5 text-muted-foreground animate-spin" />
            </div>
          ) : (
            <div className="space-y-3">
              {providers.map((provider) => (
                <div
                  key={provider.id}
                  className="flex items-center justify-between p-4 rounded-xl bg-surface border border-border hover:border-border-hover transition-all"
                >
                  <div className="flex items-center gap-3">
                    {provider.is_configured ? (
                      <CheckCircle2 className="w-5 h-5 text-success" />
                    ) : (
                      <XCircle className="w-5 h-5 text-muted-foreground/50" />
                    )}
                    <div>
                      <p className="text-sm font-medium">{provider.name}</p>
                      <p className="text-xs text-muted-foreground">
                        {provider.models.length} model{provider.models.length !== 1 ? "s" : ""} available
                      </p>
                    </div>
                  </div>
                  <span
                    className={`text-xs font-medium px-2.5 py-1 rounded-lg ${
                      provider.is_configured
                        ? "bg-success/10 text-success"
                        : "bg-muted text-muted-foreground"
                    }`}
                  >
                    {provider.is_configured ? "Connected" : "Not configured"}
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Configuration Guide */}
        <section className="glass rounded-2xl p-6 space-y-3">
          <h2 className="text-base font-semibold">Quick Setup</h2>
          <div className="text-sm text-muted-foreground space-y-2 font-mono text-xs">
            <p>1. Copy the example env file:</p>
            <code className="block p-3 bg-surface rounded-xl border border-border">
              cp backend/.env.example backend/.env
            </code>
            <p className="pt-2">2. Add your API keys to <code className="text-violet-400">backend/.env</code></p>
            <p className="pt-2">3. Restart the backend server</p>
          </div>
        </section>
      </div>
    </div>
  );
}
