"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  CalendarDays,
  HelpCircle,
  Mail,
  MessageCircle,
  Share2,
  ShoppingBag,
  Sliders,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAuth } from "@/components/providers/auth-provider";
import { api, ApiError } from "@/lib/api-client";
import { GOAL_OPTIONS } from "@/lib/phase2-meta";
import type { GoalKey } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, Badge } from "@/components/ui/feedback";
import { Input, Label } from "@/components/ui/input";

const GOAL_ICONS: Record<GoalKey, React.ComponentType<{ className?: string }>> = {
  support: HelpCircle,
  sales: ShoppingBag,
  leads: MessageCircle,
  appointments: CalendarDays,
  email: Mail,
  social: Share2,
  custom: Sliders,
};

export default function NewAutomationPage() {
  const router = useRouter();
  const { activeWorkspace } = useAuth();
  const [selectedGoal, setSelectedGoal] = React.useState<GoalKey>("support");
  const [name, setName] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [creating, setCreating] = React.useState(false);

  const selectedMeta = GOAL_OPTIONS.find((g) => g.key === selectedGoal) ?? GOAL_OPTIONS[0];

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWorkspace) {
      setError("Please create a business workspace first.");
      return;
    }
    const finalName = name.trim() || `${selectedMeta.title}`;
    setCreating(true);
    setError(null);
    try {
      const created = await api.createAutomation(activeWorkspace.id, {
        name: finalName,
        goal: selectedGoal,
        template_key: selectedMeta.defaultTemplate,
        creation_mode: "guided",
        draft_step: 2,
      });
      router.push(`/automations/${created.id}/builder`);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not start your automation draft right now."
      );
    } finally {
      setCreating(false);
    }
  };

  return (
    <AppShell>
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
        className="space-y-6"
      >
        <div className="space-y-1">
          <Link
            href="/automations"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground hover:text-foreground mb-2"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Automations
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="accent">Mode A — Guided Builder (Recommended)</Badge>
            <Badge variant="neutral">Step 1 of 6</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
            What would you like your automation to do?
          </h1>
          <p className="text-sm sm:text-base text-muted-foreground">
            Pick one simple goal to start. You can edit every detail later, and your draft saves
            automatically.
          </p>
        </div>

        {!activeWorkspace ? (
          <Alert variant="warning" title="Create a business workspace first">
            You need a workspace to save your automation draft.{" "}
            <Link href="/workspaces" className="font-semibold underline">
              Go to Workspaces
            </Link>
            .
          </Alert>
        ) : null}

        {error ? <Alert variant="danger">{error}</Alert> : null}

        <form onSubmit={handleStart} className="space-y-6">
          <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
            {GOAL_OPTIONS.map((goal) => {
              const Icon = GOAL_ICONS[goal.key];
              const active = selectedGoal === goal.key;
              return (
                <button
                  key={goal.key}
                  type="button"
                  onClick={() => setSelectedGoal(goal.key)}
                  aria-pressed={active}
                  className={`rounded-2xl border p-5 text-left transition-all cursor-pointer ${
                    active
                      ? "border-primary bg-primary/8 ring-2 ring-primary/20 shadow-sm"
                      : "border-border bg-surface hover:bg-surface-muted/60"
                  }`}
                >
                  <div
                    className={`mb-3 flex h-10 w-10 items-center justify-center rounded-xl ${
                      active
                        ? "bg-primary text-primary-foreground"
                        : "bg-surface-muted text-primary"
                    }`}
                  >
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <p className="text-base font-semibold text-foreground">{goal.title}</p>
                  <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                    {goal.description}
                  </p>
                  <p className="mt-2.5 text-[11px] font-medium text-accent-foreground">
                    {goal.example}
                  </p>
                </button>
              );
            })}
          </div>

          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-base">Give this draft a friendly name</CardTitle>
              <CardDescription>
                Optional—if left blank, we&apos;ll name it “{selectedMeta.title}”.
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-end">
              <div className="flex-1 space-y-1.5">
                <Label htmlFor="auto-name">Automation name</Label>
                <Input
                  id="auto-name"
                  placeholder={`e.g., ${activeWorkspace?.name ?? "My Shop"} Helper`}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>
              <Button
                type="submit"
                size="lg"
                loading={creating}
                disabled={!activeWorkspace}
                className="shrink-0"
              >
                Continue to Step 2
                <ArrowRight className="h-4.5 w-4.5" aria-hidden="true" />
              </Button>
            </CardContent>
          </Card>
        </form>
      </motion.div>
    </AppShell>
  );
}
