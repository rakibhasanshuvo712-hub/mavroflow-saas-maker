"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, Info, Search, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { useAuth } from "@/components/providers/auth-provider";
import { api, ApiError } from "@/lib/api-client";
import { CHANNEL_LABEL_MAP, GOAL_LABEL_MAP } from "@/lib/phase2-meta";
import type { GoalKey, TemplateSummary } from "@/lib/types";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { Alert, Badge } from "@/components/ui/feedback";
import { Input } from "@/components/ui/input";
import { EmptyState, Skeleton } from "@/components/ui/patterns";

const GOAL_FILTERS: { key: GoalKey | "all"; label: string }[] = [
  { key: "all", label: "All (12)" },
  { key: "support", label: "Support" },
  { key: "sales", label: "Sales" },
  { key: "leads", label: "Leads" },
  { key: "appointments", label: "Appointments" },
  { key: "email", label: "Email" },
  { key: "social", label: "Social Media" },
  { key: "custom", label: "Custom" },
];

export default function TemplatesPage() {
  const router = useRouter();
  const { activeWorkspace } = useAuth();
  const [templates, setTemplates] = React.useState<TemplateSummary[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [goalFilter, setGoalFilter] = React.useState<GoalKey | "all">("all");
  const [query, setQuery] = React.useState("");
  const [selected, setSelected] = React.useState<TemplateSummary | null>(null);
  const [creatingKey, setCreatingKey] = React.useState<string | null>(null);

  React.useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .listTemplates({
        goal: goalFilter === "all" ? undefined : goalFilter,
        q: query,
      })
      .then((res) => {
        if (active) setTemplates(res);
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof ApiError
              ? err.message
              : "Could not load templates right now. Please try again."
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [goalFilter, query]);

  const handleUseTemplate = async (tpl: TemplateSummary) => {
    if (!activeWorkspace) {
      router.push("/workspaces");
      return;
    }
    setCreatingKey(tpl.key);
    setError(null);
    try {
      const created = await api.createAutomation(activeWorkspace.id, {
        name: tpl.name.replace(/^AI /, ""),
        template_key: tpl.key,
        creation_mode: "template",
        draft_step: 2,
      });
      setSelected(null);
      router.push(`/automations/${created.id}/builder`);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not create a draft from this template right now."
      );
    } finally {
      setCreatingKey(null);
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
          <Badge variant="accent">Template Library</Badge>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Start with a ready-made template
          </h1>
          <p className="text-sm sm:text-base text-muted-foreground max-w-2xl">
            Pick a simple starting point and customize it step by step in our Guided Builder. Every
            template works in Rule Mode with zero paid AI APIs required.
          </p>
        </div>

        {!activeWorkspace ? (
          <Alert variant="warning" title="Create a business workspace first">
            You can browse every template below. To save one as a draft, create a business workspace
            on the Workspaces page first.
          </Alert>
        ) : null}

        {error ? <Alert variant="danger">{error}</Alert> : null}

        {/* Search & Goal Filter */}
        <div className="space-y-3">
          <div className="relative max-w-md">
            <Search
              className="pointer-events-none absolute left-3.5 top-3 h-4.5 w-4.5 text-muted-foreground"
              aria-hidden="true"
            />
            <Input
              aria-label="Search templates"
              placeholder="Search templates (e.g., order, bakery, email, FAQ)..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="pl-10"
            />
          </div>

          <div className="flex flex-wrap gap-2" role="group" aria-label="Filter templates by goal">
            {GOAL_FILTERS.map((f) => {
              const active = goalFilter === f.key;
              return (
                <button
                  key={f.key}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setGoalFilter(f.key)}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors cursor-pointer border ${
                    active
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-border bg-surface text-muted-foreground hover:text-foreground hover:bg-surface-muted"
                  }`}
                >
                  {f.label}
                </button>
              );
            })}
          </div>
        </div>

        {loading ? (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <Skeleton key={i} className="h-56" />
            ))}
          </div>
        ) : templates.length === 0 ? (
          <EmptyState
            icon={<Search className="h-6 w-6" aria-hidden="true" />}
            title="No matching templates found"
            description="Try a broader search word or clear your filter to see all 12 templates."
            action={
              <Button
                variant="outline"
                onClick={() => {
                  setQuery("");
                  setGoalFilter("all");
                }}
              >
                Show all templates
              </Button>
            }
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {templates.map((tpl) => (
              <Card key={tpl.key} className="flex flex-col">
                <CardHeader className="flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="primary">{GOAL_LABEL_MAP[tpl.goal]}</Badge>
                    <Badge variant="accent">No AI required</Badge>
                  </div>
                  <CardTitle className="mt-1">{tpl.name}</CardTitle>
                  <CardDescription>{tpl.short_description}</CardDescription>
                  <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                    <span className="font-semibold text-foreground">Example:</span>{" "}
                    {tpl.example_use_case}
                  </p>
                  <div className="flex flex-wrap gap-1.5 pt-2">
                    {tpl.default_channels.map((ch) => (
                      <Badge key={ch} variant="neutral">
                        {CHANNEL_LABEL_MAP[ch]}
                      </Badge>
                    ))}
                  </div>
                </CardHeader>
                <CardFooter className="justify-between">
                  <Button variant="ghost" size="sm" onClick={() => setSelected(tpl)}>
                    <Info className="h-4 w-4" aria-hidden="true" />
                    Details
                  </Button>
                  <Button
                    size="sm"
                    loading={creatingKey === tpl.key}
                    onClick={() => handleUseTemplate(tpl)}
                  >
                    Use template
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </CardFooter>
              </Card>
            ))}
          </div>
        )}
      </motion.div>

      <Dialog
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        title={selected?.name ?? "Template details"}
        description={selected?.short_description}
      >
        {selected ? (
          <div className="space-y-4 text-sm">
            <div className="rounded-xl bg-surface-muted/70 p-3.5">
              <p className="font-semibold text-foreground">Example use case</p>
              <p className="mt-1 text-muted-foreground leading-relaxed">
                {selected.example_use_case}
              </p>
            </div>

            <div className="space-y-1.5">
              <p className="font-semibold text-foreground">Channels needed (connect in later phases)</p>
              <ul className="space-y-1.5">
                {selected.required_integrations.map((item) => (
                  <li
                    key={item.channel}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border px-3 py-2"
                  >
                    <div>
                      <p className="font-medium text-foreground">{item.label}</p>
                      <p className="text-xs text-muted-foreground">{item.why_needed}</p>
                    </div>
                    <Badge variant="warning">Not connected ({item.planned_phase})</Badge>
                  </li>
                ))}
              </ul>
            </div>

            <div className="space-y-1.5">
              <p className="font-semibold text-foreground">Information you&apos;ll want ready</p>
              <ul className="grid gap-1 sm:grid-cols-2">
                {selected.required_information.map((info) => (
                  <li key={info} className="flex items-center gap-2 text-muted-foreground text-xs">
                    <CheckCircle2 className="h-3.5 w-3.5 text-accent shrink-0" />
                    {info}
                  </li>
                ))}
              </ul>
            </div>

            <div className="space-y-1.5">
              <p className="font-semibold text-foreground">Example test prompts (Phase 4)</p>
              <div className="flex flex-wrap gap-1.5">
                {selected.testing_examples.map((ex) => (
                  <span
                    key={ex}
                    className="rounded-lg bg-surface-muted px-2.5 py-1 text-xs text-foreground"
                  >
                    “{ex}”
                  </span>
                ))}
              </div>
            </div>

            <div className="space-y-1.5">
              <p className="font-semibold text-foreground">Publishing checklist</p>
              <ol className="list-decimal pl-5 space-y-1 text-xs text-muted-foreground">
                {selected.publishing_instructions.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
            </div>

            <div className="sticky bottom-0 flex justify-end gap-2.5 border-t border-border bg-white dark:bg-[#111a2e] pt-3 pb-1">
              <Button variant="outline" onClick={() => setSelected(null)}>
                Close
              </Button>
              <Button
                loading={creatingKey === selected.key}
                onClick={() => handleUseTemplate(selected)}
              >
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                Start with this template
              </Button>
            </div>
          </div>
        ) : null}
      </Dialog>
    </AppShell>
  );
}
