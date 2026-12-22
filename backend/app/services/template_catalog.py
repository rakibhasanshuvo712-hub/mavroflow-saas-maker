"""Catalog of the 12 initial beginner-friendly MavroFlow automation templates."""

from __future__ import annotations

from typing import Any

from app.schemas.automation import (
    CapabilityKey,
    ChannelKey,
    GoalKey,
    IntegrationRequirement,
    PersonalitySchema,
    TemplateDetail,
    TemplateSummary,
)

CHANNEL_METADATA: dict[ChannelKey, tuple[str, str, str]] = {
    "website": (
        "Website Chat Widget",
        "Lets visitors chat directly on your own website.",
        "Phase 5",
    ),
    "messenger": (
        "Facebook Messenger",
        "Replies to customers messaging your Facebook Page.",
        "Phase 7",
    ),
    "instagram": (
        "Instagram Messaging",
        "Responds to Instagram DMs about products or bookings.",
        "Phase 7",
    ),
    "whatsapp": (
        "WhatsApp Business",
        "Helps customers who message your official WhatsApp Business number.",
        "Phase 8",
    ),
    "email": (
        "Email",
        "Organizes and drafts helpful replies for incoming customer emails.",
        "Phase 8",
    ),
}

CAPABILITY_LABELS: dict[CapabilityKey, str] = {
    "answer_questions": "Answer customer questions from your FAQs",
    "explain_products": "Explain your products or services clearly",
    "recommend_products": "Recommend suitable products or packages",
    "collect_customer_details": "Collect customer name, phone, or email",
    "create_orders": "Collect order details and record an order",
    "capture_leads": "Save interested visitors as leads",
    "check_order_status": "Check and share order status",
    "notify_human": "Notify you or a team member",
    "escalate_complaints": "Escalate complaints politely to a human",
}

GOAL_LABELS: dict[GoalKey, str] = {
    "support": "Answer customer questions",
    "sales": "Sell products",
    "leads": "Collect leads",
    "appointments": "Manage appointments",
    "email": "Reply to emails",
    "social": "Automate social media",
    "custom": "Create a custom automation",
}


