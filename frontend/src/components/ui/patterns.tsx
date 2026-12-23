import * as React from "react";
import { Check } from "lucide-react";
import { cn } from "@/lib/utils";

export function EmptyState({
  icon,
  title,
  description,
  action,
  className,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center rounded-2xl border border-dashed border-border bg-surface/60 px-6 py-12 text-center",
        className
      )}
    >
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/10 text-primary">
        {icon}
      </div>
      <h3 className="text-base font-semibold text-foreground">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm leading-relaxed text-muted-foreground">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={cn("animate-pulse rounded-xl bg-surface-muted", className)}
    />
  );
}

export interface StepItem {
  label: string;
  hint?: string;
}

export function StepProgress({
  steps,
  currentStep,
  onStepClick,
  className,
}: {
  steps: StepItem[];
  currentStep: number;
  onStepClick?: (stepNumber: number) => void;
  className?: string;
}) {
  return (
    <ol className={cn("grid gap-2.5 sm:grid-cols-2 xl:grid-cols-4", className)} aria-label="Progress steps">
      {steps.map((step, index) => {
        const number = index + 1;
        const done = number < currentStep;
        const active = number === currentStep;
        const inner = (
          <>
            <span
              className={cn(
                "flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold",
                active && "bg-primary text-primary-foreground",
                done && "bg-accent text-white dark:text-slate-950",
                !active && !done && "bg-surface-muted text-muted-foreground"
              )}
            >
              {done ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : number}
            </span>
            <span className="font-medium leading-snug text-left">{step.label}</span>
          </>
        );
        const sharedClass = cn(
          "flex w-full items-center gap-2.5 rounded-xl border px-3 py-2.5 text-sm transition-colors",
          active && "border-primary bg-primary/8 text-foreground",
          done && "border-accent/35 bg-accent-soft/40 text-foreground",
          !active && !done && "border-border bg-surface text-muted-foreground",
          onStepClick && "cursor-pointer hover:border-primary/60 hover:text-foreground"
        );
        return (
          <li key={step.label} aria-current={active ? "step" : undefined}>
            {onStepClick ? (
              <button
                type="button"
                onClick={() => onStepClick(number)}
                className={sharedClass}
              >
                {inner}
              </button>
            ) : (
              <div className={sharedClass}>{inner}</div>
            )}
          </li>
        );
      })}
    </ol>
  );
}
