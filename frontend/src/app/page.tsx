"use client";

import * as React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Languages,
  MessageSquareHeart,
  ShieldCheck,
  Wand2,
} from "lucide-react";
import { BrandLogo } from "@/components/layout/brand-logo";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { useAuth } from "@/components/providers/auth-provider";
import { POPULAR_STARTERS } from "@/lib/phase2-meta";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/feedback";

const PROMISE_STEPS = [
  "Choose what you want to automate",
  "Pick where it should work",
  "Add your business info",
  "Test safely before going live",
] as const;

const HIGHLIGHTS = [
  {
    icon: Wand2,
    title: "Guided, zero-code creation",
    description:
      "Answer one plain-language question at a time with examples and helpful defaults. Never start on a confusing blank screen.",
  },
  {
    icon: Bot,
    title: "No paid AI required",
    description:
      "Run simple rule-based automations with zero AI cost, or connect locally hosted open-source AI when you are ready.",
  },
  {
    icon: Languages,
    title: "Built for English & Bangla",
    description:
      "Designed from day one for global small businesses, online shops, restaurants, and creators—in English, বাংলা, or both.",
  },
  {
    icon: ShieldCheck,
    title: "Private business workspaces",
    description:
      "Every business gets its own isolated workspace so your settings, future knowledge, and conversations stay completely separate.",
  },
] as const;

