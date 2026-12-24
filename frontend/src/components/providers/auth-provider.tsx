"use client";

import * as React from "react";
import { api, ApiError } from "@/lib/api-client";
import type { LanguageCode, ThemePreference, User, Workspace } from "@/lib/types";
import { useTheme } from "./theme-provider";

const ACTIVE_WS_KEY = "mavroflow-active-workspace";
// Non-sensitive UX hint so anonymous visitors on public pages skip wasted 401 calls.
// Authorization is ALWAYS enforced server-side via HttpOnly session cookies.
const SESSION_HINT_KEY = "mavroflow-has-session";
const PUBLIC_PATHS = new Set(["/", "/design-system"]);

interface AuthContextValue {
  user: User | null;
  workspaces: Workspace[];
  activeWorkspace: Workspace | null;
  loading: boolean;
  workspacesReady: boolean;
  setActiveWorkspaceId: (workspaceId: string) => void;
  refreshSession: () => Promise<void>;
  refreshWorkspaces: () => Promise<Workspace[]>;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_language: LanguageCode;
    business_name?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  updateProfile: (payload: {
    full_name?: string;
    preferred_language?: LanguageCode;
    theme_preference?: ThemePreference;
  }) => Promise<User>;
  updateOnboarding: (action: "complete" | "dismiss" | "reset") => Promise<User>;
}

const AuthContext = React.createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { setPreference } = useTheme();
  const [user, setUser] = React.useState<User | null>(null);
  const [workspaces, setWorkspaces] = React.useState<Workspace[]>([]);
  const [activeWorkspaceId, setActiveWsIdState] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [workspacesReady, setWorkspacesReady] = React.useState(false);

  const pickActiveWorkspace = React.useCallback((list: Workspace[], preferredId?: string | null) => {
    if (list.length === 0) {
      setActiveWsIdState(null);
      window.localStorage.removeItem(ACTIVE_WS_KEY);
      return;
    }
    const stored = preferredId ?? window.localStorage.getItem(ACTIVE_WS_KEY);
    const match = list.find((w) => w.id === stored);
    const chosenId = match ? match.id : list[0].id;
    setActiveWsIdState(chosenId);
    window.localStorage.setItem(ACTIVE_WS_KEY, chosenId);
  }, []);

  const refreshWorkspaces = React.useCallback(async (): Promise<Workspace[]> => {
    const list = await api.listWorkspaces();
    setWorkspaces(list);
    pickActiveWorkspace(list);
    setWorkspacesReady(true);
    return list;
  }, [pickActiveWorkspace]);

  const refreshSession = React.useCallback(async () => {
    try {
      const me = await api.getMe();
      setUser(me);
      window.localStorage.setItem(SESSION_HINT_KEY, "1");
      setPreference(me.theme_preference);
      const list = await api.listWorkspaces();
      setWorkspaces(list);
      pickActiveWorkspace(list);
      setWorkspacesReady(true);
    } catch (err) {
      if (err instanceof ApiError && (err.status === 401 || err.status === 0)) {
        setUser(null);
        setWorkspaces([]);
        setActiveWsIdState(null);
        setWorkspacesReady(false);
        window.localStorage.removeItem(SESSION_HINT_KEY);
      }
    } finally {
      setLoading(false);
    }
  }, [pickActiveWorkspace, setPreference]);

  React.useEffect(() => {
    const pathname = typeof window !== "undefined" ? window.location.pathname : "";
    const hasHint =
      typeof window !== "undefined" && window.localStorage.getItem(SESSION_HINT_KEY) === "1";
    if (!hasHint && PUBLIC_PATHS.has(pathname)) {
      setLoading(false);
      return;
    }
    void refreshSession();
  }, [refreshSession]);

  const setActiveWorkspaceId = React.useCallback((workspaceId: string) => {
    setActiveWsIdState(workspaceId);
    window.localStorage.setItem(ACTIVE_WS_KEY, workspaceId);
  }, []);

  const login = React.useCallback(
    async (email: string, password: string) => {
      const res = await api.login({ email, password });
      window.localStorage.setItem(SESSION_HINT_KEY, "1");
      setUser(res.user);
      setPreference(res.user.theme_preference);
      const list = await api.listWorkspaces();
      setWorkspaces(list);
      pickActiveWorkspace(list);
      setWorkspacesReady(true);
    },
    [pickActiveWorkspace, setPreference]
  );

  const register = React.useCallback(
    async (payload: {
      full_name: string;
      email: string;
      password: string;
      preferred_language: LanguageCode;
      business_name?: string;
    }) => {
      setWorkspacesReady(false);
      const res = await api.register(payload);
      window.localStorage.setItem(SESSION_HINT_KEY, "1");
      setUser(res.user);
      if (payload.business_name?.trim()) {
        const list = await api.listWorkspaces();
        setWorkspaces(list);
        pickActiveWorkspace(list);
      } else {
        setWorkspaces([]);
        setActiveWsIdState(null);
        window.localStorage.removeItem(ACTIVE_WS_KEY);
      }
      setWorkspacesReady(true);
    },
    [pickActiveWorkspace]
  );

  const logout = React.useCallback(async () => {
    try {
      await api.logout();
    } finally {
      setUser(null);
      setWorkspaces([]);
      setActiveWsIdState(null);
      setWorkspacesReady(false);
      window.localStorage.removeItem(ACTIVE_WS_KEY);
      window.localStorage.removeItem(SESSION_HINT_KEY);
    }
  }, []);

  const updateProfile = React.useCallback(
    async (payload: {
      full_name?: string;
      preferred_language?: LanguageCode;
      theme_preference?: ThemePreference;
    }) => {
      const updated = await api.updateMe(payload);
      setUser(updated);
      if (payload.theme_preference) {
        setPreference(payload.theme_preference);
      }
      return updated;
    },
    [setPreference]
  );

  const updateOnboarding = React.useCallback(async (action: "complete" | "dismiss" | "reset") => {
    const updated = await api.updateOnboarding(action);
    setUser(updated);
    return updated;
  }, []);

  const activeWorkspace = React.useMemo(
    () => workspaces.find((w) => w.id === activeWorkspaceId) ?? workspaces[0] ?? null,
    [workspaces, activeWorkspaceId]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        workspaces,
        activeWorkspace,
        loading,
        workspacesReady,
        setActiveWorkspaceId,
        refreshSession,
        refreshWorkspaces,
        login,
        register,
        logout,
        updateProfile,
        updateOnboarding,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = React.useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
