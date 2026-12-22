export type LanguageCode = "en" | "bn" | "both";
export type ThemePreference = "system" | "light" | "dark";
export type WorkspaceRole = "owner" | "admin" | "member" | "viewer";

export interface User {
  id: string;
  email: string;
  full_name: string;
  preferred_language: LanguageCode;
  theme_preference: ThemePreference;
  is_platform_admin: boolean;
  created_at: string;
}

export interface AuthResponse {
  user: User;
  access_token: string;
  expires_in: number;
}

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  business_category: string | null;
  description: string | null;
  default_language: LanguageCode;
  timezone: string;
  website_url: string | null;
  is_demo: boolean;
  role: WorkspaceRole;
  member_count: number;
  created_at: string;
  updated_at: string;
}

export interface AuditLogItem {
  id: string;
  workspace_id: string | null;
  actor_user_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  summary: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface ActivityListResponse {
  items: AuditLogItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface HealthReadyResponse {
  status: "ready" | "degraded";
  database: "connected" | "unreachable";
  dialect: string;
  phase: number;
}

export interface ApiErrorDetail {
  field: string;
  message: string;
}