def build_default_workflow_dict(
    *,
    workflow_id: str,
    name: str,
    description: str,
    channels: list[ChannelKey],
    capabilities: list[CapabilityKey],
    personality: PersonalitySchema,
    business_name: str = "",
) -> dict[str, Any]:
    """Build a valid draft conforming to docs/workflow.schema.json (Rule Mode)."""
    safe_channels: list[str] = list(dict.fromkeys(channels)) if channels else ["website"]
    primary_channel = safe_channels[0]
    trigger_type = (
        "trigger.new_email"
        if primary_channel == "email"
        else "trigger.website_chat_message"
        if primary_channel == "website"
        else "trigger.incoming_message"
    )
    greeting_target = business_name.strip() or "your business"

    nodes: list[dict[str, Any]] = [
        {
            "id": "n_trigger",
            "type": trigger_type,
            "label": f"When a customer contacts {greeting_target} on {primary_channel}",
            "config": {"channel": primary_channel},
            "retry": {"max_retries": 0, "backoff_seconds": 0},
            "timeout_seconds": 5,
        }
    ]
    edges: list[dict[str, Any]] = []
    prev_id = "n_trigger"

    if any(
        c in capabilities for c in ("answer_questions", "explain_products", "recommend_products")
    ):
        nodes.append(
            {
                "id": "n_knowledge",
                "type": "action.search_knowledge",
                "label": "Search your business info, pricing, and FAQs",
                "config": {"strategy": "keyword", "min_confidence": 0.4},
                "retry": {"max_retries": 1, "backoff_seconds": 1},
                "timeout_seconds": 10,
            }
        )
        edges.append({"id": f"e_{len(edges) + 1}", "source": prev_id, "target": "n_knowledge"})
        prev_id = "n_knowledge"

    if any(
        c in capabilities for c in ("collect_customer_details", "capture_leads", "create_orders")
    ):
        fields = [
            {"key": "name", "prompt": "May I have your name?", "required": True},
            {"key": "phone", "prompt": "What phone number or email works best?", "required": True},
        ]
        if "create_orders" in capabilities:
            fields.insert(
                0,
                {
                    "key": "item",
                    "prompt": "Which item or service would you like?",
                    "required": True,
                },
            )
        nodes.append(
            {
                "id": "n_collect",
                "type": "action.collect_info",
                "label": "Ask politely for the needed customer details",
                "config": {"fields": fields},
                "retry": {"max_retries": 1, "backoff_seconds": 1},
                "timeout_seconds": 15,
            }
        )
        edges.append({"id": f"e_{len(edges) + 1}", "source": prev_id, "target": "n_collect"})
        prev_id = "n_collect"

    if "create_orders" in capabilities:
        nodes.append(
            {
                "id": "n_order",
                "type": "action.create_order",
                "label": "Save the order request after confirmation",
                "config": {"require_confirmation": True, "notify_owner": True},
                "retry": {"max_retries": 2, "backoff_seconds": 2},
                "timeout_seconds": 15,
            }
        )
        edges.append({"id": f"e_{len(edges) + 1}", "source": prev_id, "target": "n_order"})
        prev_id = "n_order"

    nodes.append(
        {
            "id": "n_reply",
            "type": "action.send_reply",
            "label": "Send a clear, helpful reply in your chosen tone",
            "config": {
                "tone": personality.tone,
                "language": personality.language,
                "length": personality.response_length,
            },
            "retry": {"max_retries": 1, "backoff_seconds": 1},
            "timeout_seconds": 10,
        }
    )
    edges.append({"id": f"e_{len(edges) + 1}", "source": prev_id, "target": "n_reply"})

    nodes.append(
        {
            "id": "n_escalate",
            "type": "action.assign_human",
            "label": "Pass tricky questions or complaints to your team",
            "config": {
                "message": "I want to make sure you get the right answer—passing this to our team now."
            },
            "retry": {"max_retries": 2, "backoff_seconds": 2},
            "timeout_seconds": 10,
        }
    )
    if "escalate_complaints" in capabilities or "notify_human" in capabilities:
        edges.append(
            {
                "id": f"e_{len(edges) + 1}",
                "source": "n_reply",
                "target": "n_escalate",
                "branch": "fallback",
            }
        )

    return {
        "schema_version": "1.0.0",
        "id": workflow_id,
        "name": name[:140],
        "description": description[:1000],
        "mode": "rule",
        "version": 1,
        "channels": safe_channels,
        "entry_node_id": "n_trigger",
        "personality": {
            "tone": personality.tone,
            "language": personality.language,
            "response_length": personality.response_length,
            "instructions": personality.instructions,
        },
        "guards": {
            "max_steps": 20,
            "max_duration_seconds": 30,
            "duplicate_window_seconds": 60,
            "on_error_node_id": "n_escalate",
        },
        "nodes": nodes,
        "edges": edges,
    }


def _make_integrations(channels: list[ChannelKey]) -> list[IntegrationRequirement]:
    return [
        IntegrationRequirement(
            channel=ch,
            label=CHANNEL_METADATA[ch][0],
            why_needed=CHANNEL_METADATA[ch][1],
            planned_phase=CHANNEL_METADATA[ch][2],
            connected=False,
        )
        for ch in channels
    ]


def _make_template(
    *,
    key: str,
    name: str,
    short_description: str,
    category: str,
    goal: GoalKey,
    example_use_case: str,
    channels: list[ChannelKey],
    capabilities: list[CapabilityKey],
    required_information: list[str],
    testing_examples: list[str],
    publishing_instructions: list[str],
    tone: str = "friendly",
    language: str = "en",
    response_length: str = "balanced",
    instructions: str = "Be clear, polite, and honest. If unsure, offer to connect a human team member.",
) -> TemplateDetail:
    personality = PersonalitySchema(
        tone=tone,  # type: ignore[arg-type]
        language=language,  # type: ignore[arg-type]
        response_length=response_length,  # type: ignore[arg-type]
        instructions=instructions,
    )
    return TemplateDetail(
        key=key,
        name=name,
        short_description=short_description,
        category=category,
        goal=goal,
        example_use_case=example_use_case,
        recommended_mode="rule",
        default_channels=channels,
        default_capabilities=capabilities,
        default_personality=personality,
        required_integrations=_make_integrations(channels),
        required_information=required_information,
        testing_examples=testing_examples,
        publishing_instructions=publishing_instructions,
        default_workflow=build_default_workflow_dict(
            workflow_id=f"tpl_{key}",
            name=name,
            description=short_description,
            channels=channels,
            capabilities=capabilities,
            personality=personality,
        ),
    )


