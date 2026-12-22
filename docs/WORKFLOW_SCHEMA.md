# MavroFlow — Workflow JSON Schema Specification

The machine-readable JSON Schema (Draft 2020-12) lives at [workflow.schema.json](./workflow.schema.json).

> **Important for UX:** End users **never** see or edit raw JSON. This schema is the internal contract shared between Mode A (Guided Builder), Mode B (Describe What You Want), Mode C (React Flow Visual Editor), the Validator (Phase 4), and the Custom Python Execution Engine (Phase 3).

## 1. Design Goals

1. **Deterministic & Validatable:** Every workflow can be statically checked for broken edges, unreachable nodes, missing credentials, missing required inputs, and infinite loops *before* publishing.
2. **Rule Mode Friendly:** AI nodes are strictly optional. Every trigger, condition, and action works cleanly with zero AI models.
3. **Human-Readable Explanations:** Every node supports a plain-language `label` and `description` used directly in Step 6 (*Review Automation*) and Step 7 (*Test Your Automation*).
4. **Immutable Published Snapshots:** Editing creates a draft; publishing writes a new `automation_versions` record incrementing `version`.
5. **Loop & Cost Guardrails:** Built-in `guards` object enforces `max_steps`, `max_duration_seconds`, and `duplicate_window_seconds`.

## 2. Supported Node Types

| Node Type | Category | Plain-Language Purpose |
| --- | --- | --- |
| `trigger.incoming_message` | Trigger | Runs when a customer sends a message on a connected channel. |
| `trigger.new_email` | Trigger | Runs when a new email arrives in a connected mailbox. |
| `trigger.website_chat_message` | Trigger | Runs when a visitor writes in the MavroFlow Website Chat Widget. |
| `trigger.keyword_detected` | Trigger | Runs when a message matches chosen words or phrases. |
| `trigger.new_lead` | Trigger | Runs when a new customer contact/lead is recorded. |
| `trigger.scheduled_event` | Trigger | Runs on a simple schedule (e.g., every morning at 9 AM). |
| `trigger.customer_action` | Trigger | Runs after a customer clicks a button or finishes a form. |
| `condition.contains_keyword` | Condition | Checks whether a message contains specific words. |
| `condition.customer_intent` | Condition | Routes by detected topic/intent (rule map or Local AI classifier). |
| `condition.business_hours` | Condition | Checks whether the business is currently open. |
| `condition.customer_type` | Condition | Distinguishes new vs. returning customers. |
| `condition.order_status` | Condition | Checks an order's current status. |
| `condition.conversation_state` | Condition | Checks what step the ongoing chat is currently at. |
| `action.send_reply` | Action | Sends a plain-language reply to the customer. |
| `action.search_knowledge` | Action | Searches business FAQs/products/policies (keyword or pgvector RAG). |
| `action.collect_info` | Action | Asks friendly follow-up questions to gather name, phone, address, etc. |
| `action.create_order` | Action | Creates a customer order record after validating required fields. |
| `action.notify_owner` | Action | Alerts the business owner via configured channel/in-app notification. |
| `action.assign_human` | Action | Hands the conversation off to a human team member. |
| `action.update_customer` | Action | Updates stored customer/lead details. |
| `action.wait` | Delay | Waits a specified period before continuing. |
| `ai.generate_reply` | AI (Optional) | Generates a grounded reply via Local AI (Ollama) with mandatory fallback node when offline. |
| `approval.human_confirm` | Human Approval | Pauses before a high-impact action until a team member approves. |
| `integration.channel_action` | Integration | Performs an authorized action on a connected channel integration. |

## 3. Publish Validation Rules (Phase 4)

A workflow **cannot** move from `draft` to `published` unless all rules pass:
1. Matches `workflow.schema.json` with zero errors.
2. Contains exactly one `entry_node_id` that references an existing trigger node.
3. Every edge's `source` and `target` point to existing node IDs.
4. No orphaned action nodes (every reachable node traces back to a trigger).
5. Every `ai.generate_reply` node declares a `fallback_node_id` (safe Rule Mode or human handoff path).
6. Every node requiring an integration (`integration.channel_action`, channel triggers) references a verified connection (or explicitly marked simulated connection in dev mode).
7. Every cycle is bounded by `guards.max_steps` (≤ 100) and contains a `wait` or customer-input pause (no tight infinite spin loops).
8. High-impact actions (`action.create_order`, outbound bulk email) either validate required fields or pass through confirmation.

## 4. Plain-Language Example (`order_collection_rule_v1`)

```json
{
  "schema_version": "1.0.0",
  "id": "tpl_order_collection_basic",
  "name": "Simple Order Collector (No AI Required)",
  "mode": "rule",
  "version": 1,
  "channels": ["website"],
  "entry_node_id": "n_trigger",
  "personality": {
    "tone": "friendly",
    "language": "both",
    "response_length": "balanced",
    "instructions": "Greet politely in the customer's language and ask one question at a time."
  },
  "guards": {
    "max_steps": 20,
    "max_duration_seconds": 30,
    "duplicate_window_seconds": 60,
    "on_error_node_id": "n_escalate"
  },
  "nodes": [
    {
      "id": "n_trigger",
      "type": "trigger.website_chat_message",
      "label": "When a website visitor sends a message",
      "config": { "channel": "website" },
      "retry": { "max_retries": 0, "backoff_seconds": 0 },
      "timeout_seconds": 5
    },
    {
      "id": "n_check_order",
      "type": "condition.contains_keyword",
      "label": "Check if the visitor wants to place an order",
      "config": { "keywords": ["order", "buy", "price", "অর্ডার", "দাম"], "match_mode": "any" },
      "retry": { "max_retries": 0, "backoff_seconds": 0 },
      "timeout_seconds": 5
    },
    {
      "id": "n_collect_details",
      "type": "action.collect_info",
      "label": "Ask for product name, quantity, and phone number",
      "config": {
        "fields": [
          { "key": "item", "prompt": "Which product would you like to order?", "required": true },
          { "key": "quantity", "prompt": "How many would you like?", "required": true },
          { "key": "phone", "prompt": "What phone number can we reach you on?", "required": true }
        ]
      },
      "retry": { "max_retries": 1, "backoff_seconds": 1 },
      "timeout_seconds": 15
    },
    {
      "id": "n_create_order",
      "type": "action.create_order",
      "label": "Save the order and notify you",
      "config": { "require_confirmation": true, "notify_owner": true },
      "retry": { "max_retries": 2, "backoff_seconds": 2 },
      "timeout_seconds": 15
    },
    {
      "id": "n_search_faq",
      "type": "action.search_knowledge",
      "label": "Check your FAQs and business info",
      "config": { "strategy": "keyword", "min_confidence": 0.4 },
      "retry": { "max_retries": 1, "backoff_seconds": 1 },
      "timeout_seconds": 10
    },
    {
      "id": "n_escalate",
      "type": "action.assign_human",
      "label": "Notify a team member when unsure",
      "config": { "message": "I am passing your message to our team so we can help you accurately." },
      "retry": { "max_retries": 2, "backoff_seconds": 2 },
      "timeout_seconds": 10
    }
  ],
  "edges": [
    { "id": "e1", "source": "n_trigger", "target": "n_check_order" },
    { "id": "e2", "source": "n_check_order", "target": "n_collect_details", "branch": "true" },
    { "id": "e3", "source": "n_check_order", "target": "n_search_faq", "branch": "false" },
    { "id": "e4", "source": "n_collect_details", "target": "n_create_order" },
    { "id": "e5", "source": "n_search_faq", "target": "n_escalate", "branch": "not_found" }
  ]
}
```
