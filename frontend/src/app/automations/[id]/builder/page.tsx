"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Copy,
  Pause,
  Pencil,
  Play,
  Redo2,
  Save,
  ShieldCheck,
  TriangleAlert,
  Undo2,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { TestSimulator } from "@/components/builder/test-simulator";
import { VersionsAndRunsPanel } from "@/components/builder/versions-and-runs";
import { useAuth } from "@/components/providers/auth-provider";
import { api, ApiError } from "@/lib/api-client";
import {
  CAPABILITY_OPTIONS,
  CHANNEL_LABEL_MAP,
  CHANNEL_OPTIONS,
  GOAL_OPTIONS,
  LENGTH_OPTIONS,
  SAMPLE_BUSINESS_INFO,
  STATUS_META,
  TONE_OPTIONS,
} from "@/lib/phase2-meta";
import type {
  Automation,
  BusinessInfo,
  CapabilityKey,
  ChannelKey,
  GoalKey,
  LanguageCode,
  Personality,
} from "@/lib/types";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Alert, Badge } from "@/components/ui/feedback";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Skeleton, StepProgress } from "@/components/ui/patterns";

const WIZARD_STEPS = [
  { label: "Goal" },
  { label: "Channels" },
  { label: "Business info" },
  { label: "Capabilities" },
  { label: "Personality" },
  { label: "Review" },
  { label: "Test" },
];

const STEP_TIPS: Record<number, string> = {
  1: "Simple tip: Pick the main job you want help with. You can change it anytime.",
  2: "Simple tip: Choose where customers message you—connections happen later when you're ready.",
  3: "Simple tip: Write in everyday words, or tap “Insert sample example” to try it fast.",
  4: "Simple tip: Check only the things you want your assistant to do.",
  5: "Simple tip: Pick how friendly you want replies to sound and choose English, Bangla, or both.",
  6: "Simple tip: Read the numbered summary below, then tap Save & Test to try chatting safely.",
  7: "Simple tip: Try sample buttons or type your own message—see what happened, why, and what comes next.",
};

interface DraftSnapshot {
  name: string;
  goal: GoalKey;
  channels: ChannelKey[];
  business_info: BusinessInfo;
  capabilities: CapabilityKey[];
  personality: Personality;
}

function toSnapshot(a: Automation): DraftSnapshot {
  return {
    name: a.name,
    goal: a.goal,
    channels: [...a.channels],
    business_info: { ...a.business_info },
    capabilities: [...a.capabilities],
    personality: { ...a.personality },
  };
}

