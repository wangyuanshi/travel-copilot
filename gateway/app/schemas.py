from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


SCHEMA_VERSION = "1.0.0"


class PriceSource(str, Enum):
    OWNED = "owned"
    AI_SEARCH = "ai_search"
    MANUAL = "manual"
    MISSING = "missing"


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    DEGRADED = "degraded"


class QualityStatus(str, Enum):
    PASS = "pass"
    WARN = "warn"
    BLOCK = "block"


class AuditVerdict(str, Enum):
    PASS = "pass"
    CONDITIONAL = "conditional"
    REJECT = "reject"


class CaseStage(str, Enum):
    INTAKE = "intake"
    REQUIREMENT_REVIEW = "requirement_review"
    ITINERARY_REVIEW = "itinerary_review"
    ITINERARY_AUDIT = "itinerary_audit"
    ITINERARY_CONFIRMED = "itinerary_confirmed"
    COST_REVIEW = "cost_review"
    QUOTE_REVIEW = "quote_review"
    QUOTE_AUDIT = "quote_audit"
    REVISION = "revision"
    DONE = "done"


class Pace(str, Enum):
    RELAXED = "relaxed"
    STANDARD = "standard"
    TIGHT = "tight"


class HotelLevel(str, Enum):
    BOUTIQUE = "boutique"
    THREE_STAR = "three_star"
    FOUR_STAR = "four_star"
    FIVE_STAR = "five_star"


class Evidence(BaseModel):
    kind: str
    ref: str
    note: str = ""
    score: float | None = None


class Usage(BaseModel):
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_cny: float = 0.0
    algorithm_ms: int = 0
    llm_ms: int = 0


class Envelope(BaseModel):
    schema_version: str = SCHEMA_VERSION
    trace_id: str
    generated_at: datetime
    degraded: bool = False
    warnings: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    usage: Usage = Field(default_factory=Usage)
    confidence: float = Field(ge=0, le=1, default=0.8)


class Party(BaseModel):
    adults: int = Field(ge=1, default=2)
    children: int = Field(ge=0, default=0)
    infants: int = Field(ge=0, default=0)
    seniors: int = Field(ge=0, default=0)
    child_ages: list[int] = Field(default_factory=list)
    total: int = 0

    def model_post_init(self, __context: Any) -> None:
        self.total = self.adults + self.children + self.infants


class Budget(BaseModel):
    amount: float | None = None
    currency: str = "CNY"
    per_person: bool = True
    flexibility: Literal["strict", "flexible", "unknown"] = "unknown"


