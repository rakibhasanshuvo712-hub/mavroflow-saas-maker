"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { Compass, KeyRound, Palette, UserRound } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { useAuth } from "@/components/providers/auth-provider";
import { api, ApiError } from "@/lib/api-client";
import type { LanguageCode, ThemePreference } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert } from "@/components/ui/feedback";
import { Input, Label, Select } from "@/components/ui/input";
import { PasswordChecklist, PasswordInput } from "@/components/ui/password-field";

export default function SettingsPage() {
  const { user, updateProfile, updateOnboarding } = useAuth();
  const [fullName, setFullName] = React.useState(user?.full_name ?? "");
  const [language, setLanguage] = React.useState<LanguageCode>(user?.preferred_language ?? "en");
  const [profileMsg, setProfileMsg] = React.useState<{ type: "success" | "danger"; text: string } | null>(
    null
  );
  const [profileSaving, setProfileSaving] = React.useState(false);

  const [currentPassword, setCurrentPassword] = React.useState("");
  const [newPassword, setNewPassword] = React.useState("");
  const [passwordMsg, setPasswordMsg] = React.useState<{ type: "success" | "danger"; text: string } | null>(
    null
  );
  const [passwordSaving, setPasswordSaving] = React.useState(false);
  const [themeMsg, setThemeMsg] = React.useState<string | null>(null);
  const [guideMsg, setGuideMsg] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setLanguage(user.preferred_language);
    }
  }, [user]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileMsg(null);
    setProfileSaving(true);
    try {
      await updateProfile({ full_name: fullName.trim(), preferred_language: language });
      setProfileMsg({ type: "success", text: "Your profile preferences have been saved." });
    } catch (err) {
      setProfileMsg({
        type: "danger",
        text: err instanceof ApiError ? err.message : "Could not save your profile right now.",
      });
    } finally {
      setProfileSaving(false);
    }
  };

  const handleThemeSync = async (next: ThemePreference) => {
    setThemeMsg("Saving...");
    try {
      await updateProfile({ theme_preference: next });
      setThemeMsg(`Saved "${next}" theme to your account.`);
    } catch {
      setThemeMsg("Applied locally for this browser.");
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPasswordMsg(null);
    if (newPassword.length < 8 || !/[A-Za-z]/.test(newPassword) || !/\d/.test(newPassword)) {
      setPasswordMsg({
        type: "danger",
        text: "Please use at least 8 characters with at least one letter and one number.",
      });
      return;
    }
    setPasswordSaving(true);
    try {
      const res = await api.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      setPasswordMsg({ type: "success", text: res.message });
    } catch (err) {
      setPasswordMsg({
        type: "danger",
        text: err instanceof ApiError ? err.message : "Could not change your password right now.",
      });
    } finally {
      setPasswordSaving(false);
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
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Account settings</h1>
          <p className="text-sm sm:text-base text-muted-foreground">
            Update your name, language, appearance theme, and password anytime.
          </p>
        </div>

        {/* Profile */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <UserRound className="h-5 w-5 text-primary" aria-hidden="true" />
              <CardTitle>Personal details</CardTitle>
            </div>
            <CardDescription>Signed in as {user?.email}</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSaveProfile} className="space-y-4 max-w-lg">
              {profileMsg ? (
                <Alert variant={profileMsg.type}>{profileMsg.text}</Alert>
              ) : null}

              <div className="space-y-1.5">
                <Label htmlFor="settings-name">Full name</Label>
                <Input
                  id="settings-name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="settings-language">Preferred language</Label>
                <Select
                  id="settings-language"
                  value={language}
                  onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                >
                  <option value="en">English</option>
                  <option value="bn">Bangla (বাংলা)</option>
                  <option value="both">Both English & Bangla</option>
                </Select>
              </div>

              <Button type="submit" loading={profileSaving}>
                Save profile
              </Button>
            </form>
          </CardContent>
        </Card>

        {/* Appearance */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Palette className="h-5 w-5 text-primary" aria-hidden="true" />
              <CardTitle>Appearance</CardTitle>
            </div>
            <CardDescription>
              Choose light mode, dark mode, or follow your device&apos;s setting automatically.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <ThemeToggle onSelect={handleThemeSync} />
            {themeMsg ? <p className="text-xs text-muted-foreground">{themeMsg}</p> : null}
          </CardContent>
        </Card>

        {/* Quick Start Guide */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Compass className="h-5 w-5 text-primary" aria-hidden="true" />
              <CardTitle>Quick start guide</CardTitle>
            </div>
            <CardDescription>
              Reopen the 3-step beginner checklist on your Home screen anytime.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2">
            <Button
              variant="outline"
              size="sm"
              onClick={async () => {
                await updateOnboarding("reset");
                setGuideMsg("The quick start guide is back on your Home screen.");
              }}
            >
              Show quick start guide again
            </Button>
            {guideMsg ? <p className="text-xs text-success">{guideMsg}</p> : null}
          </CardContent>
        </Card>

        {/* Security */}
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <KeyRound className="h-5 w-5 text-primary" aria-hidden="true" />
              <CardTitle>Change password</CardTitle>
            </div>
            <CardDescription>
              Changing your password keeps this browser signed in and safely signs out any other
              devices.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleChangePassword} className="space-y-4 max-w-lg">
              {passwordMsg ? (
                <Alert variant={passwordMsg.type}>{passwordMsg.text}</Alert>
              ) : null}

              <div className="space-y-1.5">
                <Label htmlFor="current-password">Current password</Label>
                <PasswordInput
                  id="current-password"
                  autoComplete="current-password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="new-password">New password</Label>
                <PasswordInput
                  id="new-password"
                  autoComplete="new-password"
                  placeholder="Choose a new password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                />
                <PasswordChecklist password={newPassword} />
              </div>

              <Button type="submit" variant="secondary" loading={passwordSaving}>
                Update password
              </Button>
            </form>
          </CardContent>
        </Card>
      </motion.div>
    </AppShell>
  );
}
