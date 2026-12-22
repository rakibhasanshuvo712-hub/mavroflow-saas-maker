"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowLeft, Sparkles } from "lucide-react";
import { BrandLogo } from "@/components/layout/brand-logo";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, Badge } from "@/components/ui/feedback";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { EmptyState, StepProgress } from "@/components/ui/patterns";

const SAMPLE_STEPS = [
  { label: "Choose goal" },
  { label: "Choose channels" },
  { label: "Add business info" },
  { label: "Test & publish" },
];

export default function DesignSystemPage() {
  const [step, setStep] = React.useState(2);

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="sticky top-0 z-30 border-b border-border bg-surface/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <Link href="/">
              <BrandLogo />
            </Link>
            <Badge variant="neutral" className="hidden sm:inline-flex">
              UI Design System
            </Badge>
          </div>
          <div className="flex items-center gap-2.5">
            <Link href="/dashboard">
              <Button variant="ghost" size="sm">
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Back
              </Button>
            </Link>
            <ThemeToggle compact />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
        <div className="space-y-2">
          <h1 className="text-3xl font-bold tracking-tight">MavroFlow Design System</h1>
          <p className="max-w-2xl text-base text-muted-foreground">
            Calm, approachable, bilingual-ready components built for non-technical business owners.
            Toggle Light, Dark, or System theme below to verify every surface and contrast pair.
          </p>
          <div className="pt-1">
            <ThemeToggle />
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Color palette & bilingual typography</CardTitle>
            <CardDescription>
              Plus Jakarta Sans paired with Noto Sans Bengali so English and বাংলা look balanced
              together.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="grid gap-3 sm:grid-cols-4">
              {[
                { name: "Primary", className: "bg-primary text-primary-foreground" },
                { name: "Accent", className: "bg-accent text-white dark:text-slate-950" },
                { name: "Surface Muted", className: "bg-surface-muted text-foreground border border-border" },
                { name: "Danger", className: "bg-danger text-white dark:text-slate-950" },
              ].map((swatch) => (
                <div
                  key={swatch.name}
                  className={`rounded-xl p-4 text-sm font-semibold ${swatch.className}`}
                >
                  {swatch.name}
                </div>
              ))}
            </div>
            <div className="rounded-xl border border-border bg-surface-muted/50 p-4 space-y-1">
              <p className="text-lg font-semibold">
                Tell us what you want to automate. We will guide you through building it.
              </p>
              <p className="text-base text-muted-foreground">
                আপনি কী অটোমেট করতে চান বলুন—আমরা ধাপে ধাপে আপনাকে সাহায্য করব।
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Buttons & badges</CardTitle>
            <CardDescription>
              Clear visual hierarchy with one strong primary action per section.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-2.5">
              <Button variant="primary">Primary Action</Button>
              <Button variant="accent">Accent Action</Button>
              <Button variant="secondary">Secondary</Button>
              <Button variant="outline">Outline</Button>
              <Button variant="ghost">Ghost</Button>
              <Button variant="danger">Delete</Button>
              <Button loading>Saving...</Button>
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge variant="neutral">Neutral</Badge>
              <Badge variant="primary">Primary</Badge>
              <Badge variant="accent">Accent</Badge>
              <Badge variant="success">Ready</Badge>
              <Badge variant="warning">Upcoming</Badge>
              <Badge variant="danger">Needs attention</Badge>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Plain-language feedback alerts</CardTitle>
            <CardDescription>Every alert explains what happened and what to do next.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Alert variant="info" title="Helpful tip">
              You can start with simple rules—no paid AI key is required.
            </Alert>
            <Alert variant="success" title="Saved">
              Your workspace details are up to date.
            </Alert>
            <Alert variant="warning" title="Not published yet">
              Test your setup once before turning it on for customers.
            </Alert>
            <Alert variant="danger" title="Action needed">
              That website link looks incomplete. Try starting with https://.
            </Alert>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Accessible form controls</CardTitle>
            <CardDescription>
              Large touch targets, clear labels, and high-contrast focus rings.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="ds-input">Business name</Label>
              <Input id="ds-input" placeholder="e.g., Sunny Corner Cafe" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="ds-select">Tone</Label>
              <Select id="ds-select" defaultValue="friendly">
                <option value="friendly">Friendly</option>
                <option value="professional">Professional</option>
                <option value="helpful">Helpful</option>
                <option value="casual">Casual</option>
              </Select>
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="ds-area">Plain-language notes</Label>
              <Textarea id="ds-area" placeholder="Describe how you greet customers..." />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Step progress indicator (Phase 2 preview component)</CardTitle>
            <CardDescription>
              Interactive preview of the reusable progress strip built for the Guided Builder.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <StepProgress steps={SAMPLE_STEPS} currentStep={step} />
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setStep((s) => Math.max(1, s - 1))}
              >
                Previous step
              </Button>
              <Button
                size="sm"
                onClick={() => setStep((s) => Math.min(SAMPLE_STEPS.length + 1, s + 1))}
              >
                Next step
              </Button>
            </div>
          </CardContent>
        </Card>

        <EmptyState
          icon={<Sparkles className="h-6 w-6" aria-hidden="true" />}
          title="Friendly empty state pattern"
          description="Empty screens always explain what belongs here and offer a single clear next step instead of leaving users guessing."
        />
      </main>
    </div>
  );
}
