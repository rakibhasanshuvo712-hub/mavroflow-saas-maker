"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  Bot,
  Building2,
  CheckCircle2,
  Circle,
  Globe,
  LayoutTemplate,
  MessageSquareText,
  Plus,
  Server,
  ShieldCheck,
  Sparkles,
  Users,
  X,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAuth } from "@/components/providers/auth-provider";
import { WorkspaceFormDialog } from "@/components/workspace/workspace-form-dialog";
import { api, ApiError } from "@/lib/api-client";
import { POPULAR_STARTERS } from "@/lib/phase2-meta";
import type { AuditLogItem, Automation, HealthReadyResponse } from "@/lib/types";
import { formatRelativeDate, LANGUAGE_LABELS, ROLE_LABELS } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, Badge } from "@/components/ui/feedback";
import { EmptyState, Skeleton, StepProgress } from "@/components/ui/patterns";

const PHASE_STEPS = [
  { label: "Foundation & Workspaces" },
  { label: "Guided Builder & Templates" },
  { label: "Automation Engine" },
  { label: "Testing & Publishing" },
];

export default function DashboardPage() {
  const router = useRouter();
  const {
    user,
    activeWorkspace,
    workspaces,
    workspacesReady,
    refreshWorkspaces,
    setActiveWorkspaceId,
    updateOnboarding,
  } = useAuth();
  const [createOpen, setCreateOpen] = React.useState(false);
  const [health, setHealth] = React.useState<HealthReadyResponse | null>(null);
  const [healthError, setHealthError] = React.useState(false);
  const [activity, setActivity] = React.useState<AuditLogItem[]>([]);
  const [automations, setAutomations] = React.useState<Automation[]>([]);
  const [activityLoading, setActivityLoading] = React.useState(false);
  const [onboardingBusy, setOnboardingBusy] = React.useState(false);
  const [starterBusyKey, setStarterBusyKey] = React.useState<string | null>(null);
  const [starterError, setStarterError] = React.useState<string | null>(null);

  const handleQuickStart = async (templateKey: string, title: string) => {
    if (!activeWorkspace) {
      setCreateOpen(true);
      return;
    }
    setStarterBusyKey(templateKey);
    setStarterError(null);
    try {
      const created = await api.createAutomation(activeWorkspace.id, {
        name: `${activeWorkspace.name} — ${title}`.slice(0, 120),
        template_key: templateKey,
        creation_mode: "template",
        draft_step: 3,
      });
      router.push(`/automations/${created.id}/builder`);
    } catch (err) {
      setStarterError(
        err instanceof ApiError
          ? err.message
          : "Could not start that template right now. Please try again."
      );
    } finally {
      setStarterBusyKey(null);
    }
  };

  React.useEffect(() => {
    let active = true;
    api
      .healthReady()
      .then((res) => {
        if (active) {
          setHealth(res);
          setHealthError(false);
        }
      })
      .catch(() => {
        if (active) setHealthError(true);
      });
    return () => {
      active = false;
    };
  }, []);

  React.useEffect(() => {
    if (!activeWorkspace) {
      setActivity([]);
      setAutomations([]);
      return;
    }
    let active = true;
    setActivityLoading(true);
    Promise.all([
      api.getWorkspaceActivity(activeWorkspace.id, 8, 0).catch(() => null),
      api.listAutomations(activeWorkspace.id).catch(() => null),
    ])
      .then(([actRes, autoRes]) => {
        if (!active) return;
        setActivity(actRes?.items ?? []);
        setAutomations(autoRes ?? []);
      })
      .finally(() => {
        if (active) setActivityLoading(false);
      });
    return () => {
      active = false;
    };
  }, [activeWorkspace]);

  const showOnboarding =
    Boolean(user) && !user?.onboarding_completed_at && !user?.onboarding_dismissed_at;
  const hasWorkspace = workspaces.length > 0;
  const hasAutomation = automations.length > 0;
  const readyCount = automations.filter((a) => a.status === "ready_for_testing").length;

  const handleOnboarding = async (action: "complete" | "dismiss") => {
    setOnboardingBusy(true);
    try {
      await updateOnboarding(action);
    } finally {
      setOnboardingBusy(false);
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
        {/* Welcome Header */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="space-y-1">
            <Badge variant="accent">Phase 2 Active</Badge>
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
              Welcome, {user?.full_name.split(" ")[0]}
            </h1>
            <p className="text-sm sm:text-base text-muted-foreground">
              Tell us what you want to automate. We will guide you through building it.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link href="/automations/describe">
              <Button variant="outline">
                <MessageSquareText className="h-4 w-4" aria-hidden="true" />
                Describe what you want
              </Button>
            </Link>
            <Link href="/automations/new">
              <Button>
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                Guided Builder
              </Button>
            </Link>
          </div>
        </div>

        {/* First-Run Onboarding Checklist */}
        {showOnboarding ? (
          <Card className="border-primary/30 bg-primary/4">
            <CardHeader className="pb-3">
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <CardTitle className="text-lg">Quick start guide (3 easy steps)</CardTitle>
                  <CardDescription>
                    New to automation? Follow these three simple steps—no coding required.
                  </CardDescription>
                </div>
                <button
                  type="button"
                  onClick={() => handleOnboarding("dismiss")}
                  disabled={onboardingBusy}
                  aria-label="Dismiss quick start guide"
                  className="rounded-lg p-1.5 text-muted-foreground hover:bg-surface hover:text-foreground transition-colors cursor-pointer"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid gap-3 md:grid-cols-3">
                <div className="rounded-xl border border-border bg-surface p-4 space-y-2">
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    {hasWorkspace ? (
                      <CheckCircle2 className="h-4.5 w-4.5 text-success shrink-0" />
                    ) : (
                      <Circle className="h-4.5 w-4.5 text-primary shrink-0" />
                    )}
                    <span>1. Create a workspace</span>
                  </div>
                  <p className="text-xs text-muted-foreground leading-relaxed">
                    Keeps your business details, FAQs, and drafts completely private.
                  </p>
                  {!hasWorkspace ? (
                    <Button size="sm" onClick={() => setCreateOpen(true)}>
                      Create workspace
                    </Button>
                  ) : (
                    <Badge variant="success">Done</Badge>
                  )}
                </div>

                <div className="rounded-xl border border-border bg-surface p-4 space-y-2">
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    <LayoutTemplate className="h-4.5 w-4.5 text-primary shrink-0" />
                    <span>2. Explore 12 templates</span>
                  </div>
                  <p className="text-xs text-muted-foreground leading-relaxed">
                    Pick a ready-made starting point like Support, Sales, or Order Collection.
                  </p>
                  <Link href="/templates">
                    <Button variant="outline" size="sm">
                      Browse templates
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </Button>
                  </Link>
                </div>

                <div className="rounded-xl border border-border bg-surface p-4 space-y-2">
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    {hasAutomation ? (
                      <CheckCircle2 className="h-4.5 w-4.5 text-success shrink-0" />
                    ) : (
                      <Circle className="h-4.5 w-4.5 text-primary shrink-0" />
                    )}
                    <span>3. Build your first draft</span>
                  </div>
                  <p className="text-xs text-muted-foreground leading-relaxed">
                    Walk through plain-language steps and auto-save your first assistant draft.
                  </p>
                  <Link href="/automations/new">
                    <Button size="sm" variant={hasWorkspace ? "primary" : "outline"}>
                      Start Guided Builder
                    </Button>
                  </Link>
                </div>
              </div>

              {hasWorkspace && hasAutomation ? (
                <div className="flex justify-end pt-1">
                  <Button
                    variant="accent"
                    size="sm"
                    loading={onboardingBusy}
                    onClick={() => handleOnboarding("complete")}
                  >
                    Mark guide complete
                  </Button>
                </div>
              ) : null}
            </CardContent>
          </Card>
        ) : null}

        {/* Rollout progress */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Start in 1 click</CardTitle>
            <CardDescription>
              Tap a popular idea to open the Guided Builder ready to go—no setup headaches.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {starterError ? <Alert variant="danger">{starterError}</Alert> : null}
            <div className="grid gap-3 md:grid-cols-3">
              {POPULAR_STARTERS.map((s) => (
                <div
                  key={s.templateKey}
                  className="flex flex-col justify-between gap-3 rounded-xl border border-border bg-surface-muted/40 p-4"
                >
                  <div className="space-y-1.5">
                    <Badge variant="accent" className="w-fit">
                      {s.badge}
                    </Badge>
                    <p className="text-sm font-semibold text-foreground">{s.title}</p>
                    <p className="text-xs leading-relaxed text-muted-foreground">{s.subtitle}</p>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    loading={starterBusyKey === s.templateKey}
                    disabled={activeWorkspace?.role === "viewer"}
                    onClick={() => void handleQuickStart(s.templateKey, s.title)}
                  >
                    {activeWorkspace ? "Start this draft" : "Create workspace & start"}
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">MavroFlow build progress</CardTitle>
            <CardDescription>
              You are using Phase 2 (Onboarding, Guided Builder &amp; 12 Templates). Execution
              engine, live testing, and channel connections come in Phases 3–8.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <StepProgress steps={PHASE_STEPS} currentStep={2} />
          </CardContent>
        </Card>

        {!workspacesReady ? (
          <div className="space-y-4">
            <Skeleton className="h-36 w-full" />
            <div className="grid gap-4 md:grid-cols-3">
              <Skeleton className="h-32" />
              <Skeleton className="h-32" />
              <Skeleton className="h-32" />
            </div>
          </div>
        ) : !activeWorkspace ? (
          <div className="space-y-4">
            <EmptyState
              icon={<Building2 className="h-6 w-6" aria-hidden="true" />}
              title="Create your first business workspace"
              description="A workspace keeps one business's automations, FAQs, and settings completely private and separate. You can create multiple workspaces anytime."
              action={
                <Button size="lg" onClick={() => setCreateOpen(true)}>
                  <Plus className="h-4.5 w-4.5" aria-hidden="true" />
                  Create my first workspace
                </Button>
              }
            />
            <Card>
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Server className="h-4.5 w-4.5 text-accent" aria-hidden="true" />
                    <CardTitle className="text-base">System Health</CardTitle>
                  </div>
                  {healthError ? (
                    <Badge variant="danger">Unreachable</Badge>
                  ) : health?.status === "ready" ? (
                    <Badge variant="success">Ready</Badge>
                  ) : (
                    <Badge variant="neutral">Checking...</Badge>
                  )}
                </div>
                <CardDescription>
                  Database:{" "}
                  {healthError
                    ? "Could not connect to the backend."
                    : health
                    ? `${health.database} (${health.dialect})`
                    : "Checking server readiness..."}
                  {health?.dialect === "sqlite"
                    ? " — running on local SQLite fallback for development; Docker Compose uses PostgreSQL 16 + pgvector."
                    : ""}
                </CardDescription>
              </CardHeader>
            </Card>
          </div>
        ) : (
          <>
            {/* Live Workspace Overview */}
            <div className="grid gap-4 md:grid-cols-3">
              <Card>
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      Active Workspace
                    </span>
                    <Badge variant="primary">
                      {ROLE_LABELS[activeWorkspace.role] ?? activeWorkspace.role}
                    </Badge>
                  </div>
                  <CardTitle className="truncate">{activeWorkspace.name}</CardTitle>
                  <CardDescription>
                    {activeWorkspace.business_category || "No category selected yet"}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2 text-sm text-muted-foreground">
                  <div className="flex items-center gap-2">
                    <Globe className="h-4 w-4 text-primary" aria-hidden="true" />
                    <span>{LANGUAGE_LABELS[activeWorkspace.default_language]}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Users className="h-4 w-4 text-primary" aria-hidden="true" />
                    <span>
                      {activeWorkspace.member_count} member
                      {activeWorkspace.member_count === 1 ? "" : "s"} • {workspaces.length} total
                      workspace{workspaces.length === 1 ? "" : "s"}
                    </span>
                  </div>
                  <div className="pt-2">
                    <Link href="/workspaces">
                      <Button variant="outline" size="sm" className="w-full">
                        Manage workspaces
                      </Button>
                    </Link>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      Automations
                    </span>
                    <Badge variant="primary">{automations.length} saved</Badge>
                  </div>
                  <CardTitle>Your drafts</CardTitle>
                  <CardDescription>
                    {automations.length === 0
                      ? "No automations yet—start with a template or the Guided Builder."
                      : `${readyCount} marked Ready for Testing (Phase 4 simulator).`}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2 text-sm text-muted-foreground">
                  <div className="flex items-center gap-2">
                    <Bot className="h-4 w-4 text-primary" aria-hidden="true" />
                    <span>Rule Mode active — no paid AI key needed</span>
                  </div>
                  <div className="flex gap-2 pt-2">
                    <Link href="/automations" className="flex-1">
                      <Button variant="outline" size="sm" className="w-full">
                        Open list
                      </Button>
                    </Link>
                    <Link href="/templates" className="flex-1">
                      <Button variant="secondary" size="sm" className="w-full">
                        Templates
                      </Button>
                    </Link>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      System Health
                    </span>
                    {healthError ? (
                      <Badge variant="danger">Unreachable</Badge>
                    ) : health?.status === "ready" ? (
                      <Badge variant="success">Ready</Badge>
                    ) : (
                      <Badge variant="neutral">Checking...</Badge>
                    )}
                  </div>
                  <CardTitle>Backend &amp; Database</CardTitle>
                  <CardDescription>
                    Live status read directly from the MavroFlow server.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2 text-sm text-muted-foreground">
                  <div className="flex items-center gap-2">
                    <Server className="h-4 w-4 text-accent" aria-hidden="true" />
                    <span>
                      Database:{" "}
                      {healthError
                        ? "Could not connect"
                        : health
                        ? `${health.database} (${health.dialect})`
                        : "Checking..."}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="h-4 w-4 text-accent" aria-hidden="true" />
                    <span>Workspace isolation enforced</span>
                  </div>
                </CardContent>
              </Card>
            </div>

            {activeWorkspace.description ? (
              <Alert variant="info" title={`About ${activeWorkspace.name}`}>
                {activeWorkspace.description}
              </Alert>
            ) : null}

            {/* Real Audit Activity Feed */}
            <Card>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Activity className="h-5 w-5 text-primary" aria-hidden="true" />
                  <CardTitle>Recent workspace activity</CardTitle>
                </div>
                <CardDescription>
                  Every real account, workspace, and draft change saved in {activeWorkspace.name}.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {activityLoading ? (
                  <div className="space-y-2.5">
                    <Skeleton className="h-12 w-full" />
                    <Skeleton className="h-12 w-full" />
                  </div>
                ) : activity.length === 0 ? (
                  <p className="text-sm text-muted-foreground py-4">
                    No activity recorded yet for this workspace.
                  </p>
                ) : (
                  <ul className="divide-y divide-border">
                    {activity.map((item) => (
                      <li
                        key={item.id}
                        className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between"
                      >
                        <div className="flex items-start gap-2.5">
                          <CheckCircle2
                            className="mt-0.5 h-4 w-4 shrink-0 text-accent"
                            aria-hidden="true"
                          />
                          <div>
                            <p className="text-sm font-medium text-foreground">{item.summary}</p>
                            <p className="text-xs text-muted-foreground">{item.action}</p>
                          </div>
                        </div>
                        <span className="text-xs text-muted-foreground pl-6 sm:pl-0 whitespace-nowrap">
                          {formatRelativeDate(item.created_at)}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </motion.div>

      <WorkspaceFormDialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        onSaved={async (created) => {
          await refreshWorkspaces();
          setActiveWorkspaceId(created.id);
        }}
      />
    </AppShell>
  );
}
