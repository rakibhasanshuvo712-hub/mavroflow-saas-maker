"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { ArrowRight } from "lucide-react";
import { BrandLogo } from "@/components/layout/brand-logo";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { useAuth } from "@/components/providers/auth-provider";
import { ApiError } from "@/lib/api-client";
import type { LanguageCode } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert } from "@/components/ui/feedback";
import { Input, Label, Select } from "@/components/ui/input";

export default function SignupPage() {
  const router = useRouter();
  const { user, loading, register } = useAuth();
  const [fullName, setFullName] = React.useState("");
  const [businessName, setBusinessName] = React.useState("");
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [language, setLanguage] = React.useState<LanguageCode>("en");
  const [error, setError] = React.useState<string | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  React.useEffect(() => {
    if (!loading && user) {
      router.replace("/dashboard");
    }
  }, [loading, user, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (fullName.trim().length < 2) {
      setError("Please enter your name (at least 2 characters).");
      return;
    }
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError("Please use at least 8 characters with at least one letter and one number.");
      return;
    }
    if (businessName.trim() && businessName.trim().length < 2) {
      setError("If adding a business name, please use at least 2 characters.");
      return;
    }
    setSubmitting(true);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        preferred_language: language,
        business_name: businessName.trim() || undefined,
      });
      router.push("/dashboard");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "We couldn't create your account right now. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <header className="flex h-16 items-center justify-between px-4 sm:px-6 max-w-5xl w-full mx-auto">
        <Link href="/">
          <BrandLogo />
        </Link>
        <ThemeToggle compact />
      </header>

      <main className="flex flex-1 items-center justify-center px-4 py-10">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
          className="w-full max-w-md"
        >
          <Card>
            <CardHeader className="space-y-2">
              <div className="flex flex-wrap gap-1.5 text-[11px] font-semibold text-accent-foreground">
                <span className="rounded-full bg-accent-soft px-2.5 py-0.5">
                  1. Sign up
                </span>
                <span className="text-muted-foreground">→</span>
                <span className="rounded-full bg-surface-muted px-2.5 py-0.5 text-muted-foreground">
                  2. Pick a template
                </span>
                <span className="text-muted-foreground">→</span>
                <span className="rounded-full bg-surface-muted px-2.5 py-0.5 text-muted-foreground">
                  3. Save your draft
                </span>
              </div>
              <CardTitle className="text-2xl font-bold">Create your account</CardTitle>
              <CardDescription>
                One quick form—add your business name now to jump straight into building.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-4">
                {error ? (
                  <Alert variant="danger" title="Please check your details">
                    {error}
                  </Alert>
                ) : null}

                <div className="space-y-1.5">
                  <Label htmlFor="signup-name">Your name</Label>
                  <Input
                    id="signup-name"
                    type="text"
                    autoComplete="name"
                    placeholder="e.g., Amina Rahman"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="signup-business">
                    Your business name{" "}
                    <span className="text-xs font-normal text-muted-foreground">
                      (optional — saves a step!)
                    </span>
                  </Label>
                  <Input
                    id="signup-business"
                    type="text"
                    placeholder="e.g., Green Leaf Bakery"
                    value={businessName}
                    onChange={(e) => setBusinessName(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="signup-email">Email address</Label>
                  <Input
                    id="signup-email"
                    type="email"
                    autoComplete="email"
                    placeholder="you@yourbusiness.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="signup-password">Password</Label>
                  <Input
                    id="signup-password"
                    type="password"
                    autoComplete="new-password"
                    placeholder="At least 8 characters with letters & numbers"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                  <p className="text-xs text-muted-foreground">
                    Tip: Mix a couple of words and numbers so it is easy to remember and hard to
                    guess.
                  </p>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="signup-language">Preferred language</Label>
                  <Select
                    id="signup-language"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                  >
                    <option value="en">English</option>
                    <option value="bn">Bangla (বাংলা)</option>
                    <option value="both">Both English & Bangla</option>
                  </Select>
                </div>

                <Button type="submit" size="lg" className="w-full" loading={submitting}>
                  Create account
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </form>

              <p className="mt-6 text-center text-sm text-muted-foreground">
                Already have an account?{" "}
                <Link href="/login" className="font-semibold text-primary hover:underline">
                  Sign in instead
                </Link>
              </p>
            </CardContent>
          </Card>
        </motion.div>
      </main>
    </div>
  );
}
