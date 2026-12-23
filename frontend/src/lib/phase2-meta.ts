import type {
  AutomationStatus,
  CapabilityKey,
  ChannelKey,
  GoalKey,
  ResponseLengthKey,
  ToneKey,
} from "./types";

export const GOAL_OPTIONS: {
  key: GoalKey;
  title: string;
  description: string;
  example: string;
  defaultTemplate: string;
}[] = [
  {
    key: "support",
    title: "Answer customer questions",
    description: "Reply politely to FAQs, opening hours, and policies automatically.",
    example: "e.g., “Where is your shop located?”",
    defaultTemplate: "customer_support",
  },
  {
    key: "sales",
    title: "Sell products",
    description: "Explain products, share pricing, and guide shoppers to order.",
    example: "e.g., “I want to order 2 items.”",
    defaultTemplate: "sales_assistant",
  },
  {
    key: "leads",
    title: "Collect leads",
    description: "Welcome interested visitors and gather their contact details.",
    example: "e.g., “Can someone call me with a quote?”",
    defaultTemplate: "lead_generation",
  },
  {
    key: "appointments",
    title: "Manage appointments",
    description: "Help customers pick a service and share preferred booking times.",
    example: "e.g., “Are you free Saturday morning?”",
    defaultTemplate: "appointment_booking",
  },
  {
    key: "email",
    title: "Reply to emails",
    description: "Organize incoming emails and prepare helpful, clear responses.",
    example: "e.g., “Please send your pricing sheet.”",
    defaultTemplate: "email_assistant",
  },
  {
    key: "social",
    title: "Automate social media",
    description: "Respond faster to frequent Facebook & Instagram messages.",
    example: "e.g., “Price please?” / “দাম কত?”",
    defaultTemplate: "social_media_reply",
  },
  {
    key: "custom",
    title: "Create a custom automation",
    description: "Mix and match channels and capabilities for your exact workflow.",
    example: "e.g., any unique business process",
    defaultTemplate: "custom",
  },
];

export const CHANNEL_OPTIONS: {
  key: ChannelKey;
  label: string;
  description: string;
  requirement: string;
  plannedPhase: string;
}[] = [
  {
    key: "website",
    label: "Website",
    description: "Add a friendly chat bubble right onto your website.",
    requirement: "No account needed yet — widget studio arrives in Phase 5.",
    plannedPhase: "Phase 5",
  },
  {
    key: "messenger",
    label: "Facebook Messenger",
    description: "Reply to customers who message your Facebook Page.",
    requirement: "Requires official Facebook Page authorization in Phase 7.",
    plannedPhase: "Phase 7",
  },
  {
    key: "instagram",
    label: "Instagram",
    description: "Answer DMs about products, prices, and availability.",
    requirement: "Requires Instagram Business account connection in Phase 7.",
    plannedPhase: "Phase 7",
  },
  {
    key: "whatsapp",
    label: "WhatsApp",
    description: "Assist customers on your official WhatsApp Business number.",
    requirement: "Requires WhatsApp Business setup & cost disclosure in Phase 8.",
    plannedPhase: "Phase 8",
  },
  {
    key: "email",
    label: "Email",
    description: "Draft and handle replies for incoming customer emails.",
    requirement: "Requires Email OAuth or IMAP/SMTP connection in Phase 8.",
    plannedPhase: "Phase 8",
  },
];

export const CAPABILITY_OPTIONS: {
  key: CapabilityKey;
  label: string;
  description: string;
}[] = [
  {
    key: "answer_questions",
    label: "Answer questions",
    description: "Look up accurate answers from your FAQs and policies.",
  },
  {
    key: "explain_products",
    label: "Explain products",
    description: "Describe what you offer, including sizes, features, and prices.",
  },
  {
    key: "recommend_products",
    label: "Recommend products",
    description: "Suggest the best option based on what the customer wants.",
  },
  {
    key: "collect_customer_details",
    label: "Collect customer details",
    description: "Politely ask for name, phone number, email, or delivery address.",
  },
  {
    key: "create_orders",
    label: "Create orders",
    description: "Gather order items and confirm details before saving.",
  },
  {
    key: "capture_leads",
    label: "Capture leads",
    description: "Save interested prospects so you can follow up later.",
  },
  {
    key: "check_order_status",
    label: "Check order status",
    description: "Look up whether an existing order is pending or shipped.",
  },
  {
    key: "notify_human",
    label: "Notify a human",
    description: "Alert you or a team member when the assistant needs help.",
  },
  {
    key: "escalate_complaints",
    label: "Escalate complaints",
    description: "Apologize politely and hand unhappy customers to your team.",
  },
];

