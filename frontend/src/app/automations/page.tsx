"use client";

import * as React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Bot,
  Copy,
  MessageSquareText,
  Pencil,
  Plus,
  Sparkles,
  Trash2,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAuth } from "@/components/providers/auth-provider";
import { api, ApiError } from "@/lib/api-client";
import { CHANNEL_LABEL_MAP, GOAL_LABEL_MAP, STATUS_META } from "@/lib/phase2-meta";
import type { Automation } from "@/lib/types";
import { formatRelativeDate } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Alert, Badge } from "@/components/ui/feedback";
import { EmptyState, Skeleton } from "@/components/ui/patterns";

export default function AutomationsPage() {
  const { activeWorkspace } = useAuth();
  const [automations, setAutomations] = React.useState<Automation[]>([]);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [notice, setNotice] = React.useState<string | null>(null);
  const [duplicatingId, setDuplicatingId] = React.useState<string | null>(null);
  const [deleting, setDeleting] = React.useState<Automation | null>(null);
  const [deleteBusy, setDeleteBusy] = React.useState(false);

  const loadList = React.useCallback(async () => {
    if (!activeWorkspace) {
      setAutomations([]);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const list = await api.listAutomations(activeWorkspace.id);
      setAutomations(list);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not load your automations right now."
      );
    } finally {
      setLoading(false);
    }
  }, [activeWorkspace]);

  React.useEffect(() => {
    void loadList();
  }, [loadList]);

  const canEdit = activeWorkspace && activeWorkspace.role !== "viewer";
  const canDelete =
    activeWorkspace && (activeWorkspace.role === "owner" || activeWorkspace.role === "admin");

  const handleDuplicate = async (item: Automation) => {
    if (!activeWorkspace) return;
    setDuplicatingId(item.id);
    setNotice(null);
    setError(null);
    try {
      const copy = await api.duplicateAutomation(activeWorkspace.id, item.id);
      setNotice(`Created "${copy.name}".`);
      await loadList();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not duplicate this draft.");
    } finally {
      setDuplicatingId(null);
    }
  };

  const handleDelete = async () => {
    if (!activeWorkspace || !deleting) return;
    setDeleteBusy(true);
    setNotice(null);
    setError(null);
    try {
      const res = await api.deleteAutomation(activeWorkspace.id, deleting.id);
      setNotice(res.message);
      setDeleting(null);
      await loadList();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete this draft.");
    } finally {
      setDeleteBusy(false);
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
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="space-y-1">
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Automations</h1>
            <p className="text-sm sm:text-base text-muted-foreground">
              {activeWorkspace
                ? `Manage your saved drafts inside ${activeWorkspace.name}.`
                : "Create a business workspace first to start building automations."}
            </p>
          </div>
          {canEdit ? (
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
          ) : null}
        </div>

        <Alert variant="info" title="Phase 4 Active: Build, Validate &amp; Test">
          Build drafts, run safety validation checks, chat in the <strong>Step 7 Rule Mode
          sandbox</strong>, and save immutable version snapshots. Live channel connections
          (Website Widget, Meta, WhatsApp, Email) arrive in <strong>Phases 5, 7–8</strong>.
        </Alert>

        {notice ? <Alert variant="success">{notice}</Alert> : null}
        {error ? <Alert variant="danger">{error}</Alert> : null}

        {!activeWorkspace ? (
          <EmptyState
            icon={<Bot className="h-6 w-6" aria-hidden="true" />}
            title="No workspace selected"
            description="Create a business workspace first so your automations stay cleanly separated."
            action={
              <Link href="/workspaces">
                <Button size="lg">Go to Workspaces</Button>
              </Link>
            }
          />
        ) : loading ? (
          <div className="grid gap-4 md:grid-cols-2">
            <Skeleton className="h-44" />
            <Skeleton className="h-44" />
          </div>
        ) : automations.length === 0 ? (
          <EmptyState
            icon={<Bot className="h-6 w-6" aria-hidden="true" />}
            title="No automation drafts yet"
            description="Start with our beginner-friendly Guided Builder, describe what you want in plain words, or pick from 12 ready-made templates."
            action={
              <div className="flex flex-wrap justify-center gap-2.5">
                <Link href="/automations/new">
                  <Button size="lg">
                    <Plus className="h-4.5 w-4.5" aria-hidden="true" />
                    Create with Guided Builder
                  </Button>
                </Link>
                <Link href="/templates">
                  <Button variant="outline" size="lg">
                    Browse 12 templates
                  </Button>
                </Link>
              </div>
            }
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {automations.map((item) => {
              const status = STATUS_META[item.status];
              return (
                <Card key={item.id} className="flex flex-col">
                  <CardHeader className="flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={status.variant}>{status.label}</Badge>
                        <Badge variant="primary">{GOAL_LABEL_MAP[item.goal]}</Badge>
                      </div>
                      <span className="text-xs text-muted-foreground">
                        Step {Math.min(item.draft_step, 7)} of 7 • rev {item.revision}
                      </span>
                    </div>
                    <CardTitle className="mt-1">{item.name}</CardTitle>
                    <CardDescription>
                      {item.description || "Custom automation draft."}
                    </CardDescription>
                    <div className="flex flex-wrap gap-1.5 pt-2">
                      {item.channels.map((ch) => (
                        <Badge key={ch} variant="neutral">
                          {CHANNEL_LABEL_MAP[ch]}
                        </Badge>
                      ))}
                    </div>
                  </CardHeader>

                  <CardContent className="pt-0 text-xs text-muted-foreground">
                    {item.missing_items.length > 0 ? (
                      <p className="text-warning font-medium">
                        {item.missing_items.length} detail
                        {item.missing_items.length === 1 ? "" : "s"} left before testing
                      </p>
                    ) : (
                      <p className="text-success font-medium">
                        Ready to test in Step 7 sandbox
                      </p>
                    )}
                    <p className="mt-1">Updated {formatRelativeDate(item.updated_at)}</p>
                  </CardContent>

                  <CardFooter className="justify-between">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link href={`/automations/${item.id}/builder`}>
                        <Button size="sm" variant="primary">
                          <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                          {canEdit ? "Open builder" : "View draft"}
                        </Button>
                      </Link>
                      <Link href={`/automations/${item.id}/builder?step=7`}>
                        <Button size="sm" variant="outline">
                          <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                          Test
                        </Button>
                      </Link>
                    </div>
                    <div className="flex items-center gap-1.5">
                      {canEdit ? (
                        <Button
                          variant="outline"
                          size="sm"
                          loading={duplicatingId === item.id}
                          onClick={() => handleDuplicate(item)}
                        >
                          <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                          Duplicate
                        </Button>
                      ) : null}
                      {canDelete ? (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-danger hover:bg-danger-soft hover:text-danger"
                          onClick={() => setDeleting(item)}
                        >
                          <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                          Delete
                        </Button>
                      ) : null}
                    </div>
                  </CardFooter>
                </Card>
              );
            })}
          </div>
        )}
      </motion.div>

      <Dialog
        open={Boolean(deleting)}
        onClose={() => setDeleting(null)}
        title="Delete automation draft?"
        description={
          deleting
            ? `This will permanently delete "${deleting.name}" from ${activeWorkspace?.name}.`
            : undefined
        }
      >
        <div className="flex justify-end gap-2.5">
          <Button variant="outline" onClick={() => setDeleting(null)} disabled={deleteBusy}>
            Cancel
          </Button>
          <Button variant="danger" loading={deleteBusy} onClick={handleDelete}>
            Delete draft
          </Button>
        </div>
      </Dialog>
    </AppShell>
  );
}
