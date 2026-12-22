"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Info,
  MessageSquareText,
  Sparkles,
  TriangleAlert,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAuth } from "@/components/providers/auth-provider";
import { api, ApiError } from "@/lib/api-client";
import {
  CHANNEL_LABEL_MAP,
  DESCRIBE_EXAMPLES,
  GOAL_LABEL_MAP,
} from "@/lib/phase2-meta";
import type { DescribeAutomationResponse } from "@/lib/types";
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
import { Label, Textarea } from "@/components/ui/input";

export default function DescribeAutomationPage() {
  const router = useRouter();
  const { user, activeWorkspace } = useAuth();
  const [prompt, setPrompt] = React.useState("");
  const [analyzing, setAnalyzing] = React.useState(false);
  const [saving, setSaving] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [result, setResult] = React.useState<DescribeAutomationResponse | null>(null);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWorkspace) {
      setError("Please create a business workspace first before creating a draft.");
      return;
    }
    if (prompt.trim().length < 8) {
      setError("Please write a short sentence (at least 8 characters) about what you want.");
      return;
    }
    setAnalyzing(true);
    setError(null);
    try {
      const res = await api.describeAutomation(activeWorkspace.id, {
        description: prompt.trim(),
        preferred_language: user?.preferred_language ?? "en",
      });
      setResult(res);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not analyze your description right now."
      );
    } finally {
      setAnalyzing(false);
    }
  };

  const handleApproveDraft = async () => {
    if (!activeWorkspace || !result) return;
    setSaving(true);
    setError(null);
    try {
      const created = await api.createAutomation(activeWorkspace.id, {
        name: result.suggested_name,
        description: prompt.trim().slice(0, 500),
        template_key: result.matched_template.key,
        goal: result.detected_goal,
        creation_mode: "describe",
        channels: result.recommended_channels,
        capabilities: result.recommended_capabilities,
        personality: result.recommended_personality,
        draft_step: 3,
      });
      router.push(`/automations/${created.id}/builder`);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not save this draft right now."
      );
    } finally {
      setSaving(false);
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
            <Badge variant="accent">Mode B — Describe What You Want</Badge>
          </div>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Tell us what you want in plain words
          </h1>
          <p className="text-sm sm:text-base text-muted-foreground max-w-2xl">
            Write your idea in English or Bangla. We&apos;ll suggest the best starting plan, show
            what is still missing, and let you review before saving anything.
          </p>
        </div>

        <Alert variant="info" title="Honest engine note">
          Local AI (Ollama) arrives in <strong>Phase 6</strong>. Today, this tool uses
          MavroFlow&apos;s built-in <strong>rule &amp; template matcher</strong>—zero paid AI APIs
          needed, and nothing is ever saved without your approval.
        </Alert>

        {!activeWorkspace ? (
          <Alert variant="warning" title="Workspace needed">
            Please{" "}
            <Link href="/workspaces" className="font-semibold underline">
              create a business workspace
            </Link>{" "}
            before generating a draft.
          </Alert>
        ) : null}

        {error ? <Alert variant="danger">{error}</Alert> : null}

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <MessageSquareText className="h-5 w-5 text-primary" aria-hidden="true" />
              <CardTitle>What should your assistant do?</CardTitle>
            </div>
            <CardDescription>
              Tap an example below or write your own description.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleAnalyze} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="describe-input">Your goal</Label>
                <Textarea
                  id="describe-input"
                  className="min-h-[120px]"
                  placeholder="e.g., I want an assistant that answers customer questions on my website, explains my products, and collects orders."
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Try an example
                </p>
                <div className="flex flex-wrap gap-2">
                  {DESCRIBE_EXAMPLES.map((ex) => (
                    <button
                      key={ex}
                      type="button"
                      onClick={() => setPrompt(ex)}
                      className="rounded-xl border border-border bg-surface-muted/60 px-3 py-2 text-left text-xs text-foreground hover:bg-surface-muted transition-colors cursor-pointer"
                    >
                      “{ex}”
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex flex-wrap gap-2.5 pt-1">
                <Button type="submit" loading={analyzing} disabled={!activeWorkspace}>
                  <Sparkles className="h-4 w-4" aria-hidden="true" />
                  Build my draft plan
                </Button>
                <Link href="/automations/new">
                  <Button variant="ghost">Use Guided Builder instead</Button>
                </Link>
              </div>
            </form>
          </CardContent>
        </Card>

        {result ? (
          <Card className="border-primary/40">
            <CardHeader>
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="primary">Matched: {GOAL_LABEL_MAP[result.detected_goal]}</Badge>
                <Badge variant="neutral">Engine: Rule &amp; Template Matcher</Badge>
                <Badge
                  variant={
                    result.confidence === "high"
                      ? "success"
                      : result.confidence === "medium"
                      ? "warning"
                      : "neutral"
                  }
                >
                  {result.confidence} match
                </Badge>
              </div>
              <CardTitle className="mt-1">{result.suggested_name}</CardTitle>
              <CardDescription>{result.engine_note}</CardDescription>
            </CardHeader>

            <CardContent className="space-y-5">
              <div className="space-y-2">
                <p className="text-sm font-semibold text-foreground">What this draft will do</p>
                <ol className="space-y-2 rounded-xl border border-border bg-surface-muted/40 p-4">
                  {result.plain_summary.map((line, i) => (
                    <li key={i} className="flex items-start gap-2.5 text-sm text-foreground">
                      <span className="flex h-5.5 w-5.5 shrink-0 items-center justify-center rounded-full bg-primary/12 text-xs font-bold text-primary">
                        {i + 1}
                      </span>
                      <span>{line}</span>
                    </li>
                  ))}
                </ol>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-border p-3.5 space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Suggested channels
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {result.recommended_channels.map((ch) => (
                      <Badge key={ch} variant="accent">
                        {CHANNEL_LABEL_MAP[ch]}
                      </Badge>
                    ))}
                  </div>
                </div>
                <div className="rounded-xl border border-border p-3.5 space-y-1.5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                    Starting template
                  </p>
                  <p className="text-sm font-semibold text-foreground">
                    {result.matched_template.name}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {result.matched_template.short_description}
                  </p>
                </div>
              </div>

              {result.missing_information.length > 0 ? (
                <Alert variant="warning" title="Information we still need from you">
                  <ul className="mt-1 space-y-1">
                    {result.missing_information.map((item) => (
                      <li key={item} className="flex items-start gap-2 text-xs">
                        <TriangleAlert className="h-3.5 w-3.5 shrink-0 mt-0.5 text-warning" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </Alert>
              ) : (
                <Alert variant="success" title="Ready to save">
                  <span className="inline-flex items-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4 text-success" />
                    Basic details look complete. You can still tweak every step next.
                  </span>
                </Alert>
              )}

              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <Info className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>
                  Approving saves this draft into {activeWorkspace?.name} and opens the Guided
                  Builder at Step 3 so you can add your business info.
                </span>
              </div>
            </CardContent>

            <CardFooter className="justify-between">
              <Button variant="outline" onClick={() => setResult(null)}>
                Edit my description
              </Button>
              <Button loading={saving} onClick={handleApproveDraft}>
                Approve &amp; open in Guided Builder
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </CardFooter>
          </Card>
        ) : null}
      </motion.div>
    </AppShell>
  );
}
