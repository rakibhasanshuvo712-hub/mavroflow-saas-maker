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
  onboarding_completed_at: string | null;
  onboarding_dismissed_at: string | null;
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

export type GoalKey =
  | "support"
  | "sales"
  | "leads"
  | "appointments"
  | "email"
  | "social"
  | "custom";
export type ChannelKey = "website" | "messenger" | "instagram" | "whatsapp" | "email";
export type CapabilityKey =
  | "answer_questions"
  | "explain_products"
  | "recommend_products"
  | "collect_customer_details"
  | "create_orders"
  | "capture_leads"
  | "check_order_status"
  | "notify_human"
  | "escalate_complaints";
export type ToneKey = "friendly" | "professional" | "helpful" | "casual";
export type ResponseLengthKey = "short" | "balanced" | "detailed";
export type AutomationMode = "rule" | "local_ai" | "custom_ai";
export type AutomationStatus = "draft" | "ready_for_testing" | "published" | "paused" | "error";
export type CreationMode = "guided" | "describe" | "template";

export interface BusinessInfo {
  business_name: string;
  business_description: string;
  website_url: string;
  products_services: string;
  pricing: string;
  faqs: string;
  policies: string;
  contact_info: string;
}

export interface Personality {
  tone: ToneKey;
  language: LanguageCode;
  response_length: ResponseLengthKey;
  instructions: string;
}

export interface IntegrationRequirement {
  channel: ChannelKey;
  label: string;
  why_needed: string;
  planned_phase: string;
  connected: boolean;
}

export interface TemplateSummary {
  key: string;
  name: string;
  short_description: string;
  category: string;
  goal: GoalKey;
  example_use_case: string;
  recommended_mode: AutomationMode;
  default_channels: ChannelKey[];
  default_capabilities: CapabilityKey[];
  default_personality: Personality;
  required_integrations: IntegrationRequirement[];
  required_information: string[];
  testing_examples: string[];
  publishing_instructions: string[];
}

export interface TemplateDetail extends TemplateSummary {
  default_workflow: Record<string, unknown>;
}

export interface Automation {
  id: string;
  workspace_id: string;
  name: string;
  description: string | null;
  template_key: string;
  goal: GoalKey;
  mode: AutomationMode;
  status: AutomationStatus;
  creation_mode: CreationMode;
  channels: ChannelKey[];
  business_info: BusinessInfo;
  capabilities: CapabilityKey[];
  personality: Personality;
  draft_step: number;
  draft_summary: string[];
  workflow_draft: Record<string, unknown>;
  missing_items: string[];
  is_complete_for_testing: boolean;
  revision: number;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

export interface DescribeAutomationResponse {
  engine_used: "template_rule_matcher";
  ai_available: boolean;
  engine_note: string;
  suggested_name: string;
  confidence: "high" | "medium" | "low";
  matched_template: TemplateSummary;
  detected_goal: GoalKey;
  recommended_channels: ChannelKey[];
  recommended_capabilities: CapabilityKey[];
  recommended_personality: Personality;
  plain_summary: string[];
  missing_information: string[];
  draft_ready: boolean;
  workflow_draft: Record<string, unknown>;
}