export const TONE_OPTIONS: { key: ToneKey; label: string; sample: string }[] = [
  { key: "friendly", label: "Friendly", sample: "“Hi there! Happy to help you pick the right item.”" },
  {
    key: "professional",
    label: "Professional",
    sample: "“Hello, thank you for reaching out. Here are the details you requested.”",
  },
  {
    key: "helpful",
    label: "Helpful",
    sample: "“I can walk you through that step by step—first, which item do you need?”",
  },
  { key: "casual", label: "Casual", sample: "“Hey! Sure thing—here’s the price and delivery info.”" },
];

export const LENGTH_OPTIONS: { key: ResponseLengthKey; label: string; description: string }[] = [
  { key: "short", label: "Short", description: "1–2 quick sentences—great for DMs." },
  { key: "balanced", label: "Balanced", description: "Clear and helpful without feeling long." },
  { key: "detailed", label: "Detailed", description: "Thorough explanations with full context." },
];

export const STATUS_META: Record<
  AutomationStatus,
  { label: string; variant: "neutral" | "success" | "primary" | "warning" | "danger" }
> = {
  draft: { label: "Draft", variant: "neutral" },
  ready_for_testing: { label: "Ready for Testing", variant: "primary" },
  published: { label: "Published", variant: "success" },
  paused: { label: "Paused", variant: "warning" },
  error: { label: "Needs Attention", variant: "danger" },
};

export const DESCRIBE_EXAMPLES = [
  "I want an assistant that answers customer questions on my website, explains my products, and collects orders.",
  "Reply to Facebook and Instagram DMs asking for prices and save interested leads.",
  "Help salon customers request appointments on WhatsApp during working hours.",
  "আমি আমার ওয়েবসাইটে কাস্টমারের প্রশ্নের উত্তর দিতে এবং অর্ডার নিতে চাই।",
] as const;

export const CHANNEL_LABEL_MAP: Record<ChannelKey, string> = {
  website: "Website",
  messenger: "Facebook Messenger",
  instagram: "Instagram",
  whatsapp: "WhatsApp",
  email: "Email",
};

export const GOAL_LABEL_MAP: Record<GoalKey, string> = {
  support: "Support",
  sales: "Sales",
  leads: "Leads",
  appointments: "Appointments",
  email: "Email",
  social: "Social Media",
  custom: "Custom",
};

export const POPULAR_STARTERS: {
  templateKey: string;
  title: string;
  subtitle: string;
  badge: string;
}[] = [
  {
    templateKey: "order_collection",
    title: "Order Collector",
    subtitle: "Take product, quantity, and phone details cleanly—no missed orders.",
    badge: "Most popular",
  },
  {
    templateKey: "faq_assistant",
    title: "FAQ Helper",
    subtitle: "Answer opening hours, location, and pricing questions instantly.",
    badge: "No AI needed",
  },
  {
    templateKey: "social_media_reply",
    title: "Social DM Reply",
    subtitle: "Reply quickly to Facebook & Instagram “Price please?” messages.",
    badge: "EN & বাংলা",
  },
];

export const SAMPLE_BUSINESS_INFO = {
  business_description:
    "Friendly neighborhood bakery offering fresh breads, birthday cakes, and daily pastries with city delivery. (Sample text — replace with your real details.)",
  products_services:
    "Sourdough Loaf, Chocolate Fudge Cake (1lb / 2lb), Butter Croissant Box (6 pcs).",
  pricing:
    "Sourdough 350 BDT, Chocolate Cake 1,200 BDT/lb, Delivery fee 80 BDT inside city.",
  faqs:
    "Q: What are your hours? A: Open 9 AM – 8 PM daily.\nQ: How fast is delivery? A: Same-day or next-day inside the city.",
  policies:
    "Custom cakes require 24 hours notice. Cash on delivery and mobile banking accepted.",
  contact_info: "Phone/WhatsApp: +880 1XXX-XXXXXX (sample placeholder).",
};
