"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bot,
  Building2,
  ChevronDown,
  Home,
  LayoutTemplate,
  LogOut,
  Menu,
  Palette,
  Plus,
  Settings,
  X,
} from "lucide-react";
import { useAuth } from "@/components/providers/auth-provider";
import { WorkspaceFormDialog } from "@/components/workspace/workspace-form-dialog";
import { Badge } from "@/components/ui/feedback";
import { Skeleton } from "@/components/ui/patterns";
import { cn, ROLE_LABELS } from "@/lib/utils";
import { BrandLogo } from "./brand-logo";
import { ThemeToggle } from "./theme-toggle";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Home", icon: Home },
  { href: "/automations", label: "Automations", icon: Bot },
  { href: "/templates", label: "Templates", icon: LayoutTemplate },
  { href: "/workspaces", label: "Workspaces", icon: Building2 },
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "/design-system", label: "Design System", icon: Palette },
] as const;

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    user,
    workspaces,
    activeWorkspace,
    loading,
    setActiveWorkspaceId,
    refreshWorkspaces,
    logout,
  } = useAuth();
  const [menuOpen, setMenuOpen] = React.useState(false);
  const [wsDropdownOpen, setWsDropdownOpen] = React.useState(false);
  const [createOpen, setCreateOpen] = React.useState(false);
  const dropdownRef = React.useRef<HTMLDivElement>(null);
  const signingOutRef = React.useRef(false);

  React.useEffect(() => {
    if (!loading && !user && !signingOutRef.current) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  React.useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setWsDropdownOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-background p-6">
        <div className="mx-auto max-w-6xl space-y-6">
          <div className="flex items-center justify-between">
            <Skeleton className="h-9 w-40" />
            <Skeleton className="h-10 w-24" />
          </div>
          <Skeleton className="h-36 w-full" />
          <div className="grid gap-4 md:grid-cols-3">
            <Skeleton className="h-32" />
            <Skeleton className="h-32" />
            <Skeleton className="h-32" />
          </div>
        </div>
      </div>
    );
  }

  const handleLogout = async () => {
    signingOutRef.current = true;
    await logout();
    router.replace("/");
  };

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col lg:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:sticky lg:top-0 lg:h-screen lg:flex lg:w-68 lg:shrink-0 lg:flex-col lg:border-r lg:border-border lg:bg-surface">
        <div className="flex h-18 items-center justify-between px-5 border-b border-border">
          <Link href="/dashboard" className="focus-visible:outline-none">
            <BrandLogo />
          </Link>
        </div>

        <div className="px-4 pt-4">
          <div className="relative" ref={dropdownRef}>
            <button
              type="button"
              onClick={() => setWsDropdownOpen((v) => !v)}
              aria-expanded={wsDropdownOpen}
              className="flex w-full items-center justify-between gap-2 rounded-xl border border-border bg-surface-muted/70 px-3 py-2.5 text-left hover:bg-surface-muted transition-colors cursor-pointer"
            >
              <div className="min-w-0">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                  Business Workspace
                </p>
                <p className="truncate text-sm font-semibold text-foreground">
                  {activeWorkspace ? activeWorkspace.name : "Create your first"}
                </p>
              </div>
              <ChevronDown
                className={cn(
                  "h-4 w-4 shrink-0 text-muted-foreground transition-transform",
                  wsDropdownOpen && "rotate-180"
                )}
                aria-hidden="true"
              />
            </button>

            {wsDropdownOpen ? (
              <div className="absolute left-0 right-0 z-30 mt-2 rounded-xl border border-border bg-surface p-1.5 shadow-xl">
                {workspaces.length > 0 ? (
                  <div className="max-h-56 overflow-y-auto space-y-0.5">
                    {workspaces.map((ws) => {
                      const active = ws.id === activeWorkspace?.id;
                      return (
                        <button
                          key={ws.id}
                          type="button"
                          onClick={() => {
                            setActiveWorkspaceId(ws.id);
                            setWsDropdownOpen(false);
                          }}
                          className={cn(
                            "flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-sm transition-colors cursor-pointer",
                            active
                              ? "bg-primary/10 text-primary font-semibold"
                              : "text-foreground hover:bg-surface-muted"
                          )}
                        >
                          <span className="truncate">{ws.name}</span>
                          <span className="text-[11px] text-muted-foreground">
                            {ROLE_LABELS[ws.role] ?? ws.role}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                ) : (
                  <p className="px-2.5 py-2 text-xs text-muted-foreground">
                    No business workspaces yet.
                  </p>
                )}
                <div className="mt-1 border-t border-border pt-1">
                  <button
                    type="button"
                    onClick={() => {
                      setWsDropdownOpen(false);
                      setCreateOpen(true);
                    }}
                    className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium text-primary hover:bg-primary/8 transition-colors cursor-pointer"
                  >
                    <Plus className="h-4 w-4" aria-hidden="true" />
                    New workspace
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-5 space-y-1" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors",
                  active
                    ? "bg-primary/10 text-primary font-semibold"
                    : "text-muted-foreground hover:bg-surface-muted hover:text-foreground"
                )}
              >
                <Icon className="h-4.5 w-4.5 shrink-0" aria-hidden="true" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-border p-4 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <Badge variant="accent">Phase 2 Active</Badge>
            <ThemeToggle compact />
          </div>
          <div className="flex items-center justify-between gap-2 rounded-xl bg-surface-muted/70 px-3 py-2.5">
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-foreground">{user.full_name}</p>
              <p className="truncate text-xs text-muted-foreground">{user.email}</p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              aria-label="Sign out"
              title="Sign out"
              className="rounded-lg p-1.5 text-muted-foreground hover:bg-surface hover:text-danger transition-colors cursor-pointer"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Header */}
      <header className="sticky top-0 z-40 flex h-16 items-center justify-between border-b border-border bg-surface/95 px-4 backdrop-blur lg:hidden">
        <Link href="/dashboard">
          <BrandLogo />
        </Link>
        <div className="flex items-center gap-2">
          <ThemeToggle compact />
          <button
            type="button"
            onClick={() => setMenuOpen((v) => !v)}
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-border bg-surface text-foreground cursor-pointer"
          >
            {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </header>

      {/* Mobile Drawer */}
      {menuOpen ? (
        <div className="border-b border-border bg-surface px-4 pb-4 pt-2 lg:hidden space-y-3">
          {/* Mobile workspace quick switcher */}
          <div className="rounded-xl border border-border bg-surface-muted/60 p-2.5 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                Workspace
              </span>
              <button
                type="button"
                onClick={() => {
                  setMenuOpen(false);
                  setCreateOpen(true);
                }}
                className="inline-flex items-center gap-1 text-xs font-semibold text-primary cursor-pointer"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                New
              </button>
            </div>
            {workspaces.length > 0 ? (
              <select
                aria-label="Switch business workspace"
                value={activeWorkspace?.id ?? ""}
                onChange={(e) => setActiveWorkspaceId(e.target.value)}
                className="h-10 w-full rounded-lg border border-border bg-surface px-2.5 text-sm font-medium text-foreground"
              >
                {workspaces.map((ws) => (
                  <option key={ws.id} value={ws.id}>
                    {ws.name} ({ROLE_LABELS[ws.role] ?? ws.role})
                  </option>
                ))}
              </select>
            ) : (
              <p className="text-xs text-muted-foreground">No workspaces yet.</p>
            )}
          </div>
          <nav className="space-y-1" aria-label="Mobile navigation">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMenuOpen(false)}
                  className={cn(
                    "flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium",
                    active
                      ? "bg-primary/10 text-primary font-semibold"
                      : "text-muted-foreground hover:bg-surface-muted hover:text-foreground"
                  )}
                >
                  <Icon className="h-4.5 w-4.5" aria-hidden="true" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="flex items-center justify-between border-t border-border pt-3">
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">{user.full_name}</p>
              <p className="truncate text-xs text-muted-foreground">{user.email}</p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold text-danger hover:bg-danger-soft cursor-pointer"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              Sign out
            </button>
          </div>
        </div>
      ) : null}

      {/* Main Content */}
      <main className="flex-1 px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
        <div className="mx-auto max-w-5xl">{children}</div>
      </main>

      <WorkspaceFormDialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        onSaved={async (created) => {
          await refreshWorkspaces();
          setActiveWorkspaceId(created.id);
        }}
      />
    </div>
  );
}
