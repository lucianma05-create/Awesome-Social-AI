"""Shared controlled vocabulary for the scene-based catalogue (schema v2)."""

SCHEMA_VERSION = "2.0.0"
SCENES = {
    "Persuasion & Negotiation": ("pd", "说服与谈判"),
    "Support & Counseling": ("ed", "情感支持与心理辅导"),
    "Recommendation & Sales": ("recommend", "推荐与销售"),
    "Education & Tutoring": ("education", "教学与辅导"),
    "Cooperation & Coordination": ("coop", "合作与协调"),
    "Open-ended Interaction": ("open", "开放式交互与陪伴"),
    "Task-oriented Assistance": ("task", "任务型助手与服务"),
    "General & Cross-scenario": ("general", "通用与跨场景"),
}
TYPES = {"System", "Method", "User Simulator", "Dataset", "Benchmark", "Evaluation", "Empirical Study", "Survey"}
FUNCTIONS = {"State Tracking", "State Prediction", "State-conditioned Decision", "Adaptation"}
EVALUATION_TARGETS = FUNCTIONS | {"State Understanding", "Behavior Prediction", "Response Simulation", "Interaction Outcomes", "Memory"}
KEYWORDS = {
    "User/Partner Modeling", "Social Perception", "Affect", "Social Context",
    "Interaction Management", "Personalization", "Relationship & Role",
    "Norms & Morality", "Culture", "Multi-party", "Embodied", "Trust",
    "Belief", "Intention", "Preference", "Common Ground", "Social Memory",
}
APPROACHES = {"Supervised Learning", "Retrieval", "Planning", "RL", "Preference Optimization", "Reward Modeling", "Self-play", "User Simulation"}
HORIZONS = {"Single-turn", "Multi-turn", "Longitudinal", "Unspecified"}
REVIEW_STATUSES = {"draft", "needs_review", "auto_extracted", "reviewed", "unclassified"}
MULTI_FIELDS = {
    "scenes": set(SCENES), "keywords": KEYWORDS,
    "implemented_capabilities": FUNCTIONS, "evaluated_capabilities": EVALUATION_TARGETS,
    "approaches": APPROACHES,
}
SINGLE_FIELDS = {"type": TYPES, "horizon": HORIZONS}
EVIDENCE_FIELDS = set(MULTI_FIELDS) | set(SINGLE_FIELDS)
