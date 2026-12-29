"use client";

import * as React from "react";
import { History, ListChecks, RefreshCw, ShoppingBag, Users } from "lucide-react";
import { api, ApiError } from "@/lib/api-client";
import type {
  AutomationVersion,
  LeadRecord,
  OrderRecord,
  WorkflowRunDetail,
  WorkflowRunSummary,
} from "@/lib/types";
import { formatRelativeDate } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, Badge } from "@/components/ui/feedback";

type TabKey = "runs" | "versions" | "records";

const RUN_BADGE: Record<string, "success" | "warning" | "danger" | "neutral"> = {
  completed: "success",
  escalated: "warning",
  failed: "danger",
  timed_out: "danger",
  running: "neutral",
  queued: "neutral",
};

export function VersionsAndRunsPanel({
  workspaceId,
  automationId,
  refreshKey,
}: {
  workspaceId: string;
  automationId: string;
  refreshKey: number;
}) {
  const [tab, setTab] = React.useState<TabKey>("runs");
  const [versions, setVersions] = React.useState<AutomationVersion[]>([]);
  const [runs, setRuns] = React.useState<WorkflowRunSummary[]>([]);
  const [leads, setLeads] = React.useState<LeadRecord[]>([]);
  const [orders, setOrders] = React.useState<OrderRecord[]>([]);
  const [selectedRun, setSelectedRun] = React.useState<WorkflowRunDetail | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const loadAll = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [verRes, runRes, leadRes, orderRes] = await Promise.all([
        api.listVersions(workspaceId, automationId),
        api.listRuns(workspaceId, automationId, 15),
        api.listLeads(workspaceId, 20),
        api.listOrders(workspaceId, 20),
      ]);
      setVersions(verRes);
      setRuns(runRes);
      setLeads(leadRes.filter((l) => l.automation_id === automationId));
      setOrders(orderRes.filter((o) => o.automation_id === automationId));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load history right now.");
    } finally {
      setLoading(false);
    }
  }, [workspaceId, automationId]);

  React.useEffect(() => {
    void loadAll();
  }, [loadAll, refreshKey]);

  const openRunDetail = async (runId: string) => {
    if (selectedRun?.id === runId) {
      setSelectedRun(null);
      return;
    }
    try {
      const detail = await api.getRunDetail(workspaceId, automationId, runId);
      setSelectedRun(detail);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load step trace.");
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <CardTitle className="text-lg">Activity, Versions &amp; Captured Records</CardTitle>
          <CardDescription>
            Real execution logs, saved version snapshots, and simulated or live leads/orders.
          </CardDescription>
        </div>
        <Button variant="outline" size="sm" loading={loading} onClick={() => void loadAll()}>
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          Refresh
        </Button>
      </CardHeader>
      <CardContent className="space-y-4">
        {error ? <Alert variant="danger">{error}</Alert> : null}

        <div className="flex flex-wrap gap-2">
          <Button
            variant={tab === "runs" ? "primary" : "outline"}
            size="sm"
            onClick={() => setTab("runs")}
          >
            <ListChecks className="h-3.5 w-3.5" aria-hidden="true" />
            Test &amp; Run History ({runs.length})
          </Button>
          <Button
            variant={tab === "versions" ? "primary" : "outline"}
            size="sm"
            onClick={() => setTab("versions")}
          >
            <History className="h-3.5 w-3.5" aria-hidden="true" />
            Versions ({versions.length})
          </Button>
          <Button
            variant={tab === "records" ? "primary" : "outline"}
            size="sm"
            onClick={() => setTab("records")}
          >
            <ShoppingBag className="h-3.5 w-3.5" aria-hidden="true" />
            Leads &amp; Orders ({leads.length + orders.length})
          </Button>
        </div>

        {tab === "runs" ? (
          runs.length === 0 ? (
            <p className="rounded-xl border border-dashed border-border py-8 text-center text-sm text-muted-foreground">
              No runs yet. Try a sample message in Step 7 to see live step-by-step logs here.
            </p>
          ) : (
            <div className="space-y-2.5">
              {runs.map((run) => {
                const open = selectedRun?.id === run.id;
                const inputMsg = String(run.input_payload?.message || "(scheduled / no message)");
                return (
                  <div key={run.id} className="rounded-xl border border-border overflow-hidden">
                    <button
                      type="button"
                      onClick={() => void openRunDetail(run.id)}
                      className="flex w-full flex-wrap items-center justify-between gap-2 px-4 py-3 text-left hover:bg-surface-muted/50 transition-colors cursor-pointer"
                    >
                      <div className="min-w-0 space-y-0.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge variant={RUN_BADGE[run.status] ?? "neutral"}>{run.status}</Badge>
                          <Badge variant={run.is_simulation ? "accent" : "primary"}>
                            {run.is_simulation ? "Simulated" : "Rule Run"}
                          </Badge>
                          <span className="text-xs text-muted-foreground">
                            {run.step_count} steps • {formatRelativeDate(run.started_at)}
                          </span>
                        </div>
                        <p className="truncate text-sm font-medium text-foreground">{inputMsg}</p>
                      </div>
                      <span className="text-xs font-medium text-primary">
                        {open ? "Hide trace" : "View trace"}
                      </span>
                    </button>
                    {open && selectedRun ? (
                      <div className="border-t border-border bg-surface-muted/35 p-4 space-y-2 text-xs">
                        <p className="text-foreground">
                          <strong>Reply:</strong>{" "}
                          {String(selectedRun.output_payload?.reply || "—")}
                        </p>
                        <ol className="space-y-1.5 pt-1">
                          {selectedRun.step_logs.map((log, i) => (
                            <li key={log.id} className="flex items-start justify-between gap-2">
                              <span className="text-muted-foreground">
                                <strong className="text-foreground">{i + 1}.</strong> [{log.status}]{" "}
                                {log.plain_explanation}
                              </span>
                              <span className="shrink-0 text-[11px] text-muted-foreground">
                                {log.duration_ms}ms
                              </span>
                            </li>
                          ))}
                        </ol>
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>
          )
        ) : null}

        {tab === "versions" ? (
          versions.length === 0 ? (
            <p className="rounded-xl border border-dashed border-border py-8 text-center text-sm text-muted-foreground">
              No saved versions yet. Test your assistant in Step 7 and click{" "}
              <strong>Save Validated Version</strong>.
            </p>
          ) : (
            <div className="space-y-2.5">
              {versions.map((ver) => (
                <div
                  key={ver.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border px-4 py-3"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="primary">v{ver.version_number}</Badge>
                      <Badge variant={ver.is_live_published ? "success" : "warning"}>
                        {ver.is_live_published
                          ? "Live Published"
                          : "Saved snapshot (not live yet)"}
                      </Badge>
                    </div>
                    <p className="mt-1 text-sm font-medium text-foreground">{ver.change_summary}</p>
                  </div>
                  <span className="text-xs text-muted-foreground">
                    {formatRelativeDate(ver.created_at)}
                  </span>
                </div>
              ))}
            </div>
          )
        ) : null}

        {tab === "records" ? (
          leads.length === 0 && orders.length === 0 ? (
            <p className="rounded-xl border border-dashed border-border py-8 text-center text-sm text-muted-foreground">
              No leads or orders captured yet. Try completing an order flow inside Step 7!
            </p>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <p className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  <ShoppingBag className="h-3.5 w-3.5" aria-hidden="true" />
                  Orders ({orders.length})
                </p>
                {orders.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No orders yet.</p>
                ) : (
                  orders.map((o) => (
                    <div key={o.id} className="rounded-xl border border-border p-3 text-xs space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-foreground">{o.order_code}</span>
                        <Badge variant={o.is_simulation ? "accent" : "success"}>
                          {o.is_simulation ? "Simulated" : o.status}
                        </Badge>
                      </div>
                      <p className="text-muted-foreground">
                        {o.customer_name} • {o.customer_contact || "No contact"}
                      </p>
                    </div>
                  ))
                )}
              </div>

              <div className="space-y-2">
                <p className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  <Users className="h-3.5 w-3.5" aria-hidden="true" />
                  Leads ({leads.length})
                </p>
                {leads.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No leads yet.</p>
                ) : (
                  leads.map((l) => (
                    <div key={l.id} className="rounded-xl border border-border p-3 text-xs space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-foreground">{l.full_name}</span>
                        <Badge variant={l.is_simulation ? "accent" : "success"}>
                          {l.is_simulation ? "Simulated" : l.status}
                        </Badge>
                      </div>
                      <p className="text-muted-foreground">
                        {l.phone || l.email || "No contact saved"}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )
        ) : null}
      </CardContent>
    </Card>
  );
}
