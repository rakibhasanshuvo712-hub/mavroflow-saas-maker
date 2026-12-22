"use client";

import * as React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Activity,
  Building2,
  CheckCircle2,
  Globe,
  Plus,
  Server,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAuth } from "@/components/providers/auth-provider";
import { WorkspaceFormDialog } from "@/components/workspace/workspace-form-dialog";
import { api } from "@/lib/api-client";
import type { AuditLogItem, HealthReadyResponse } from "@/lib/types";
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
  const { user, activeWorkspace, workspaces, refreshWorkspaces, setActiveWorkspaceId } = useAuth();
  const [createOpen, setCreateOpen] = React.useState(false);
  const [health, setHealth] = React.useState<HealthReadyResponse | null>(null);
  const [healthError, setHealthError] = React.useState(false);
  const [activity, setActivity] = React.useState<AuditLogItem[]>([]);
  const [activityLoading, setActivityLoading] = React.useState(false);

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
      return;
    }
    let active = true;
    setActivityLoading(true);
    api
      .getWorkspaceActivity(activeWorkspace.id, 8, 0)
      .then((res) => {
        if (active) setActivity(res.items);
      })
      .catch(() => {
        if (active) setActivity([]);
      })
      .finally(() => {
        if (active) setActivityLoading(false);
      });
    return () => {
      active = false;
    };
  }, [activeWorkspace]);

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
            <Badge variant="accent">Phase 1 Active</Badge>
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
              Welcome, {user?.full_name.split(" ")[0]}
            </h1>
            <p className="text-sm sm:text-base text-muted-foreground">
              Manage your private business workspaces and account preferences here.
            </p>
          </div>
          <Button onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            New workspace
          </Button>
        </div>

        {/* Rollout progress */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">MavroFlow build progress</CardTitle>
            <CardDescription>
              We are shipping MavroFlow honestly one phase at a time. You are using Phase 1 today.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <StepProgress steps={PHASE_STEPS} currentStep={1} />
          </CardContent>
        </Card>

        {!activeWorkspace ? (
          <div className="space-y-4">
            <EmptyState
              icon={<Building2 className="h-6 w-6" aria-hidden="true" />}
              title="Create your first business workspace"
              description="A workspace keeps one business's future automations, FAQs, and settings completely private and separate. You can create multiple workspaces anytime."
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
                  <CardTitle>Backend & Database</CardTitle>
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
                  {health?.dialect === "sqlite" ? (
                    <p className="text-xs text-muted-foreground pt-1">
                      Running on local SQLite fallback for development. Docker Compose uses
                      PostgreSQL 16 + pgvector.
                    </p>
                  ) : null}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                      Coming Next
                    </span>
                    <Badge variant="warning">Phase 2</Badge>
                  </div>
                  <CardTitle>Guided Automation Builder</CardTitle>
                  <CardDescription>
                    Step-by-step wizard and 12 ready-to-use business templates are planned next.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2 text-sm text-muted-foreground">
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-warning" aria-hidden="true" />
                    <span>No automations exist yet in Phase 1</span>
                  </div>
                  <p className="text-xs leading-relaxed">
                    Once Phase 2 launches, you will build, test, and manage your assistants right
                    from this home screen.
                  </p>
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
                  Every real account and workspace change saved in {activeWorkspace.name}.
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
