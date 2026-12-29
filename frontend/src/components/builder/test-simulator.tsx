"use client";

import * as React from "react";
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Play,
  RotateCcw,
  Send,
  ShieldCheck,
  TriangleAlert,
  XCircle,
} from "lucide-react";
import { api, ApiError } from "@/lib/api-client";
import type {
  Automation,
  SimulateResponse,
  WorkflowValidationResponse,
} from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Alert, Badge } from "@/components/ui/feedback";
import { Input, Label } from "@/components/ui/input";

interface ChatTurn {
  id: string;
  role: "customer" | "assistant";
  text: string;
  sim?: SimulateResponse;
}

const STEP_BADGE: Record<string, "success" | "warning" | "danger" | "neutral"> = {
  ok: "success",
  retry: "warning",
  failed: "danger",
  skipped: "neutral",
};

export function TestSimulator({
  workspaceId,
  automation,
  canEdit,
  onVersionSaved,
  onRunRecorded,
}: {
  workspaceId: string;
  automation: Automation;
  canEdit: boolean;
  onVersionSaved: () => void;
  onRunRecorded: () => void;
}) {
  const [validation, setValidation] = React.useState<WorkflowValidationResponse | null>(null);
  const [validating, setValidating] = React.useState(false);
  const [message, setMessage] = React.useState("");
  const [sending, setSending] = React.useState(false);
  const [turns, setTurns] = React.useState<ChatTurn[]>([]);
  const [convState, setConvState] = React.useState<Record<string, unknown>>({});
  const [expandedTurn, setExpandedTurn] = React.useState<string | null>(null);
  const [simError, setSimError] = React.useState<string | null>(null);
  const [versionSummary, setVersionSummary] = React.useState(
    "Tested in Step 7 Rule Mode sandbox"
  );
  const [savingVersion, setSavingVersion] = React.useState(false);
  const [versionNotice, setVersionNotice] = React.useState<string | null>(null);

  const runValidation = React.useCallback(async () => {
    setValidating(true);
    try {
      const res = await api.validateAutomation(workspaceId, automation.id);
      setValidation(res);
    } catch (err) {
      setSimError(
        err instanceof ApiError ? err.message : "Could not run validation checks right now."
      );
    } finally {
      setValidating(false);
    }
  }, [workspaceId, automation.id]);

  React.useEffect(() => {
    void runValidation();
  }, [runValidation, automation.revision]);

  const sendMessage = async (rawText: string) => {
    const text = rawText.trim();
    if (!text || sending) return;
    setSimError(null);
    setVersionNotice(null);
    const userTurnId = `u_${Date.now()}`;
    setTurns((prev) => [...prev, { id: userTurnId, role: "customer", text }]);
    setMessage("");
    setSending(true);
    try {
      const res = await api.simulateAutomation(workspaceId, automation.id, {
        message: text,
        conversation_state: convState,
      });
      setConvState(res.conversation_state || {});
      setValidation(res.validation);
      const botTurnId = `a_${Date.now()}`;
      setTurns((prev) => [
        ...prev,
        { id: botTurnId, role: "assistant", text: res.reply, sim: res },
      ]);
      setExpandedTurn(botTurnId);
      onRunRecorded();
    } catch (err) {
      setSimError(
        err instanceof ApiError
          ? err.message
          : "Simulation failed to reach the server. Please try again."
      );
    } finally {
      setSending(false);
    }
  };

  const resetChat = () => {
    setTurns([]);
    setConvState({});
    setExpandedTurn(null);
    setSimError(null);
  };

  const handleSaveVersion = async () => {
    setSavingVersion(true);
    setSimError(null);
    setVersionNotice(null);
    try {
      const ver = await api.saveVersion(
        workspaceId,
        automation.id,
        versionSummary.trim() || "Saved validated version"
      );
      setVersionNotice(
        `Saved version v${ver.version_number}! Live channel publishing arrives in Phases 5, 7–8.`
      );
      onVersionSaved();
    } catch (err) {
      setSimError(
        err instanceof ApiError
          ? err.message
          : "Could not save this version snapshot right now."
      );
    } finally {
      setSavingVersion(false);
    }
  };

  const quickSamples = React.useMemo(() => {
    const items = [
      { label: "Ask FAQ", text: "What are your opening hours and delivery fee?" },
      { label: "Unknown question", text: "Do you offer helicopter delivery to Mars?" },
      { label: "Order request", text: "I want to order 2 items please" },
      { label: "Invalid input", text: "???" },
      { label: "Complaint / escalate", text: "I have a complaint, my item arrived broken" },
    ];
    if (automation.personality.language === "bn" || automation.personality.language === "both") {
      items.push({ label: "বাংলা প্রশ্ন", text: "আপনাদের দাম কত এবং অর্ডার করবো কীভাবে?" });
    }
    return items;
  }, [automation.personality.language]);

  return (
    <div className="space-y-6">
      <Alert variant="info" title="Safe Rule Mode Sandbox">
        Every message here is clearly marked as a <strong>test simulation</strong>—nothing is sent
        to real customers, Facebook Messenger, WhatsApp, or email.
      </Alert>

      {simError ? <Alert variant="danger">{simError}</Alert> : null}
      {versionNotice ? <Alert variant="success">{versionNotice}</Alert> : null}

      {/* Validation Checklist */}
      <div className="rounded-2xl border border-border bg-surface-muted/35 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-sm font-semibold text-foreground">Pre-test safety checklist</p>
            <p className="text-xs text-muted-foreground">
              Checks workflow structure, loop safety, business details, and channel readiness.
            </p>
          </div>
          <Button variant="outline" size="sm" loading={validating} onClick={() => void runValidation()}>
            <Play className="h-3.5 w-3.5" aria-hidden="true" />
            Re-check
          </Button>
        </div>

        {validation ? (
          <div className="grid gap-2.5 sm:grid-cols-2">
            {validation.checks.map((chk) => (
              <div
                key={chk.key}
                className="flex items-start gap-2.5 rounded-xl border border-border bg-surface p-3"
              >
                {chk.status === "pass" ? (
                  <CheckCircle2 className="h-4.5 w-4.5 text-success shrink-0 mt-0.5" />
                ) : chk.status === "warning" ? (
                  <TriangleAlert className="h-4.5 w-4.5 text-warning shrink-0 mt-0.5" />
                ) : (
                  <XCircle className="h-4.5 w-4.5 text-danger shrink-0 mt-0.5" />
                )}
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-foreground">{chk.label}</p>
                  <p className="text-xs text-muted-foreground leading-relaxed">{chk.detail}</p>
                </div>
              </div>
            ))}
          </div>
        ) : null}

        {validation && validation.errors.length > 0 ? (
          <Alert variant="danger" title="Fix these before saving a version">
            <ul className="mt-1 list-disc pl-4 text-xs space-y-1">
              {validation.errors.map((e, i) => (
                <li key={`${e.code}_${i}`}>{e.message}</li>
              ))}
            </ul>
          </Alert>
        ) : null}
      </div>

      {/* Quick sample buttons */}
      <div className="space-y-2">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Try a one-click sample message
        </p>
        <div className="flex flex-wrap gap-2">
          {quickSamples.map((sample) => (
            <Button
              key={sample.label}
              variant="outline"
              size="sm"
              disabled={sending}
              onClick={() => void sendMessage(sample.text)}
            >
              {sample.label}
            </Button>
          ))}
        </div>
      </div>

      {/* Chat Sandbox */}
      <div className="rounded-2xl border border-border bg-surface overflow-hidden">
        <div className="flex items-center justify-between gap-2 border-b border-border bg-surface-muted/50 px-4 py-2.5">
          <div className="flex items-center gap-2">
            <Badge variant="accent">Simulation</Badge>
            <span className="text-xs font-medium text-muted-foreground">
              Channel preview: {automation.channels[0] || "website"}
            </span>
          </div>
          <Button variant="ghost" size="sm" onClick={resetChat} disabled={turns.length === 0}>
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            Reset test chat
          </Button>
        </div>

        <div className="max-h-96 min-h-56 overflow-y-auto p-4 space-y-4">
          {turns.length === 0 ? (
            <p className="py-12 text-center text-sm text-muted-foreground">
              Click any sample button above or type a message below to see how your assistant
              replies—and exactly <strong>why</strong> it chose that reply.
            </p>
          ) : (
            turns.map((turn) => {
              const isCustomer = turn.role === "customer";
              const sim = turn.sim;
              const isExpanded = expandedTurn === turn.id;
              return (
                <div
                  key={turn.id}
                  className={`flex flex-col gap-1.5 ${isCustomer ? "items-end" : "items-start"}`}
                >
                  <div
                    className={`max-w-[88%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                      isCustomer
                        ? "bg-primary text-primary-foreground"
                        : "border border-border bg-surface-muted/70 text-foreground"
                    }`}
                  >
                    {turn.text}
                  </div>

                  {sim ? (
                    <div className="w-full max-w-[92%] rounded-xl border border-border bg-background/80 p-3 space-y-2 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge
                            variant={
                              sim.status === "completed"
                                ? "success"
                                : sim.status === "escalated"
                                  ? "warning"
                                  : "danger"
                            }
                          >
                            {sim.status}
                          </Badge>
                          <Badge variant="neutral">
                            Intent: {sim.matched_intent.replace("_", " ")}
                          </Badge>
                          {sim.created_order_code ? (
                            <Badge variant="primary">
                              Simulated Order: {sim.created_order_code}
                            </Badge>
                          ) : null}
                          {sim.created_lead_id ? (
                            <Badge variant="primary">Simulated Lead Saved</Badge>
                          ) : null}
                        </div>
                        <button
                          type="button"
                          onClick={() => setExpandedTurn(isExpanded ? null : turn.id)}
                          className="inline-flex items-center gap-1 font-medium text-primary hover:underline cursor-pointer"
                        >
                          {isExpanded ? "Hide steps" : "Show steps"}
                          {isExpanded ? (
                            <ChevronUp className="h-3.5 w-3.5" />
                          ) : (
                            <ChevronDown className="h-3.5 w-3.5" />
                          )}
                        </button>
                      </div>

                      <div className="grid gap-1.5 sm:grid-cols-3 text-muted-foreground">
                        <div>
                          <span className="font-semibold text-foreground">What happened: </span>
                          {sim.what_happened}
                        </div>
                        <div>
                          <span className="font-semibold text-foreground">Why: </span>
                          {sim.why_it_happened}
                        </div>
                        <div>
                          <span className="font-semibold text-foreground">Next step: </span>
                          {sim.what_happens_next}
                        </div>
                      </div>

                      {sim.missing_configuration.length > 0 ? (
                        <p className="text-warning font-medium">
                          Missing setup: {sim.missing_configuration.join(" • ")}
                        </p>
                      ) : null}

                      {isExpanded ? (
                        <ol className="space-y-1.5 border-t border-border pt-2">
                          {sim.step_logs.map((log, idx) => (
                            <li key={log.id} className="flex items-start justify-between gap-2">
                              <div className="flex items-start gap-2 min-w-0">
                                <span className="text-muted-foreground font-mono">{idx + 1}.</span>
                                <Badge variant={STEP_BADGE[log.status] ?? "neutral"}>
                                  {log.status}
                                </Badge>
                                <span className="text-foreground leading-snug">
                                  {log.plain_explanation}
                                </span>
                              </div>
                              <span className="text-[11px] text-muted-foreground shrink-0">
                                {log.duration_ms}ms
                              </span>
                            </li>
                          ))}
                        </ol>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              );
            })
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void sendMessage(message);
          }}
          className="flex items-center gap-2 border-t border-border bg-surface-muted/40 p-3"
        >
          <Input
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Type a sample customer message (English or বাংলা)..."
            aria-label="Test customer message"
            disabled={sending}
          />
          <Button type="submit" loading={sending} disabled={!message.trim()}>
            <Send className="h-4 w-4" aria-hidden="true" />
            Test
          </Button>
        </form>
      </div>

      {/* Save Validated Version Snapshot */}
      {canEdit ? (
        <div className="rounded-2xl border border-border bg-surface-muted/35 p-4 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div className="flex-1 space-y-1.5">
            <Label htmlFor="version-summary">Save a validated workflow version</Label>
            <Input
              id="version-summary"
              value={versionSummary}
              onChange={(e) => setVersionSummary(e.target.value)}
              placeholder="e.g., Tested FAQ and order flow"
            />
            <p className="text-xs text-muted-foreground">
              Snapshots your tested workflow safely. Real channel connection (Step 8) arrives in
              Phases 5, 7–8.
            </p>
          </div>
          <Button
            variant="accent"
            loading={savingVersion}
            disabled={Boolean(validation && !validation.can_save_version)}
            onClick={() => void handleSaveVersion()}
          >
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            Save Validated Version
          </Button>
        </div>
      ) : null}
    </div>
  );
}
