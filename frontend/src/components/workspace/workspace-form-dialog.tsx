"use client";

import * as React from "react";
import { api, ApiError } from "@/lib/api-client";
import type { LanguageCode, Workspace } from "@/lib/types";
import { BUSINESS_CATEGORIES, COMMON_TIMEZONES } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Alert } from "@/components/ui/feedback";
import { Input, Label, Select, Textarea } from "@/components/ui/input";

interface WorkspaceFormDialogProps {
  open: boolean;
  onClose: () => void;
  workspace?: Workspace | null;
  onSaved: (workspace: Workspace) => void;
}

export function WorkspaceFormDialog({
  open,
  onClose,
  workspace = null,
  onSaved,
}: WorkspaceFormDialogProps) {
  const isEditing = Boolean(workspace);
  const [name, setName] = React.useState("");
  const [category, setCategory] = React.useState<string>("");
  const [description, setDescription] = React.useState("");
  const [language, setLanguage] = React.useState<LanguageCode>("en");
  const [timezone, setTimezone] = React.useState("UTC");
  const [websiteUrl, setWebsiteUrl] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  React.useEffect(() => {
    if (!open) return;
    setError(null);
    if (workspace) {
      setName(workspace.name);
      setCategory(workspace.business_category ?? "");
      setDescription(workspace.description ?? "");
      setLanguage(workspace.default_language);
      setTimezone(workspace.timezone);
      setWebsiteUrl(workspace.website_url ?? "");
    } else {
      setName("");
      setCategory("");
      setDescription("");
      setLanguage("en");
      try {
        const guess = Intl.DateTimeFormat().resolvedOptions().timeZone;
        setTimezone(COMMON_TIMEZONES.some((t) => t.value === guess) ? guess : "UTC");
      } catch {
        setTimezone("UTC");
      }
      setWebsiteUrl("");
    }
  }, [open, workspace]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (name.trim().length < 2) {
      setError("Please give your business workspace a name (at least 2 characters).");
      return;
    }
    setSubmitting(true);
    try {
      const payload = {
        name: name.trim(),
        business_category: category || null,
        description: description.trim() || null,
        default_language: language,
        timezone,
        website_url: websiteUrl.trim() || null,
      };
      const saved = isEditing && workspace
        ? await api.updateWorkspace(workspace.id, payload)
        : await api.createWorkspace(payload);
      onSaved(saved);
      onClose();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "We couldn't save your workspace right now. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEditing ? "Edit business workspace" : "Create your business workspace"}
      description={
        isEditing
          ? "Update the plain-language details for this business. Each workspace stays completely private."
          : "A workspace keeps one business's future automations, knowledge, and settings completely separate from everything else."
      }
    >
      <form onSubmit={handleSubmit} className="space-y-3.5">
        {error ? (
          <Alert variant="danger" title="Please check this detail">
            {error}
          </Alert>
        ) : null}

        <div className="space-y-1.5">
          <Label htmlFor="ws-name">Business name</Label>
          <Input
            id="ws-name"
            placeholder="e.g., Green Leaf Bakery"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="ws-category">Business type (optional)</Label>
            <Select
              id="ws-category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="">Choose a category...</option>
              {BUSINESS_CATEGORIES.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="ws-language">Preferred language</Label>
            <Select
              id="ws-language"
              value={language}
              onChange={(e) => setLanguage(e.target.value as LanguageCode)}
            >
              <option value="en">English</option>
              <option value="bn">Bangla (বাংলা)</option>
              <option value="both">Both English & Bangla</option>
            </Select>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="ws-timezone">Timezone</Label>
            <Select
              id="ws-timezone"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
            >
              {COMMON_TIMEZONES.map((tz) => (
                <option key={tz.value} value={tz.value}>
                  {tz.label}
                </option>
              ))}
            </Select>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="ws-website">Website link (optional)</Label>
            <Input
              id="ws-website"
              type="url"
              placeholder="https://yourbusiness.com"
              value={websiteUrl}
              onChange={(e) => setWebsiteUrl(e.target.value)}
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="ws-desc">Short description (optional)</Label>
          <Textarea
            id="ws-desc"
            className="min-h-[76px]"
            placeholder="Tell us in one or two sentences what your business sells or helps people with."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>

        <div className="flex flex-wrap justify-end gap-2.5 pt-2">
          <Button variant="outline" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            {isEditing ? "Save changes" : "Create workspace"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