_TEMPLATES: list[TemplateDetail] = [
    _make_template(
        key="customer_support",
        name="AI Customer Support Agent",
        short_description="Answers everyday questions politely and hands complex issues to your team.",
        category="Customer Support",
        goal="support",
        example_use_case="An online store answering shipping, return, and store-hour questions day and night.",
        channels=["website", "messenger"],
        capabilities=[
            "answer_questions",
            "check_order_status",
            "notify_human",
            "escalate_complaints",
        ],
        required_information=[
            "Business name",
            "Store hours",
            "FAQs",
            "Return & refund policy",
            "Support contact",
        ],
        testing_examples=[
            "What are your opening hours?",
            "How do I return a damaged item?",
            "I want to speak to a manager about my delivery.",
        ],
        publishing_instructions=[
            "Review all FAQs and return policies carefully.",
            "Test common, unknown, and complaint messages in Phase 4.",
            "Connect your Website Widget (Phase 5) or Messenger Page (Phase 7) before going live.",
        ],
    ),
    _make_template(
        key="sales_assistant",
        name="AI Sales Assistant",
        short_description="Explains your products, highlights prices, and guides shoppers toward buying.",
        category="Sales",
        goal="sales",
        example_use_case="A boutique helping visitors pick the right size, compare prices, and start an order.",
        channels=["website", "messenger", "instagram"],
        capabilities=["explain_products", "recommend_products", "create_orders", "notify_human"],
        required_information=[
            "Product list",
            "Pricing",
            "Delivery areas & fees",
            "Payment options",
        ],
        testing_examples=[
            "What products do you recommend under 2000 BDT?",
            "Do you deliver outside Dhaka?",
            "I'd like to buy two items.",
        ],
        publishing_instructions=[
            "Double-check product prices and delivery fees.",
            "Confirm order collection fields before publishing.",
            "Enable Website Widget or social channels once connected.",
        ],
    ),
    _make_template(
        key="lead_generation",
        name="AI Lead Generation Agent",
        short_description="Greets interested visitors, asks helpful questions, and saves their contact details.",
        category="Growth & Leads",
        goal="leads",
        example_use_case="A marketing agency or coach capturing potential clients asking for a quote.",
        channels=["website", "messenger"],
        capabilities=[
            "answer_questions",
            "collect_customer_details",
            "capture_leads",
            "notify_human",
        ],
        required_information=[
            "Services offered",
            "Who you help",
            "Typical starting price",
            "Follow-up timeline",
        ],
        testing_examples=[
            "How much does a starter package cost?",
            "Can someone call me tomorrow?",
            "What services do you offer for small shops?",
        ],
        publishing_instructions=[
            "Confirm which contact fields you want to ask for.",
            "Keep questions short so visitors finish quickly.",
            "Review lead notification settings once Phase 7 launches.",
        ],
    ),
    _make_template(
        key="faq_assistant",
        name="AI FAQ Assistant",
        short_description="Gives instant, accurate answers from your frequently asked questions—no AI needed.",
        category="Customer Support",
        goal="support",
        example_use_case="A clinic, school, or shop answering the same 20 daily questions automatically.",
        channels=["website"],
        capabilities=["answer_questions", "notify_human"],
        required_information=[
            "Business description",
            "List of FAQs & plain answers",
            "Contact info",
        ],
        testing_examples=[
            "Where are you located?",
            "Do you accept card payments?",
            "A question not listed in your FAQs",
        ],
        publishing_instructions=[
            "Add at least 5 clear FAQ pairs for best results.",
            "Ensure unknown questions escalate politely to a human.",
            "Install the Website Chat Widget in Phase 5.",
        ],
    ),
    _make_template(
        key="product_recommendation",
        name="AI Product Recommendation Agent",
        short_description="Asks what the shopper needs and suggests the best matching products.",
        category="Sales",
        goal="sales",
        example_use_case="A skincare or electronics seller matching items to budget and preferences.",
        channels=["website", "instagram"],
        capabilities=["explain_products", "recommend_products", "collect_customer_details"],
        required_information=[
            "Product descriptions",
            "Key differences",
            "Price ranges",
            "Best-for notes",
        ],
        testing_examples=[
            "Which gift is best for a beginner?",
            "Compare your basic and pro plans.",
            "What's your most popular item?",
        ],
        publishing_instructions=[
            "Include clear 'best for' hints for each product.",
            "Test recommendations across budgets.",
            "Connect your Website or Instagram account when ready.",
        ],
    ),
    _make_template(
        key="order_collection",
        name="AI Order Collection Assistant",
        short_description="Collects product name, quantity, address, and phone number cleanly for every order.",
        category="Orders",
        goal="sales",
        example_use_case="A home bakery or online page collecting structured orders without losing messages.",
        channels=["website", "messenger", "whatsapp"],
        capabilities=[
            "explain_products",
            "collect_customer_details",
            "create_orders",
            "notify_human",
        ],
        required_information=[
            "Product menu & prices",
            "Delivery fee",
            "Minimum order rules",
            "Order confirmation note",
        ],
        testing_examples=[
            "I want to order a chocolate cake for Friday.",
            "একটা অর্ডার করতে চাই",
            "How much is delivery?",
        ],
        publishing_instructions=[
            "Review every required order field (item, quantity, phone, address).",
            "Keep explicit order confirmation enabled.",
            "Connect Messenger/WhatsApp/Website before accepting live orders.",
        ],
        language="both",
    ),
    _make_template(
        key="appointment_booking",
        name="AI Appointment Booking Assistant",
        short_description="Helps customers pick a service, share preferred times, and request bookings.",
        category="Scheduling",
        goal="appointments",
        example_use_case="A salon, clinic, tutor, or consultant collecting booking requests effortlessly.",
        channels=["website", "whatsapp"],
        capabilities=["answer_questions", "collect_customer_details", "notify_human"],
        required_information=[
            "Services & durations",
            "Working hours & closed days",
            "Location",
            "Cancellation policy",
        ],
        testing_examples=[
            "Can I book a haircut on Saturday morning?",
            "What times are you open?",
            "How do I reschedule my booking?",
        ],
        publishing_instructions=[
            "Double-check your working days and cancellation notice.",
            "Test invalid times and after-hours requests.",
            "Connect Website or WhatsApp before going live.",
        ],
    ),
    _make_template(
        key="email_assistant",
        name="AI Email Assistant",
        short_description="Categorizes incoming emails and prepares polite, on-brand replies.",
        category="Email",
        goal="email",
        example_use_case="A busy freelancer or service team responding faster to client inquiries.",
        channels=["email"],
        capabilities=["answer_questions", "capture_leads", "notify_human", "escalate_complaints"],
        required_information=[
            "Business overview",
            "Common inquiry replies",
            "Response-time promise",
            "Signature contact",
        ],
        testing_examples=[
            "Can you send me your pricing sheet?",
            "Follow-up on my recent invoice",
            "Angry complaint about a delayed project",
        ],
        publishing_instructions=[
            "Confirm sender permissions and unsubscribe wording.",
            "Review draft replies before enabling automatic sending.",
            "Authorize Email OAuth or IMAP/SMTP in Phase 8.",
        ],
        tone="professional",
    ),
    _make_template(
        key="social_media_reply",
        name="AI Social Media Reply Assistant",
        short_description="Replies quickly to frequent Facebook and Instagram DMs about prices and links.",
        category="Social Media",
        goal="social",
        example_use_case="An online brand answering 'Price please?' and 'Inbox details' around the clock.",
        channels=["messenger", "instagram"],
        capabilities=["answer_questions", "explain_products", "capture_leads", "notify_human"],
        required_information=[
            "Popular product prices",
            "Order link or steps",
            "Business hours",
            "Tone guidelines",
        ],
        testing_examples=[
            "Price please?",
            "Is this still in stock?",
            "দাম কত?",
        ],
        publishing_instructions=[
            "Keep replies friendly, short, and clear.",
            "Authorize your Facebook Page and Instagram account via official Meta OAuth in Phase 7.",
        ],
        tone="casual",
        response_length="short",
        language="both",
    ),
    _make_template(
        key="website_chatbot",
        name="AI Website Chatbot",
        short_description="A welcoming assistant for any website that answers FAQs and captures leads.",
        category="Website",
        goal="support",
        example_use_case="A service provider embedding a branded chat bubble on their homepage.",
        channels=["website"],
        capabilities=["answer_questions", "explain_products", "capture_leads", "notify_human"],
        required_information=[
            "Business name",
            "What you offer",
            "Top FAQs",
            "Website URL",
            "Contact info",
        ],
        testing_examples=[
            "Hi! What do you do?",
            "How can I contact your team?",
            "Tell me about your pricing.",
        ],
        publishing_instructions=[
            "Customize colors, logo, welcome message, and position in Phase 5.",
            "Paste the short installation snippet onto your site following the visual guide.",
        ],
    ),
    _make_template(
        key="customer_feedback",
        name="AI Customer Feedback Collector",
        short_description="Asks happy or unhappy customers for quick feedback and flags complaints immediately.",
        category="Retention",
        goal="support",
        example_use_case="A restaurant or shop collecting post-order ratings and catching issues early.",
        channels=["website", "whatsapp"],
        capabilities=["collect_customer_details", "notify_human", "escalate_complaints"],
        required_information=[
            "Business name",
            "Questions to ask (1–3 max)",
            "Thank-you message",
            "Escalation contact",
        ],
        testing_examples=[
            "The food arrived cold and late.",
            "Everything was great, thank you!",
            "I'd rate it 4 out of 5.",
        ],
        publishing_instructions=[
            "Keep feedback requests short and polite.",
            "Ensure low ratings notify a human immediately.",
            "Connect Website or WhatsApp before enabling automatic follow-ups.",
        ],
    ),
    _make_template(
        key="custom",
        name="Custom Automation",
        short_description="Start clean with our guided step-by-step wizard tailored to your exact idea.",
        category="Custom",
        goal="custom",
        example_use_case="Any unique workflow for your shop, agency, community, or personal service.",
        channels=["website"],
        capabilities=["answer_questions", "notify_human"],
        required_information=[
            "Your goal in plain words",
            "Business name",
            "Any FAQs or rules to follow",
        ],
        testing_examples=[
            "Hello, I need help.",
            "Can a person contact me?",
        ],
        publishing_instructions=[
            "Walk through Steps 1–6 carefully to define your goal and capabilities.",
            "Verify every step in the Phase 4 test simulator before going live.",
        ],
    ),
]

_TEMPLATES_BY_KEY: dict[str, TemplateDetail] = {tpl.key: tpl for tpl in _TEMPLATES}


def list_templates(*, goal: str | None = None, query: str | None = None) -> list[TemplateSummary]:
    items = _TEMPLATES
    if goal:
        items = [t for t in items if t.goal == goal]
    if query:
        q = query.strip().lower()
        if q:
            items = [
                t
                for t in items
                if q in t.name.lower()
                or q in t.short_description.lower()
                or q in t.category.lower()
                or q in t.example_use_case.lower()
            ]
    return [TemplateSummary(**t.model_dump(exclude={"default_workflow"})) for t in items]


def get_template(template_key: str) -> TemplateDetail | None:
    return _TEMPLATES_BY_KEY.get(template_key)
