import * as React from "react";
import { Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

export function BrandLogo({
  className,
  showTagline = false,
}: {
  className?: string;
  showTagline?: boolean;
}) {
  return (
    <div className={cn("inline-flex items-center gap-2.5", className)}>
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-accent text-white shadow-sm">
        <Sparkles className="h-5 w-5" aria-hidden="true" />
      </span>
      <span className="flex flex-col leading-tight">
        <span className="text-base font-bold tracking-tight text-foreground">MavroFlow</span>
        {showTagline ? (
          <span className="text-[11px] font-medium text-muted-foreground">
            Build Your AI. Automate Your World.
          </span>
        ) : null}
      </span>
    </div>
  );
}
