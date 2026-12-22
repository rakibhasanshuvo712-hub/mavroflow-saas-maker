import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { AlertCircle, CheckCircle2, Info, TriangleAlert } from "lucide-react";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold leading-none whitespace-nowrap",
  {
    variants: {
      variant: {
        neutral: "bg-surface-muted text-muted-foreground border border-border",
        primary: "bg-primary/10 text-primary border border-primary/20",
        accent: "bg-accent-soft text-accent-foreground border border-accent/25",
        success: "bg-success-soft text-success border border-success/25",
        warning: "bg-warning-soft text-warning border border-warning/25",
        danger: "bg-danger-soft text-danger border border-danger/25",
      },
    },
    defaultVariants: {
      variant: "neutral",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

type AlertVariant = "info" | "success" | "warning" | "danger";

const alertStyles: Record<AlertVariant, string> = {
  info: "border-primary/25 bg-primary/5 text-foreground",
  success: "border-success/30 bg-success-soft text-foreground",
  warning: "border-warning/30 bg-warning-soft text-foreground",
  danger: "border-danger/30 bg-danger-soft text-foreground",
};

const alertIcons: Record<AlertVariant, React.ReactNode> = {
  info: <Info className="h-4.5 w-4.5 shrink-0 text-primary mt-0.5" aria-hidden="true" />,
  success: <CheckCircle2 className="h-4.5 w-4.5 shrink-0 text-success mt-0.5" aria-hidden="true" />,
  warning: <TriangleAlert className="h-4.5 w-4.5 shrink-0 text-warning mt-0.5" aria-hidden="true" />,
  danger: <AlertCircle className="h-4.5 w-4.5 shrink-0 text-danger mt-0.5" aria-hidden="true" />,
};

export interface AlertProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: AlertVariant;
  title?: string;
}

export function Alert({
  className,
  variant = "info",
  title,
  children,
  ...props
}: AlertProps) {
  return (
    <div
      role={variant === "danger" ? "alert" : "status"}
      className={cn(
        "flex items-start gap-3 rounded-xl border px-4 py-3 text-sm leading-relaxed",
        alertStyles[variant],
        className
      )}
      {...props}
    >
      {alertIcons[variant]}
      <div className="min-w-0 flex-1 space-y-0.5">
        {title ? <p className="font-semibold text-foreground">{title}</p> : null}
        <div className="text-muted-foreground">{children}</div>
      </div>
    </div>
  );
}
