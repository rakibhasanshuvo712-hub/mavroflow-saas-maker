"use client";

import * as React from "react";
import { Monitor, Moon, Sun } from "lucide-react";
import { useTheme } from "@/components/providers/theme-provider";
import type { ThemePreference } from "@/lib/types";
import { cn } from "@/lib/utils";

export function ThemeToggle({
  compact = false,
  onSelect,
}: {
  compact?: boolean;
  onSelect?: (theme: ThemePreference) => void;
}) {
  const { preference, resolvedTheme, setPreference } = useTheme();

  const handleChoose = (next: ThemePreference) => {
    setPreference(next);
    onSelect?.(next);
  };

  if (compact) {
    const next = resolvedTheme === "dark" ? "light" : "dark";
    return (
      <button
        type="button"
        onClick={() => handleChoose(next)}
        aria-label={`Switch to ${next} theme`}
        title={`Switch to ${next} theme`}
        className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-border bg-surface text-foreground hover:bg-surface-muted transition-colors cursor-pointer"
      >
        {resolvedTheme === "dark" ? (
          <Sun className="h-4.5 w-4.5" aria-hidden="true" />
        ) : (
          <Moon className="h-4.5 w-4.5" aria-hidden="true" />
        )}
      </button>
    );
  }

  const options: { value: ThemePreference; label: string; icon: React.ReactNode }[] = [
    { value: "light", label: "Light", icon: <Sun className="h-4 w-4" aria-hidden="true" /> },
    { value: "dark", label: "Dark", icon: <Moon className="h-4 w-4" aria-hidden="true" /> },
    { value: "system", label: "System", icon: <Monitor className="h-4 w-4" aria-hidden="true" /> },
  ];

  return (
    <div
      role="group"
      aria-label="Theme preference"
      className="inline-flex rounded-xl border border-border bg-surface-muted p-1 gap-1"
    >
      {options.map((opt) => {
        const active = preference === opt.value;
        return (
          <button
            key={opt.value}
            type="button"
            aria-pressed={active}
            onClick={() => handleChoose(opt.value)}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors cursor-pointer",
              active
                ? "bg-surface text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            )}
          >
            {opt.icon}
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}
