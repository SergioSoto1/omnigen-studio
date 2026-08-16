"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Sparkles,
  History,
  Settings,
  Plus,
  Zap,
} from "lucide-react";

const navItems = [
  { href: "/", label: "Generate", icon: Sparkles },
  { href: "/history", label: "History", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed left-0 top-0 bottom-0 w-64 glass-strong flex flex-col z-50">
      {/* Logo */}
      <div className="px-6 py-6 border-b border-border">
        <Link href="/" className="flex items-center gap-3 group">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center shadow-lg shadow-violet-500/20 group-hover:shadow-violet-500/40 transition-shadow">
            <Zap className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight bg-gradient-to-r from-white to-zinc-400 bg-clip-text text-transparent">
              OmniGen
            </h1>
            <p className="text-[10px] text-muted-foreground uppercase tracking-widest">
              AI Studio
            </p>
          </div>
        </Link>
      </div>

      {/* New Generation Button */}
      <div className="px-4 pt-5 pb-2">
        <Link
          href="/"
          className="flex items-center gap-2 w-full px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-purple-600 text-white text-sm font-medium hover:from-violet-500 hover:to-purple-500 transition-all duration-200 hover-lift shadow-lg shadow-violet-500/20"
        >
          <Plus className="w-4 h-4" />
          New Generation
        </Link>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map((item) => {
          const isActive = pathname === item.href;
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 group relative ${
                isActive
                  ? "bg-white/[0.08] text-white"
                  : "text-muted-foreground hover:text-white hover:bg-white/[0.04]"
              }`}
            >
              {/* Active indicator */}
              {isActive && (
                <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 rounded-r-full bg-violet-500" />
              )}
              <Icon
                className={`w-[18px] h-[18px] transition-colors ${
                  isActive
                    ? "text-violet-400"
                    : "text-muted-foreground group-hover:text-violet-400"
                }`}
              />
              {item.label}
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="px-4 py-4 border-t border-border">
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-white/[0.02]">
          <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          <span className="text-xs text-muted-foreground">System Online</span>
        </div>
      </div>
    </aside>
  );
}
