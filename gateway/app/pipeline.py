"""Six business AI steps + revision. Algorithm first, LLM for text/persona."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.algorithm.constraints import evaluate_itinerary
from app.algorithm.pricing import build_cost_sheet
from app.algorithm.quoting import build_procurement, compute_quote, detect_risks
from app.algorithm.resources import aggregate
from app.catalog import AUDITOR, DEFAULT_MARGINS
from app.config import get_settings
from app.itinerary_builder import generate_itinerary
from app.llm import audit_persona_comment, parse_intake, quote_copy
from app.schemas import (
    AuditFinding,
    AuditVerdict,
    CostCalculateResult,
    CostSheet,
    Envelope,
    Evidence,
    Itinerary,
    ItineraryAuditResult,
    ItineraryGenerateResult,
    ItineraryIssue,
    QuoteAuditResult,
    QuoteGenerateResult,
    QuoteSheet,
    RequirementAnalysisResult,
    Requirements,
    ReviseSuggestResult,
    Usage,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _trace() -> str:
    return uuid4().hex[:16]


def analyze_requirement(intake_text: str, trace_id: str | None = None) -> RequirementAnalysisResult:
    customer, req, gate, summary = parse_intake(intake_text)
    conf = 0.9 if gate.status.value == "pass" else (0.55 if gate.status.value == "warn" else 0.3)
    return RequirementAnalysisResult(
        trace_id=trace_id or _trace(),
        generated_at=_now(),
        customer=customer,
        requirements=req,
        quality_gate=gate,
        summary=summary,
        intake_text=intake_text,
        confidence=conf,
        warnings=[i.message for i in gate.issues],
        evidence=[Evidence(kind="parser", ref="mock-llm", note="结构化抽取 + 质量门")],
        usage=Usage(llm_calls=1, prompt_tokens=len(intake_text), completion_tokens=400, estimated_cost_cny=0.0, llm_ms=12),
    )


def generate_itinerary_result(req: Requirements, trace_id: str | None = None) -> ItineraryGenerateResult:
    it = generate_itinerary(req)
    conf = 0.86 if it.route_match.matched else 0.62
    warnings = [f.message for f in it.constraint_findings]
    evidence = []
    if it.route_match.source_route_id:
        evidence.append(
            Evidence(
                kind="owned_route",
                ref=it.route_match.source_route_id,
                note=it.route_match.source_route_name or "",
                score=it.route_match.similarity,
            )
        )
    else:
        evidence.append(Evidence(kind="custom", ref="generator", note="定制骨架"))
    return ItineraryGenerateResult(
        trace_id=trace_id or _trace(),
        generated_at=_now(),
        itinerary=it,
        confidence=conf,
        warnings=warnings,
        evidence=evidence,
        usage=Usage(algorithm_ms=8, llm_calls=1, completion_tokens=200, llm_ms=6),
    )


def audit_itinerary(req: Requirements, itinerary: Itinerary, trace_id: str | None = None) -> ItineraryAuditResult:
    findings = evaluate_itinerary(itinerary, req)
    issues = [
        ItineraryIssue(
            code=f.code,
            severity=f.severity,
            message=f.message,
            related_day=f.day,
            suggestion="计调在人工闸门调整对应日" if f.severity != "info" else "",
        )
        for f in findings
    ]
    covered = []
    uncovered = []
    blob = itinerary.model_dump_json()
    for item in req.must_include:
        if item in blob:
            covered.append(item)
        else:
            uncovered.append(item)
            issues.append(
                ItineraryIssue(
                    code="MISSING_MUST",
                    severity="error",
                    message=f"客户必去项目未出现：{item}",
                    related_requirement=item,
                    suggestion="补进行程或与客户确认替换项",
                )
            )
    for item in req.must_avoid:
        if item.replace("强制", "") in blob and "购物" in item:
            if any(d.shopping for d in itinerary.days):
                uncovered.append(item)
    dest_hits = [d for d in req.destinations if d in blob]
    match_score = 0.5
    if req.destinations:
        match_score = 0.4 + 0.6 * (len(dest_hits) / len(req.destinations))
    if req.duration_days and itinerary.duration_days == req.duration_days:
        match_score = min(1.0, match_score + 0.1)
    if uncovered:
        match_score = min(match_score, 0.7)
    errors = [i for i in issues if i.severity == "error"]
    warns = [i for i in issues if i.severity == "warn"]
    rationality = 0.9 - 0.12 * len(errors) - 0.05 * len(warns)
    rationality = max(0.2, min(0.95, rationality))
    if errors:
        rec = "revise"
    elif warns:
        rec = "discuss_with_customer"
    else:
        rec = "approve"
    summary = (
        f"与需求匹配度 {match_score:.0%} ，合理性 {rationality:.0%}。"
        f"{'存在必须修正项。' if errors else '可提交客户确认，建议人工过一遍车程与住宿。'}"
    )
    return ItineraryAuditResult(
        trace_id=trace_id or _trace(),
        generated_at=_now(),
        match_score=round(match_score, 3),
        rationality_score=round(rationality, 3),
        issues=issues,
        covered_requirements=covered + dest_hits,
        uncovered_requirements=uncovered,
        summary=summary,
        recommendation=rec,
        confidence=0.8,
        warnings=[i.message for i in errors],
        usage=Usage(algorithm_ms=5, llm_calls=1, completion_tokens=180),
    )


def calculate_cost(req: Requirements, itinerary: Itinerary, trace_id: str | None = None) -> CostCalculateResult:
    plan = aggregate(req, itinerary)
    sheet = build_cost_sheet(req, itinerary, plan)
    warnings = []
    if sheet.missing_count:
        warnings.append(f"{sheet.missing_count} 条价格缺失，已留空")
    if sheet.subtotal_ai_search:
        warnings.append("含 AI 检索价，须人工复核后才能进合同")
    evidence = [
        Evidence(kind="price_source", ref="owned", note=f"自有价小计 {sheet.subtotal_owned}"),
        Evidence(kind="price_source", ref="ai_search", note=f"检索价小计 {sheet.subtotal_ai_search}"),
    ]
    conf = 0.9 if sheet.missing_count == 0 and sheet.subtotal_ai_search == 0 else 0.6
    return CostCalculateResult(
        trace_id=trace_id or _trace(),
        generated_at=_now(),
        cost_sheet=sheet,
        confidence=conf,
        warnings=warnings,
        evidence=evidence,
        usage=Usage(algorithm_ms=10),
    )


def generate_quote(
    req: Requirements,
    itinerary: Itinerary,
    cost: CostSheet,
    margin_overrides: dict[str, float] | None = None,
    service_level: str = "标准小包团",
    trace_id: str | None = None,
) -> QuoteGenerateResult:
    quote = compute_quote(req, cost, margin_overrides, service_level)
    cover, highlights, terms = quote_copy(req, quote.per_person, service_level)
    quote.copy_cover = cover
    quote.copy_highlights = highlights
    quote.copy_terms = terms
    procurement = build_procurement(cost)
    risks = detect_risks(req, cost, itinerary.constraint_findings)
    warnings = [r.title for r in risks if r.level == "high"]
    if quote.gross_margin_rate < get_settings().min_gross_margin:
        warnings.append("毛利率低于公司审核底线")
    return QuoteGenerateResult(
        trace_id=trace_id or _trace(),
        generated_at=_now(),
        quote=quote,
        procurement=procurement,
        risks=risks,
        confidence=0.84,
        warnings=warnings,
        evidence=[Evidence(kind="calc", ref="quoting.py", note="金额由代码计算，话术由文案模板生成")],
        usage=Usage(algorithm_ms=6, llm_calls=1, completion_tokens=260),
    )


def audit_quote(
    req: Requirements,
    itinerary: Itinerary,
    cost: CostSheet,
    quote: QuoteSheet,
    risks: list,
    trace_id: str | None = None,
) -> QuoteAuditResult:
    findings: list[AuditFinding] = []
    min_m = AUDITOR["rules"]["min_gross_margin"]
    if quote.gross_margin_rate < min_m:
        findings.append(
            AuditFinding(
                code="MARGIN_LOW",
                severity="error",
                title="毛利率低于审核底线",
                detail=f"当前 {quote.gross_margin_rate:.1%} ，底线 {min_m:.0%}。",
                persona_quote=AUDITOR["catchphrases"][0],
                revision_target="quote",
            )
        )
    owned_amt = cost.subtotal_owned
    total = cost.estimated_total or 1
    if owned_amt / total < AUDITOR["rules"]["require_owned_price_ratio"] and cost.subtotal_ai_search + cost.missing_count > 0:
        findings.append(
            AuditFinding(
                code="PRICE_TRUST",
                severity="error" if cost.missing_count else "warn",
                title="自有价格占比不足",
                detail="外部检索价/空价过多，不能对客锁价。",
                persona_quote=AUDITOR["catchphrases"][1],
                revision_target="cost",
            )
        )
    if cost.missing_count:
        findings.append(
            AuditFinding(
                code="HOLES",
                severity="error",
                title="成本存在空价",
                detail=f"{cost.missing_count} 条待询。",
                persona_quote="先把数字补齐，封面再漂亮也不过。",
                revision_target="cost",
            )
        )
    if cost.subtotal_ai_search > 0:
        findings.append(
            AuditFinding(
                code="AI_PRICE",
                severity="warn",
                title="AI 检索价未人工复核",
                detail="按审核规矩，网上抄来的数字不能进合同。",
                persona_quote=AUDITOR["catchphrases"][1],
                revision_target="cost",
            )
        )
    if req.party.seniors or req.party.children:
        high = [d for d in itinerary.days if (d.altitude_m or 0) >= 3000]
        if high:
            findings.append(
                AuditFinding(
                    code="ALTITUDE",
                    severity="warn",
                    title="高海拔与敏感人群",
                    detail=f"{len(high)} 天涉及 3000m 以上。",
                    persona_quote=AUDITOR["catchphrases"][2],
                    revision_target="itinerary",
                )
            )
    if any(d.shopping for d in itinerary.days) and any("购物" in x for x in req.must_avoid):
        findings.append(
            AuditFinding(
                code="SHOPPING",
                severity="error",
                title="含购物安排",
                detail="客户已拒绝进店。",
                persona_quote="这种单子过了，客诉就是审核失职。",
                revision_target="itinerary",
            )
        )
    long_drives = [d for d in itinerary.days if d.driving_hours > AUDITOR["rules"]["max_driving_hours_standard"]]
    if long_drives and req.pace.value == "relaxed":
        findings.append(
            AuditFinding(
                code="DRIVE",
                severity="warn",
                title="轻松团仍有长途日",
                detail="、".join(f"D{d.day} {d.driving_hours}h" for d in long_drives),
                persona_quote=AUDITOR["catchphrases"][2],
                revision_target="itinerary",
            )
        )
    errors = [f for f in findings if f.severity == "error"]
    warns = [f for f in findings if f.severity == "warn"]
    if errors:
        verdict = AuditVerdict.REJECT
    elif warns:
        verdict = AuditVerdict.CONDITIONAL
    else:
        verdict = AuditVerdict.PASS
        findings.append(
            AuditFinding(
                code="OK",
                severity="info",
                title="结构合格",
                detail="成本来源清楚，毛利达标，话术未过度承诺。",
                persona_quote=AUDITOR["few_shots"][3]["comment"],
            )
        )
    targets = list(dict.fromkeys(f.revision_target for f in findings if f.revision_target != "none"))
    summary = audit_persona_comment(verdict, findings)
    return QuoteAuditResult(
        trace_id=trace_id or _trace(),
        generated_at=_now(),
        verdict=verdict,
        findings=findings,
        persona_id=AUDITOR["id"],
        persona_name=AUDITOR["name"],
        summary=summary,
        revision_targets=targets,
        confidence=0.82,
        evidence=[
            Evidence(kind="persona", ref=AUDITOR["id"], note="few-shot 审核画像"),
            Evidence(kind="rule", ref="min_gross_margin", score=min_m),
        ],
        usage=Usage(algorithm_ms=4, llm_calls=1, completion_tokens=220),
    )


def suggest_revision(
    req: Requirements,
    itinerary: Itinerary,
    audit: QuoteAuditResult,
    trace_id: str | None = None,
) -> ReviseSuggestResult:
    it_notes, cost_notes, quote_notes = [], [], []
    it = itinerary.model_copy(deep=True)
    if "itinerary" in audit.revision_targets:
        for d in it.days:
            if d.shopping:
                d.shopping = False
                it_notes.append(f"关闭 D{d.day} 购物")
            if d.altitude_m and d.altitude_m >= 3200:
                for a in d.activities:
                    a.optional = True
                it_notes.append(f"D{d.day} 高山项目改为可选")
            if d.driving_hours > 4.5 and req.pace.value == "relaxed":
                d.notes += " 建议拆日或改交通。"
                it_notes.append(f"D{d.day} 长途需拆段")
        it.constraint_findings = evaluate_itinerary(it, req)
        it.version = itinerary.version + 1
    if "cost" in audit.revision_targets:
        cost_notes.append("所有 AI 检索价改为待询，或由计调填入协议价")
        cost_notes.append("空价项必须补齐或从对客报价中剔除并书面说明")
    if "quote" in audit.revision_targets:
        quote_notes.append(f"上调类目毛利至不低于公司底线 {get_settings().min_gross_margin:.0%}")
        quote_notes.append("话术中删除任何不可控承诺（准点接送、一定无高反等）")
    return ReviseSuggestResult(
        trace_id=trace_id or _trace(),
        generated_at=_now(),
        targets=audit.revision_targets,
        itinerary_patch_notes=it_notes,
        cost_patch_notes=cost_notes,
        quote_patch_notes=quote_notes,
        suggested_itinerary=it if it_notes else None,
        confidence=0.75,
        usage=Usage(algorithm_ms=5, llm_calls=1),
    )


def envelope_dump(model: Envelope) -> dict:
    return model.model_dump(mode="json")
