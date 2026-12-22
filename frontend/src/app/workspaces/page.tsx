"use client";

import * as React from "react";
import { motion } from "framer-motion";
import {
  Building2,
  Check,
  ExternalLink,
  Globe,
  Pencil,
  Plus,
  Trash2,
  Users,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAuth } from "@/components/providers/auth-provider";
import { WorkspaceFormDialog } from "@/components/workspace/workspace-form-dialog";
import { api, ApiError } from "@/lib/api-client";
import type { Workspace } from "@/lib/types";
import { LANGUAGE_LABELS, ROLE_LABELS } from "@/lib/utils";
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
import { Input, Label } from "@/components/ui/input";
import { EmptyState } from "@/components/ui/patterns";

export default function WorkspacesPage() {
  const { workspaces, activeWorkspace, setActiveWorkspaceId, refreshWorkspaces } = useAuth();
  const [formOpen, setFormOpen] = React.useState(false);
  const [editing, setEditing] = React.useState<Workspace | null>(null);
  const [deleting, setDeleting] = React.useState<Workspace | null>(null);
  const [confirmName, setConfirmName] = React.useState("");
  const [deleteError, setDeleteError] = React.useState<string | null>(null);
  const [deleteLoading, setDeleteLoading] = React.useState(false);
  const [statusMessage, setStatusMessage] = React.useState<string | null>(null);

  const openCreate = () => {
    setEditing(null);
    setFormOpen(true);
  };

  const openEdit = (ws: Workspace) => {
    setEditing(ws);
    setFormOpen(true);
  };

  const openDelete = (ws: Workspace) => {
    setDeleting(ws);
    setConfirmName("");
    setDeleteError(null);
  };

  const handleDelete = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!deleting) return;
    setDeleteError(null);
    setDeleteLoading(true);
    try {
      const res = await api.deleteWorkspace(deleting.id, confirmName);
      setStatusMessage(res.message);
      setDeleting(null);
      await refreshWorkspaces();
    } catch (err) {
      setDeleteError(
        err instanceof ApiError
          ? err.message
          : "We couldn't delete that workspace right now. Please try again."
      );
    } finally {
      setDeleteLoading(false);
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
            <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Business workspaces</h1>
            <p className="text-sm sm:text-base text-muted-foreground">
              Keep each shop, brand, or client completely separate inside its own private workspace.
            </p>
          </div>
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            New workspace
          </Button>
        </div>

        {statusMessage ? (
          <Alert variant="success" title="Done">
            {statusMessage}
          </Alert>
        ) : null}

        {workspaces.length === 0 ? (
          <EmptyState
            icon={<Building2 className="h-6 w-6" aria-hidden="true" />}
            title="No business workspaces yet"
            description="Create a workspace to give your business its own private space in MavroFlow. You can add more workspaces anytime."
            action={
              <Button size="lg" onClick={openCreate}>
                <Plus className="h-4.5 w-4.5" aria-hidden="true" />
                Create your first workspace
              </Button>
            }
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {workspaces.map((ws) => {
              const isActive = ws.id === activeWorkspace?.id;
              const canEdit = ws.role === "owner" || ws.role === "admin";
              const canDelete = ws.role === "owner";

              return (
                <Card
                  key={ws.id}
                  className={isActive ? "border-primary/60 ring-1 ring-primary/15" : undefined}
                >
                  <CardHeader>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        {isActive ? <Badge variant="success">Active</Badge> : null}
                        <Badge variant="neutral">{ROLE_LABELS[ws.role] ?? ws.role}</Badge>
                      </div>
                      <span className="text-xs text-muted-foreground">{ws.timezone}</span>
                    </div>
                    <CardTitle className="mt-1">{ws.name}</CardTitle>
                    <CardDescription>
                      {ws.description ||
                        ws.business_category ||
                        "No description added yet. Click Edit to add a quick summary."}
                    </CardDescription>
                  </CardHeader>

                  <CardContent className="space-y-2 text-sm text-muted-foreground">
                    {ws.business_category ? (
                      <div className="flex items-center gap-2">
                        <Building2 className="h-4 w-4 text-primary" aria-hidden="true" />
                        <span>{ws.business_category}</span>
                      </div>
                    ) : null}
                    <div className="flex items-center gap-2">
                      <Globe className="h-4 w-4 text-primary" aria-hidden="true" />
                      <span>{LANGUAGE_LABELS[ws.default_language]}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Users className="h-4 w-4 text-primary" aria-hidden="true" />
                      <span>
                        {ws.member_count} member{ws.member_count === 1 ? "" : "s"}
                      </span>
                    </div>
                    {ws.website_url ? (
                      <div className="flex items-center gap-2">
                        <ExternalLink className="h-4 w-4 text-primary" aria-hidden="true" />
                        <a
                          href={ws.website_url}
                          target="_blank"
                          rel="noreferrer"
                          className="truncate text-primary hover:underline"
                        >
                          {ws.website_url}
                        </a>
                      </div>
                    ) : null}
                  </CardContent>

                  <CardFooter className="justify-between">
                    <div>
                      {isActive ? (
                        <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-success">
                          <Check className="h-4 w-4" aria-hidden="true" />
                          Selected workspace
                        </span>
                      ) : (
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => {
                            setActiveWorkspaceId(ws.id);
                            setStatusMessage(`Switched active workspace to "${ws.name}".`);
                          }}
                        >
                          Switch to this
                        </Button>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      {canEdit ? (
                        <Button variant="outline" size="sm" onClick={() => openEdit(ws)}>
                          <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                          Edit
                        </Button>
                      ) : null}
                      {canDelete ? (
                        <Button
                          variant="ghost"
                          size="sm"
                          className="text-danger hover:bg-danger-soft hover:text-danger"
                          onClick={() => openDelete(ws)}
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

      <WorkspaceFormDialog
        open={formOpen}
        onClose={() => setFormOpen(false)}
        workspace={editing}
        onSaved={async (saved) => {
          await refreshWorkspaces();
          if (!editing) {
            setActiveWorkspaceId(saved.id);
            setStatusMessage(`Created workspace "${saved.name}".`);
          } else {
            setStatusMessage(`Updated workspace "${saved.name}".`);
          }
        }}
      />

      <Dialog
        open={Boolean(deleting)}
        onClose={() => setDeleting(null)}
        title="Delete workspace permanently?"
        description={
          deleting
            ? `This will permanently delete "${deleting.name}" and its workspace activity logs. This action cannot be undone.`
            : undefined
        }
      >
        <form onSubmit={handleDelete} className="space-y-4">
          {deleteError ? (
            <Alert variant="danger" title="Couldn't delete workspace">
              {deleteError}
            </Alert>
          ) : null}
          <div className="space-y-1.5">
            <Label htmlFor="confirm-ws-name">
              Type <span className="font-bold">{deleting?.name}</span> to confirm
            </Label>
            <Input
              id="confirm-ws-name"
              placeholder={deleting?.name}
              value={confirmName}
              onChange={(e) => setConfirmName(e.target.value)}
              required
            />
          </div>
          <div className="flex flex-wrap justify-end gap-2.5 pt-2">
            <Button variant="outline" onClick={() => setDeleting(null)} disabled={deleteLoading}>
              Cancel
            </Button>
            <Button
              type="submit"
              variant="danger"
              loading={deleteLoading}
              disabled={!deleting || confirmName.trim() !== deleting.name.trim()}
            >
              Delete workspace
            </Button>
          </div>
        </form>
      </Dialog>
    </AppShell>
  );
}