class TravelWindow(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    flexible_days: int = 0
    season_note: str = ""


class QualityIssue(BaseModel):
    code: str
    severity: QualityStatus
    field: str
    message: str
    suggestion: str = ""


class QualityGate(BaseModel):
    status: QualityStatus = QualityStatus.PASS
    missing_fields: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    issues: list[QualityIssue] = Field(default_factory=list)


class CustomerProfile(BaseModel):
    name: str = ""
    org: str = ""
    phone: str = ""
    city: str = ""
    contact_channel: str = "wechat"
    traveler_type: str = "family"
    decision_style: str = ""
    notes: str = ""


class Requirements(BaseModel):
    party: Party = Field(default_factory=Party)
    duration_days: int | None = None
    destinations: list[str] = Field(default_factory=list)
    departure_city: str = ""
    travel_window: TravelWindow = Field(default_factory=TravelWindow)
    preferences: list[str] = Field(default_factory=list)
    special_requirements: list[str] = Field(default_factory=list)
    must_include: list[str] = Field(default_factory=list)
    must_avoid: list[str] = Field(default_factory=list)
    budget: Budget = Field(default_factory=Budget)
    pace: Pace = Pace.STANDARD
    hotel_level: HotelLevel = HotelLevel.FOUR_STAR
    meal_preference: str = "当地特色+部分自理"
    language: str = "zh-CN"


class RequirementAnalysisResult(Envelope):
    customer: CustomerProfile
    requirements: Requirements
    quality_gate: QualityGate
    summary: str = ""
    intake_text: str = ""


class MealPlan(BaseModel):
    breakfast: str = "含早"
    lunch: str = "行程含一正餐或推荐"
    dinner: str = "推荐当地特色"


class Stay(BaseModel):
    city: str
    hotel_name: str
    hotel_level: str
    nights: int = 1
    room_type: str = "标准双床或大床"
    notes: str = ""


class Activity(BaseModel):
    time_of_day: Literal["morning", "afternoon", "evening", "all_day"]
    title: str
    description: str = ""
    attraction_id: str | None = None
    duration_hours: float = 2.0
    optional: bool = False


class TransportLeg(BaseModel):
    mode: str
    from_place: str
    to_place: str
    duration_hours: float = 1.0
    notes: str = ""


class DayPlan(BaseModel):
    day: int
    title: str
    city: str
    cities: list[str] = Field(default_factory=list)
    summary: str = ""
    activities: list[Activity] = Field(default_factory=list)
    stay: Stay | None = None
    meals: MealPlan = Field(default_factory=MealPlan)
    transport: list[TransportLeg] = Field(default_factory=list)
    driving_hours: float = 0
    altitude_m: int | None = None
    shopping: bool = False
    notes: str = ""


class RouteMatch(BaseModel):
    matched: bool
    mode: Literal["owned_adjust", "custom"] = "custom"
    source_route_id: str | None = None
    source_route_name: str | None = None
    similarity: float = 0
    adjustments: list[str] = Field(default_factory=list)
    candidates: list[dict[str, Any]] = Field(default_factory=list)


class ConstraintFinding(BaseModel):
    code: str
    severity: Literal["info", "warn", "error"]
    message: str
    day: int | None = None


class Itinerary(BaseModel):
    title: str
    theme: str = ""
    duration_days: int
    nights: int
    destinations: list[str]
    days: list[DayPlan]
    highlights: list[str] = Field(default_factory=list)
    inclusions: list[str] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    route_match: RouteMatch
    constraint_findings: list[ConstraintFinding] = Field(default_factory=list)
    version: int = 1
    notes: str = ""


class ItineraryGenerateResult(Envelope):
    itinerary: Itinerary


class ItineraryIssue(BaseModel):
    code: str
    severity: Literal["info", "warn", "error"]
    message: str
    related_requirement: str = ""
    related_day: int | None = None
    suggestion: str = ""


class ItineraryAuditResult(Envelope):
    match_score: float
    rationality_score: float
    issues: list[ItineraryIssue] = Field(default_factory=list)
    covered_requirements: list[str] = Field(default_factory=list)
    uncovered_requirements: list[str] = Field(default_factory=list)
    summary: str = ""
    recommendation: Literal["approve", "revise", "discuss_with_customer"] = "approve"


class ResourcePlan(BaseModel):
    rooms: list[dict[str, Any]]
    room_nights: int
    vehicles: list[dict[str, Any]]
    guides: list[dict[str, Any]]
    tickets: list[dict[str, Any]]
    meals: list[dict[str, Any]]
    notes: list[str] = Field(default_factory=list)


class CostLine(BaseModel):
    id: str
    category: Literal["hotel", "vehicle", "guide", "ticket", "meal", "other"]
    name: str
    spec: str = ""
    qty: float = 1
    unit: str = "项"
    unit_cost: float | None = None
    amount: float | None = None
    source: PriceSource = PriceSource.MISSING
    source_ref: str = ""
    valid_until: date | None = None
    confidence: float = 0.5
    note: str = ""
    day: int | None = None
    city: str = ""


class CostSheet(BaseModel):
    currency: str = "CNY"
    resource_plan: ResourcePlan
    lines: list[CostLine]
    subtotal_owned: float = 0
    subtotal_ai_search: float = 0
    subtotal_manual: float = 0
    missing_count: int = 0
    estimated_total: float = 0
    version: int = 1
    notes: str = ""


class CostCalculateResult(Envelope):
    cost_sheet: CostSheet


class QuoteLine(BaseModel):
    cost_line_id: str
    category: str
    name: str
    cost_amount: float
    margin_rate: float
    sell_amount: float
    source: PriceSource


class QuoteSheet(BaseModel):
    currency: str = "CNY"
    party_size: int
    cost_total: float
    sell_total: float
    gross_margin_rate: float
    per_person: float
    lines: list[QuoteLine]
    category_margins: dict[str, float]
    copy_cover: str = ""
    copy_highlights: list[str] = Field(default_factory=list)
    copy_terms: list[str] = Field(default_factory=list)
    service_level: str = "标准小包团"
    version: int = 1


class ProcurementItem(BaseModel):
    name: str
    category: str
    qty: float
    unit: str
    estimated_cost: float | None
    source: PriceSource
    vendor_hint: str = ""
    status: Literal["ready", "need_confirm", "missing"] = "need_confirm"


class RiskItem(BaseModel):
    code: str
    level: Literal["low", "medium", "high"]
    title: str
    detail: str
    owner: Literal["ops", "sales", "customer", "supplier"] = "ops"
    mitigation: str = ""


class QuoteGenerateResult(Envelope):
    quote: QuoteSheet
    procurement: list[ProcurementItem]
    risks: list[RiskItem]


class AuditFinding(BaseModel):
    code: str
    severity: Literal["info", "warn", "error"]
    title: str
    detail: str
    persona_quote: str = ""
    revision_target: Literal["requirement", "itinerary", "cost", "quote", "none"] = "none"


class QuoteAuditResult(Envelope):
    verdict: AuditVerdict
    findings: list[AuditFinding]
    persona_id: str
    persona_name: str
    summary: str
    revision_targets: list[str] = Field(default_factory=list)


class ReviseSuggestResult(Envelope):
    targets: list[str]
    itinerary_patch_notes: list[str] = Field(default_factory=list)
    cost_patch_notes: list[str] = Field(default_factory=list)
    quote_patch_notes: list[str] = Field(default_factory=list)
    suggested_itinerary: Itinerary | None = None


class TaskCreateRequest(BaseModel):
    type: Literal[
        "requirement_analysis",
        "itinerary_generate",
        "itinerary_audit",
        "cost_calculate",
        "quote_generate",
        "quote_audit",
        "revise_suggest",
    ]
    payload: dict[str, Any]
    callback_url: str | None = None
    case_id: str | None = None


class TaskRecord(BaseModel):
    task_id: str
    type: str
    status: TaskStatus
    case_id: str | None = None
    idempotency_key: str | None = None
    trace_id: str
    created_at: datetime
    updated_at: datetime
    result: dict[str, Any] | None = None
    error: str | None = None


class DocumentVersion(BaseModel):
    doc_type: str
    version: int
    created_at: datetime
    created_by: Literal["ai", "human", "customer"]
    payload: dict[str, Any]


class CaseRecord(BaseModel):
    id: str
    title: str
    stage: CaseStage
    intake_text: str
    customer: CustomerProfile = Field(default_factory=CustomerProfile)
    requirements: Requirements | None = None
    quality_gate: QualityGate | None = None
    itinerary: Itinerary | None = None
    itinerary_audit: ItineraryAuditResult | None = None
    cost_sheet: CostSheet | None = None
    quote: QuoteSheet | None = None
    procurement: list[ProcurementItem] = Field(default_factory=list)
    risks: list[RiskItem] = Field(default_factory=list)
    quote_audit: QuoteAuditResult | None = None
    documents: list[DocumentVersion] = Field(default_factory=list)
    margin_overrides: dict[str, float] = Field(default_factory=dict)
    service_level: str = "标准小包团"
    created_at: datetime
    updated_at: datetime
    last_trace_id: str = ""
    last_usage: Usage = Field(default_factory=Usage)
    last_warnings: list[str] = Field(default_factory=list)


class DemoCaseCreate(BaseModel):
    intake_text: str = ""
    title: str | None = None
    preset_id: str | None = None