export default function LandingPage() {
  const { user, loading } = useAuth();

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="sticky top-0 z-30 border-b border-border/80 bg-surface/90 backdrop-blur">
        <div className="mx-auto flex h-18 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <Link href="/">
            <BrandLogo />
          </Link>
          <div className="flex items-center gap-2.5">
            <Link
              href="/design-system"
              className="hidden text-sm font-medium text-muted-foreground hover:text-foreground transition-colors sm:inline-block px-2"
            >
              Design System
            </Link>
            <ThemeToggle compact />
            {!loading && user ? (
              <Link href="/dashboard">
                <Button size="sm">
                  Open Home
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </Link>
            ) : (
              <>
                <Link href="/login">
                  <Button variant="ghost" size="sm">
                    Sign in
                  </Button>
                </Link>
                <Link href="/signup">
                  <Button size="sm">Get started free</Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="relative overflow-hidden border-b border-border">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_top,rgba(37,99,235,0.12),transparent_55%),radial-gradient(ellipse_at_bottom_right,rgba(13,148,136,0.10),transparent_50%)]"
          />
          <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
              className="max-w-3xl space-y-6"
            >
              <Badge variant="accent">No-Code AI Automation & Agent Builder SaaS</Badge>
              <h1 className="text-4xl font-bold tracking-tight text-foreground sm:text-5xl lg:text-[3.5rem] lg:leading-[1.1]">
                Build Your AI.{" "}
                <span className="bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
                  Automate Your World.
                </span>
              </h1>
              <p className="text-lg leading-relaxed text-muted-foreground sm:text-xl">
                Tell us what you want to automate. We will guide you through building it—with plain
                language, clear examples, and zero coding required.
              </p>
              <p className="text-sm sm:text-base text-muted-foreground">
                আপনি কী অটোমেট করতে চান বলুন—সহজ বাংলা বা ইংরেজিতে ধাপে ধাপে তৈরি করুন, কোনো
                কোডিং ছাড়াই।
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-2">
                <Link href={user ? "/dashboard" : "/signup"}>
                  <Button size="lg">
                    {user ? "Go to your workspace" : "Create your free workspace"}
                    <ArrowRight className="h-4.5 w-4.5" aria-hidden="true" />
                  </Button>
                </Link>
                <Link href="/design-system">
                  <Button variant="outline" size="lg">
                    Preview UI design system
                  </Button>
                </Link>
              </div>

              <div className="pt-4">
                <ul className="grid gap-2.5 sm:grid-cols-2 max-w-2xl">
                  {PROMISE_STEPS.map((step) => (
                    <li
                      key={step}
                      className="flex items-center gap-2 text-sm font-medium text-foreground"
                    >
                      <CheckCircle2 className="h-4.5 w-4.5 shrink-0 text-accent" aria-hidden="true" />
                      {step}
                    </li>
                  ))}
                </ul>
              </div>
            </motion.div>
          </div>
        </section>

        {/* How it works in 3 tiny steps */}
        <section className="mx-auto max-w-6xl px-4 pt-14 sm:px-6 sm:pt-18">
          <div className="mb-8 max-w-2xl space-y-2">
            <Badge variant="primary">Super simple</Badge>
            <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
              How it works in 3 tiny steps
            </h2>
            <p className="text-base text-muted-foreground">
              If you can answer simple everyday questions, you can build an automation with
              MavroFlow.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            {[
              {
                step: "1",
                title: "Name your business",
                desc: "Sign up and add your business name in one short form. Your data stays completely private.",
              },
              {
                step: "2",
                title: "Pick a ready-made idea",
                desc: "Choose from 12 templates—or just describe what you want in English or বাংলা.",
              },
              {
                step: "3",
                title: "Answer simple questions",
                desc: "Add your FAQs, pick a friendly tone, review the plain-language plan, and save automatically.",
              },
            ].map((item) => (
              <Card key={item.step}>
                <CardHeader>
                  <span className="mb-2 flex h-9 w-9 items-center justify-center rounded-full bg-primary text-sm font-bold text-primary-foreground">
                    {item.step}
                  </span>
                  <CardTitle>{item.title}</CardTitle>
                  <CardDescription>{item.desc}</CardDescription>
                </CardHeader>
              </Card>
            ))}
          </div>

          <div className="mt-12 space-y-4">
            <div className="flex flex-wrap items-end justify-between gap-2">
              <div>
                <h3 className="text-xl font-bold tracking-tight">Popular ready-made ideas</h3>
                <p className="text-sm text-muted-foreground">
                  Start from what other small businesses use most—zero coding, zero paid AI APIs.
                </p>
              </div>
              <Link
                href={user ? "/templates" : "/signup"}
                className="text-sm font-semibold text-primary hover:underline"
              >
                See all 12 templates →
              </Link>
            </div>
            <div className="grid gap-4 sm:grid-cols-3">
              {POPULAR_STARTERS.map((starter) => (
                <Link
                  key={starter.templateKey}
                  href={user ? "/templates" : "/signup"}
                  className="block group"
                >
                  <Card className="h-full transition-colors group-hover:border-primary/50">
                    <CardHeader>
                      <Badge variant="accent" className="w-fit">
                        {starter.badge}
                      </Badge>
                      <CardTitle className="mt-1">{starter.title}</CardTitle>
                      <CardDescription>{starter.subtitle}</CardDescription>
                    </CardHeader>
                  </Card>
                </Link>
              ))}
            </div>
          </div>
        </section>

        {/* Plain-language highlights */}
        <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
          <div className="mb-10 max-w-2xl space-y-2">
            <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
              Made for business owners, not engineers
            </h2>
            <p className="text-base text-muted-foreground">
              You don&apos;t need to understand servers, APIs, or programming to set up a helpful
              assistant for your shop, agency, restaurant, or service business.
            </p>
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            {HIGHLIGHTS.map((item) => {
              const Icon = item.icon;
              return (
                <Card key={item.title}>
                  <CardHeader>
                    <div className="mb-2 flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <CardTitle>{item.title}</CardTitle>
                    <CardDescription>{item.description}</CardDescription>
                  </CardHeader>
                </Card>
              );
            })}
          </div>

          {/* Transparent Release Status */}
          <Card className="mt-10 border-primary/20 bg-primary/4">
            <CardContent className="flex flex-col gap-4 pt-6 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-3">
                <MessageSquareHeart
                  className="mt-0.5 h-5 w-5 shrink-0 text-primary"
                  aria-hidden="true"
                />
                <div className="space-y-1">
                  <p className="text-sm font-semibold text-foreground">
                    Current release: Phase 2 — Onboarding, Guided Builder &amp; 12 Templates
                  </p>
                  <p className="text-sm text-muted-foreground">
                    Create isolated business workspaces, follow the beginner quick start, explore 12
                    ready-made templates, describe what you want in plain English or Bangla, and
                    auto-save drafts in our step-by-step Guided Builder. Next up in Phase 3: the
                    custom Python execution engine.
                  </p>
                </div>
              </div>
              <Link href="/signup" className="shrink-0">
                <Button variant="primary" size="sm">
                  Try Phase 2
                </Button>
              </Link>
            </CardContent>
          </Card>
        </section>
      </main>

      <footer className="border-t border-border bg-surface py-8">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-4 sm:flex-row sm:items-center sm:px-6">
          <BrandLogo showTagline />
          <p className="text-xs text-muted-foreground">
            MavroFlow — Honest no-code automation. Built phase by phase.
          </p>
        </div>
      </footer>
    </div>
  );
}