export default function GuidedBuilderPage() {
  const params = useParams<{ id: string }>();
  const automationId = params.id;
  const { activeWorkspace } = useAuth();

  const [record, setRecord] = React.useState<Automation | null>(null);
  const [draft, setDraft] = React.useState<DraftSnapshot | null>(null);
  const [history, setHistory] = React.useState<DraftSnapshot[]>([]);
  const [future, setFuture] = React.useState<DraftSnapshot[]>([]);
  const [step, setStep] = React.useState(1);
  const [loading, setLoading] = React.useState(true);
  const [saveState, setSaveState] = React.useState<"idle" | "saving" | "saved" | "error">("idle");
  const [error, setError] = React.useState<string | null>(null);
  const [notice, setNotice] = React.useState<string | null>(null);
  const [copiedSummary, setCopiedSummary] = React.useState(false);
  const [dirty, setDirty] = React.useState(false);
  const [historyRefresh, setHistoryRefresh] = React.useState(0);
  const [togglingPause, setTogglingPause] = React.useState(false);

  const canEdit = Boolean(activeWorkspace && activeWorkspace.role !== "viewer");

  React.useEffect(() => {
    if (!activeWorkspace || !automationId) return;
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getAutomation(activeWorkspace.id, automationId)
      .then((res) => {
        if (!active) return;
        setRecord(res);
        setDraft(toSnapshot(res));
        const requestedStep =
          typeof window !== "undefined"
            ? Number(new URLSearchParams(window.location.search).get("step") || "0")
            : 0;
        const initialStep =
          requestedStep >= 1 && requestedStep <= 7 ? requestedStep : res.draft_step;
        setStep(Math.min(Math.max(initialStep, 1), 7));
        setHistory([]);
        setFuture([]);
        setDirty(false);
        setSaveState("saved");
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiError
            ? err.message
            : "We couldn't load this automation draft right now."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [activeWorkspace, automationId]);

  const applyChange = React.useCallback(
    (updater: (prev: DraftSnapshot) => DraftSnapshot) => {
      if (!canEdit) return;
      setDraft((prev) => {
        if (!prev) return prev;
        setHistory((h) => [...h.slice(-24), prev]);
        setFuture([]);
        setDirty(true);
        setSaveState("idle");
        return updater(prev);
      });
    },
    [canEdit]
  );

  const handleUndo = () => {
    if (!draft || history.length === 0) return;
    const prev = history[history.length - 1];
    setHistory((h) => h.slice(0, -1));
    setFuture((f) => [draft, ...f]);
    setDraft(prev);
    setDirty(true);
  };

  const handleRedo = () => {
    if (!draft || future.length === 0) return;
    const next = future[0];
    setFuture((f) => f.slice(1));
    setHistory((h) => [...h, draft]);
    setDraft(next);
    setDirty(true);
  };

  const persistDraft = React.useCallback(
    async (
      snapshot: DraftSnapshot,
      targetStep: number,
      options?: { markReady?: boolean }
    ) => {
      if (!activeWorkspace || !automationId || !canEdit) return;
      setSaveState("saving");
      setError(null);
      try {
        const updated = await api.updateAutomation(activeWorkspace.id, automationId, {
          name: snapshot.name.trim() || "Untitled Automation",
          goal: snapshot.goal,
          channels: snapshot.channels,
          business_info: snapshot.business_info,
          capabilities: snapshot.capabilities,
          personality: snapshot.personality,
          draft_step: targetStep,
          mark_ready_for_testing: options?.markReady,
        });
        setRecord(updated);
        setDirty(false);
        setSaveState("saved");
        if (options?.markReady) {
          setNotice("Saved and marked Ready for Testing! Try Step 7 below to test sample chats.");
        }
      } catch (err) {
        setSaveState("error");
        setError(
          err instanceof ApiError
            ? err.message
            : "Auto-save couldn't reach the server. Please try saving again."
        );
      }
    },
    [activeWorkspace, automationId, canEdit]
  );

  // Debounced auto-save after changes
  React.useEffect(() => {
    if (!dirty || !draft || !canEdit) return;
    const timer = window.setTimeout(() => {
      void persistDraft(draft, step);
    }, 900);
    return () => window.clearTimeout(timer);
  }, [dirty, draft, step, canEdit, persistDraft]);

  const goToStep = async (nextStep: number) => {
    const clamped = Math.min(Math.max(nextStep, 1), 7);
    setStep(clamped);
    setNotice(null);
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    if (draft && canEdit) {
      await persistDraft(draft, clamped);
    }
  };

  const reloadRecord = React.useCallback(async () => {
    if (!activeWorkspace || !automationId) return;
    const latest = await api.getAutomation(activeWorkspace.id, automationId);
    setRecord(latest);
    setHistoryRefresh((k) => k + 1);
  }, [activeWorkspace, automationId]);

  const handleTogglePause = async () => {
    if (!activeWorkspace || !record) return;
    setTogglingPause(true);
    setError(null);
    try {
      const updated =
        record.status === "paused"
          ? await api.resumeAutomation(activeWorkspace.id, record.id)
          : await api.pauseAutomation(activeWorkspace.id, record.id);
      setRecord(updated);
      setNotice(
        updated.status === "paused"
          ? "Automation paused safely."
          : "Automation resumed and ready for Rule Mode runs."
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update automation status.");
    } finally {
      setTogglingPause(false);
    }
  };

  const toggleChannel = (key: ChannelKey) => {
    applyChange((prev) => ({
      ...prev,
      channels: prev.channels.includes(key)
        ? prev.channels.filter((c) => c !== key)
        : [...prev.channels, key],
    }));
  };

  const toggleCapability = (key: CapabilityKey) => {
    applyChange((prev) => ({
      ...prev,
      capabilities: prev.capabilities.includes(key)
        ? prev.capabilities.filter((c) => c !== key)
        : [...prev.capabilities, key],
    }));
  };

  if (loading) {
    return (
      <AppShell>
        <div className="space-y-4">
          <Skeleton className="h-10 w-64" />
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-72 w-full" />
        </div>
      </AppShell>
    );
  }

  if (!record || !draft) {
    return (
      <AppShell>
        <Alert variant="danger" title="Couldn't open this automation">
          {error || "This automation draft could not be found in the active workspace."}
        </Alert>
        <div className="mt-4">
          <Link href="/automations">
            <Button variant="outline">Back to Automations</Button>
          </Link>
        </div>
      </AppShell>
    );
  }

  const statusMeta = STATUS_META[record.status];

  return (
    <AppShell>
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
        className="space-y-6"
      >
        {/* Top Bar */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1">
            <Link
              href="/automations"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground hover:text-foreground mb-1"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              All Automations
            </Link>
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={statusMeta.variant}>{statusMeta.label}</Badge>
              <Badge variant="neutral">rev {record.revision}</Badge>
              {record.active_version_id ? (
                <Badge variant="primary">Version Saved</Badge>
              ) : null}
              {saveState === "saving" ? (
                <span className="text-xs text-muted-foreground">Saving draft...</span>
              ) : saveState === "saved" && !dirty ? (
                <span className="text-xs text-success font-medium">All changes saved</span>
              ) : saveState === "error" ? (
                <span className="text-xs text-danger font-medium">Save failed</span>
              ) : dirty ? (
                <span className="text-xs text-muted-foreground">Unsaved edits...</span>
              ) : null}
            </div>
            <h1 className="text-2xl font-bold tracking-tight">{draft.name}</h1>
          </div>

          {canEdit ? (
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handleUndo}
                disabled={history.length === 0}
                title="Undo last edit"
              >
                <Undo2 className="h-4 w-4" aria-hidden="true" />
                Undo
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleRedo}
                disabled={future.length === 0}
                title="Redo edit"
              >
                <Redo2 className="h-4 w-4" aria-hidden="true" />
                Redo
              </Button>
              <Button
                variant="secondary"
                size="sm"
                loading={saveState === "saving"}
                onClick={() => void persistDraft(draft, step)}
              >
                <Save className="h-4 w-4" aria-hidden="true" />
                Save now
              </Button>
              {record.active_version_id ? (
                <Button
                  variant="outline"
                  size="sm"
                  loading={togglingPause}
                  onClick={() => void handleTogglePause()}
                >
                  {record.status === "paused" ? (
                    <>
                      <Play className="h-4 w-4" aria-hidden="true" />
                      Resume
                    </>
                  ) : (
                    <>
                      <Pause className="h-4 w-4" aria-hidden="true" />
                      Pause
                    </>
                  )}
                </Button>
              ) : null}
            </div>
          ) : (
            <Badge variant="warning">View only (Viewer role)</Badge>
          )}
        </div>

        {!canEdit ? (
          <Alert variant="warning" title="Read-only preview">
            Your role in this workspace is Viewer. Ask a workspace owner or admin to edit this
            automation draft.
          </Alert>
        ) : null}

        {notice ? <Alert variant="success">{notice}</Alert> : null}
        {error ? <Alert variant="danger">{error}</Alert> : null}

        {/* Step Navigation — click any step directly */}
        <Card>
          <CardContent className="pt-5 space-y-2.5">
            <StepProgress
              steps={WIZARD_STEPS}
              currentStep={step}
              onStepClick={(next) => void goToStep(next)}
              className="sm:grid-cols-2 md:grid-cols-4 xl:grid-cols-7"
            />
            <p className="text-xs text-muted-foreground">{STEP_TIPS[step]}</p>
          </CardContent>
        </Card>

        {/* Active Step Card */}
        <Card>
          {step === 1 ? (
            <>
              <CardHeader>
                <Badge variant="accent" className="w-fit">Step 1 of 7</Badge>
                <CardTitle>What would you like your automation to do?</CardTitle>
                <CardDescription>
                  Update the name or pick the primary goal for this assistant.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-5">
                <div className="max-w-md space-y-1.5">
                  <Label htmlFor="builder-name">Automation name</Label>
                  <Input
                    id="builder-name"
                    value={draft.name}
                    disabled={!canEdit}
                    onChange={(e) => applyChange((prev) => ({ ...prev, name: e.target.value }))}
                  />
                </div>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {GOAL_OPTIONS.map((g) => {
                    const active = draft.goal === g.key;
                    return (
                      <button
                        key={g.key}
                        type="button"
                        disabled={!canEdit}
                        aria-pressed={active}
                        onClick={() => applyChange((prev) => ({ ...prev, goal: g.key }))}
                        className={`rounded-xl border p-4 text-left transition-colors cursor-pointer disabled:cursor-not-allowed ${
                          active
                            ? "border-primary bg-primary/8"
                            : "border-border bg-surface hover:bg-surface-muted/60"
                        }`}
                      >
                        <p className="text-sm font-semibold text-foreground">{g.title}</p>
                        <p className="mt-1 text-xs text-muted-foreground">{g.description}</p>
                      </button>
                    );
                  })}
                </div>
              </CardContent>
            </>
          ) : null}

          {step === 2 ? (
            <>
              <CardHeader>
                <Badge variant="accent" className="w-fit">Step 2 of 7</Badge>
                <CardTitle>Where should your automation work?</CardTitle>
                <CardDescription>
                  Pick one or more channels. Connections are authorized in later phases—none are
                  falsely marked connected yet.
                </CardDescription>
              </CardHeader>
              <CardContent className="grid gap-3 sm:grid-cols-2">
                {CHANNEL_OPTIONS.map((ch) => {
                  const selected = draft.channels.includes(ch.key);
                  return (
                    <button
                      key={ch.key}
                      type="button"
                      disabled={!canEdit}
                      aria-pressed={selected}
                      onClick={() => toggleChannel(ch.key)}
                      className={`rounded-xl border p-4 text-left transition-colors cursor-pointer disabled:cursor-not-allowed ${
                        selected
                          ? "border-primary bg-primary/8"
                          : "border-border bg-surface hover:bg-surface-muted/60"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <p className="text-sm font-semibold text-foreground">{ch.label}</p>
                        {selected ? (
                          <Badge variant="primary">
                            <Check className="h-3 w-3" /> Selected
                          </Badge>
                        ) : (
                          <Badge variant="warning">Not connected ({ch.plannedPhase})</Badge>
                        )}
                      </div>
                      <p className="mt-1 text-xs text-muted-foreground">{ch.description}</p>
                      <p className="mt-2 text-[11px] text-muted-foreground">{ch.requirement}</p>
                    </button>
                  );
                })}
              </CardContent>
            </>
          ) : null}

          {step === 3 ? (
            <>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge variant="accent" className="w-fit">Step 3 of 7</Badge>
                  {canEdit ? (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        applyChange((prev) => ({
                          ...prev,
                          business_info: {
                            ...prev.business_info,
                            business_name:
                              prev.business_info.business_name.trim() ||
                              activeWorkspace?.name ||
                              "Sunny Leaf Bakery (Sample)",
                            ...SAMPLE_BUSINESS_INFO,
                          },
                        }));
                        setNotice(
                          "Sample example text inserted—edit it with your real business info anytime."
                        );
                      }}
                    >
                      Insert sample example
                    </Button>
                  ) : null}
                </div>
                <CardTitle>Tell your assistant about your business</CardTitle>
                <CardDescription>
                  Just write in plain everyday words—don&apos;t worry about formatting. Your
                  assistant uses only what you enter here. PDF, CSV, Excel, and website uploads
                  arrive in Phase 6.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="bi-name">Business name</Label>
                    <Input
                      id="bi-name"
                      disabled={!canEdit}
                      placeholder="e.g., Green Leaf Bakery"
                      value={draft.business_info.business_name}
                      onChange={(e) =>
                        applyChange((prev) => ({
                          ...prev,
                          business_info: { ...prev.business_info, business_name: e.target.value },
                        }))
                      }
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="bi-url">Website URL (optional)</Label>
                    <Input
                      id="bi-url"
                      type="url"
                      disabled={!canEdit}
                      placeholder="https://yourbusiness.com"
                      value={draft.business_info.website_url}
                      onChange={(e) =>
                        applyChange((prev) => ({
                          ...prev,
                          business_info: { ...prev.business_info, website_url: e.target.value },
                        }))
                      }
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="bi-desc">Business description</Label>
                  <Textarea
                    id="bi-desc"
                    disabled={!canEdit}
                    placeholder="What do you sell or help customers with?"
                    value={draft.business_info.business_description}
                    onChange={(e) =>
                      applyChange((prev) => ({
                        ...prev,
                        business_info: {
                          ...prev.business_info,
                          business_description: e.target.value,
                        },
                      }))
                    }
                  />
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="bi-products">Products or services</Label>
                    <Textarea
                      id="bi-products"
                      disabled={!canEdit}
                      placeholder="List your main products, packages, or menu items."
                      value={draft.business_info.products_services}
                      onChange={(e) =>
                        applyChange((prev) => ({
                          ...prev,
                          business_info: {
                            ...prev.business_info,
                            products_services: e.target.value,
                          },
                        }))
                      }
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="bi-pricing">Pricing (optional)</Label>
                    <Textarea
                      id="bi-pricing"
                      disabled={!canEdit}
                      placeholder="e.g., Delivery fee 80 BDT inside city; cakes from 1200 BDT."
                      value={draft.business_info.pricing}
                      onChange={(e) =>
                        applyChange((prev) => ({
                          ...prev,
                          business_info: { ...prev.business_info, pricing: e.target.value },
                        }))
                      }
                    />
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="bi-faqs">Frequently asked questions (FAQs)</Label>
                  <Textarea
                    id="bi-faqs"
                    disabled={!canEdit}
                    placeholder="e.g., Q: What are your hours? A: Open 10 AM – 9 PM every day."
                    value={draft.business_info.faqs}
                    onChange={(e) =>
                      applyChange((prev) => ({
                        ...prev,
                        business_info: { ...prev.business_info, faqs: e.target.value },
                      }))
                    }
                  />
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="bi-policies">Business policies (optional)</Label>
                    <Textarea
                      id="bi-policies"
                      disabled={!canEdit}
                      placeholder="Returns, refunds, cancellation notice, payment rules."
                      value={draft.business_info.policies}
                      onChange={(e) =>
                        applyChange((prev) => ({
                          ...prev,
                          business_info: { ...prev.business_info, policies: e.target.value },
                        }))
                      }
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="bi-contact">Contact information (optional)</Label>
                    <Textarea
                      id="bi-contact"
                      disabled={!canEdit}
                      placeholder="Phone, WhatsApp, email, or shop address."
                      value={draft.business_info.contact_info}
                      onChange={(e) =>
                        applyChange((prev) => ({
                          ...prev,
                          business_info: { ...prev.business_info, contact_info: e.target.value },
                        }))
                      }
                    />
                  </div>
                </div>
              </CardContent>
            </>
          ) : null}

          {step === 4 ? (
            <>
              <CardHeader>
                <Badge variant="accent" className="w-fit">Step 4 of 7</Badge>
                <CardTitle>What should your assistant be allowed to do?</CardTitle>
                <CardDescription>
                  Choose only the actions you want enabled. These actions execute via the custom
                  rule engine arriving in Phase 3.
                </CardDescription>
              </CardHeader>
              <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {CAPABILITY_OPTIONS.map((cap) => {
                  const selected = draft.capabilities.includes(cap.key);
                  return (
                    <button
                      key={cap.key}
                      type="button"
                      disabled={!canEdit}
                      aria-pressed={selected}
                      onClick={() => toggleCapability(cap.key)}
                      className={`rounded-xl border p-4 text-left transition-colors cursor-pointer disabled:cursor-not-allowed ${
                        selected
                          ? "border-primary bg-primary/8"
                          : "border-border bg-surface hover:bg-surface-muted/60"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-sm font-semibold text-foreground">{cap.label}</p>
                        {selected ? (
                          <CheckCircle2 className="h-4.5 w-4.5 text-primary shrink-0" />
                        ) : null}
                      </div>
                      <p className="mt-1 text-xs text-muted-foreground">{cap.description}</p>
                    </button>
                  );
                })}
              </CardContent>
            </>
          ) : null}

          {step === 5 ? (
            <>
              <CardHeader>
                <Badge variant="accent" className="w-fit">Step 5 of 7</Badge>
                <CardTitle>Choose your assistant&apos;s personality</CardTitle>
                <CardDescription>
                  Pick how your assistant should sound when talking with customers.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-5">
                <div className="space-y-2">
                  <Label>Tone</Label>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {TONE_OPTIONS.map((t) => {
                      const active = draft.personality.tone === t.key;
                      return (
                        <button
                          key={t.key}
                          type="button"
                          disabled={!canEdit}
                          aria-pressed={active}
                          onClick={() =>
                            applyChange((prev) => ({
                              ...prev,
                              personality: { ...prev.personality, tone: t.key },
                            }))
                          }
                          className={`rounded-xl border p-3.5 text-left transition-colors cursor-pointer disabled:cursor-not-allowed ${
                            active
                              ? "border-primary bg-primary/8"
                              : "border-border bg-surface hover:bg-surface-muted/60"
                          }`}
                        >
                          <p className="text-sm font-semibold text-foreground">{t.label}</p>
                          <p className="mt-1 text-xs text-muted-foreground">{t.sample}</p>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="p-lang">Language</Label>
                    <Select
                      id="p-lang"
                      disabled={!canEdit}
                      value={draft.personality.language}
                      onChange={(e) =>
                        applyChange((prev) => ({
                          ...prev,
                          personality: {
                            ...prev.personality,
                            language: e.target.value as LanguageCode,
                          },
                        }))
                      }
                    >
                      <option value="en">English</option>
                      <option value="bn">Bangla (বাংলা)</option>
                      <option value="both">Both English &amp; Bangla</option>
                    </Select>
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="p-len">Response length</Label>
                    <Select
                      id="p-len"
                      disabled={!canEdit}
                      value={draft.personality.response_length}
                      onChange={(e) =>
                        applyChange((prev) => ({
                          ...prev,
                          personality: {
                            ...prev.personality,
                            response_length: e.target.value as Personality["response_length"],
                          },
                        }))
                      }
                    >
                      {LENGTH_OPTIONS.map((l) => (
                        <option key={l.key} value={l.key}>
                          {l.label} — {l.description}
                        </option>
                      ))}
                    </Select>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="p-extra">Additional instructions (plain language, optional)</Label>
                  <Textarea
                    id="p-extra"
                    disabled={!canEdit}
                    placeholder="e.g., Always mention free delivery over 1500 BDT and politely ask one question at a time."
                    value={draft.personality.instructions}
                    onChange={(e) =>
                      applyChange((prev) => ({
                        ...prev,
                        personality: { ...prev.personality, instructions: e.target.value },
                      }))
                    }
                  />
                </div>
              </CardContent>
            </>
          ) : null}

          {step === 6 ? (
            <>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge variant="accent" className="w-fit">Step 6 of 7</Badge>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={async () => {
                      const text = `${draft.name}\n\n` + record.draft_summary.map((l, i) => `${i + 1}. ${l}`).join("\n");
                      try {
                        await navigator.clipboard.writeText(text);
                        setCopiedSummary(true);
                        window.setTimeout(() => setCopiedSummary(false), 2000);
                      } catch {
                        setNotice("Could not copy automatically—select the summary text below to copy.");
                      }
                    }}
                  >
                    {copiedSummary ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-success" aria-hidden="true" />
                        Copied summary
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                        Copy summary
                      </>
                    )}
                  </Button>
                </div>
                <CardTitle>Review your automation in plain language</CardTitle>
                <CardDescription>
                  Check every step below and jump back to edit anything. Next, test it safely in
                  Step 7 before connecting real channels (Phases 5, 7–8).
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-5">
                <ol className="space-y-2.5 rounded-2xl border border-border bg-surface-muted/40 p-5">
                  {record.draft_summary.map((line, idx) => (
                    <li key={idx} className="flex items-start gap-3 text-sm text-foreground">
                      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-bold text-primary-foreground">
                        {idx + 1}
                      </span>
                      <span className="leading-relaxed pt-0.5">{line}</span>
                    </li>
                  ))}
                </ol>

                <div className="grid gap-3 sm:grid-cols-2">
                  {[
                    {
                      target: 2,
                      title: "Channels",
                      text:
                        draft.channels.length > 0
                          ? draft.channels.map((c) => CHANNEL_LABEL_MAP[c]).join(", ")
                          : "None selected yet",
                    },
                    {
                      target: 3,
                      title: "Business info",
                      text: draft.business_info.business_name || "Not added yet",
                    },
                    {
                      target: 4,
                      title: "Capabilities",
                      text: `${draft.capabilities.length} selected`,
                    },
                    {
                      target: 5,
                      title: "Personality",
                      text: `${draft.personality.tone}, ${draft.personality.response_length} (${draft.personality.language})`,
                    },
                  ].map((item) => (
                    <div
                      key={item.title}
                      className="flex items-center justify-between gap-3 rounded-xl border border-border px-4 py-3"
                    >
                      <div className="min-w-0">
                        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                          {item.title}
                        </p>
                        <p className="truncate text-sm font-medium text-foreground">{item.text}</p>
                      </div>
                      <Button variant="ghost" size="sm" onClick={() => void goToStep(item.target)}>
                        <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                        Edit
                      </Button>
                    </div>
                  ))}
                </div>

                {record.missing_items.length > 0 ? (
                  <Alert variant="warning" title="Please finish these items before marking ready">
                    <ul className="mt-1 space-y-1">
                      {record.missing_items.map((item) => (
                        <li key={item} className="flex items-start gap-2 text-xs">
                          <TriangleAlert className="h-3.5 w-3.5 shrink-0 mt-0.5 text-warning" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </Alert>
                ) : (
                  <Alert variant="success" title="Ready for Step 7 testing">
                    All setup details look complete! Click <strong>Save &amp; Test</strong> below
                    to send sample FAQs, orders, and complaints safely in Rule Mode.
                  </Alert>
                )}

                <div className="grid gap-3 sm:grid-cols-2">
                  <button
                    type="button"
                    onClick={() => void goToStep(7)}
                    className="rounded-xl border border-primary/40 bg-primary/8 p-4 space-y-1 text-left transition-colors hover:border-primary cursor-pointer"
                  >
                    <Badge variant="success">Available now — Phase 4</Badge>
                    <p className="text-sm font-semibold text-foreground">
                      Step 7: Test your automation →
                    </p>
                    <p className="text-xs text-muted-foreground">
                      Send sample FAQs, unknown questions, orders, and complaint prompts safely.
                    </p>
                  </button>
                  <div className="rounded-xl border border-dashed border-border p-4 space-y-1">
                    <Badge variant="warning">Upcoming — Phases 5, 7–8</Badge>
                    <p className="text-sm font-semibold text-foreground">
                      Step 8: Connect &amp; publish
                    </p>
                    <p className="text-xs text-muted-foreground">
                      Authorize Website Widget, Meta, WhatsApp, or Email with explicit confirmation.
                    </p>
                  </div>
                </div>
              </CardContent>
            </>
          ) : null}

          {step === 7 && activeWorkspace ? (
            <>
              <CardHeader>
                <Badge variant="accent" className="w-fit">Step 7 of 7</Badge>
                <CardTitle>Test your automation safely</CardTitle>
                <CardDescription>
                  Chat with your assistant in Rule Mode sandbox and inspect exactly why each reply
                  happened before connecting real channels.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <TestSimulator
                  workspaceId={activeWorkspace.id}
                  automation={record}
                  canEdit={canEdit}
                  onVersionSaved={() => void reloadRecord()}
                  onRunRecorded={() => setHistoryRefresh((k) => k + 1)}
                />
              </CardContent>
            </>
          ) : null}

          <CardFooter className="justify-between">
            <Button
              variant="outline"
              disabled={step <= 1}
              onClick={() => void goToStep(step - 1)}
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back
            </Button>

            <div className="flex flex-wrap items-center gap-2.5">
              {step < 6 ? (
                <Button onClick={() => void goToStep(step + 1)}>
                  Save &amp; Continue
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              ) : step === 6 ? (
                <>
                  {canEdit ? (
                    <Button
                      variant="outline"
                      loading={saveState === "saving"}
                      disabled={record.missing_items.length > 0 && !dirty}
                      onClick={() => void persistDraft(draft, 6, { markReady: true })}
                    >
                      <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                      {record.status === "ready_for_testing"
                        ? "Update Ready Draft"
                        : "Mark Ready"}
                    </Button>
                  ) : null}
                  <Button onClick={() => void goToStep(7)}>
                    Save &amp; Test
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Button>
                </>
              ) : (
                <Badge variant="warning">Step 8 (Connect &amp; publish) arrives in Phases 5, 7–8</Badge>
              )}
            </div>
          </CardFooter>
        </Card>

        {activeWorkspace ? (
          <VersionsAndRunsPanel
            workspaceId={activeWorkspace.id}
            automationId={record.id}
            refreshKey={historyRefresh}
          />
        ) : null}
      </motion.div>
    </AppShell>
  );
}
