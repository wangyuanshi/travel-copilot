from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from app import pipeline
from app.catalog import AUDITOR, DEFAULT_MARGINS, HOTELS, PRESETS, ROUTES, TICKETS, VEHICLES
from app.schemas import (
    CaseRecord,
    CaseStage,
    CostSheet,
    DemoCaseCreate,
    Itinerary,
    Requirements,
    TaskCreateRequest,
    TaskRecord,
    TaskStatus,
)
from app.store import store

router = APIRouter()


class RequirementIn(BaseModel):
    intake_text: str = Field(min_length=4)


class ItineraryIn(BaseModel):
    requirements: Requirements
    itinerary: Itinerary | None = None


class CostIn(BaseModel):
    requirements: Requirements
    itinerary: Itinerary


class QuoteIn(BaseModel):
    requirements: Requirements
    itinerary: Itinerary
    cost_sheet: CostSheet
    margin_overrides: dict[str, float] = Field(default_factory=dict)
    service_level: str = "标准小包团"


class QuoteAuditIn(BaseModel):
    requirements: Requirements
    itinerary: Itinerary
    cost_sheet: CostSheet
    quote: dict[str, Any]
    risks: list[dict[str, Any]] = Field(default_factory=list)


class PatchCase(BaseModel):
    itinerary: dict[str, Any] | None = None
    cost_sheet: dict[str, Any] | None = None
    margin_overrides: dict[str, float] | None = None
    service_level: str | None = None
    customer: dict[str, Any] | None = None
    requirements: dict[str, Any] | None = None
    human_note: str | None = None


def _run_task_type(t: str, payload: dict[str, Any], trace_id: str):
    if t == "requirement_analysis":
        return pipeline.analyze_requirement(payload["intake_text"], trace_id)
    if t == "itinerary_generate":
        req = Requirements.model_validate(payload["requirements"])
        return pipeline.generate_itinerary_result(req, trace_id)
    if t == "itinerary_audit":
        req = Requirements.model_validate(payload["requirements"])
        it = Itinerary.model_validate(payload["itinerary"])
        return pipeline.audit_itinerary(req, it, trace_id)
    if t == "cost_calculate":
        req = Requirements.model_validate(payload["requirements"])
        it = Itinerary.model_validate(payload["itinerary"])
        return pipeline.calculate_cost(req, it, trace_id)
    if t == "quote_generate":
        req = Requirements.model_validate(payload["requirements"])
        it = Itinerary.model_validate(payload["itinerary"])
        cost = CostSheet.model_validate(payload["cost_sheet"])
        return pipeline.generate_quote(
            req,
            it,
            cost,
            payload.get("margin_overrides"),
            payload.get("service_level", "标准小包团"),
            trace_id,
        )
    if t == "quote_audit":
        from app.schemas import QuoteSheet, RiskItem

        req = Requirements.model_validate(payload["requirements"])
        it = Itinerary.model_validate(payload["itinerary"])
        cost = CostSheet.model_validate(payload["cost_sheet"])
        quote = QuoteSheet.model_validate(payload["quote"])
        risks = [RiskItem.model_validate(r) for r in payload.get("risks", [])]
        return pipeline.audit_quote(req, it, cost, quote, risks, trace_id)
    if t == "revise_suggest":
        from app.schemas import QuoteAuditResult

        req = Requirements.model_validate(payload["requirements"])
        it = Itinerary.model_validate(payload["itinerary"])
        audit = QuoteAuditResult.model_validate(payload["quote_audit"])
        return pipeline.suggest_revision(req, it, audit, trace_id)
    raise HTTPException(400, f"unknown task type {t}")


@router.post("/ai/requirement-analysis")
def ai1(body: RequirementIn, x_trace_id: str | None = Header(default=None)):
    return pipeline.analyze_requirement(body.intake_text, x_trace_id)


@router.post("/ai/itinerary-generate")
def ai2(body: ItineraryIn, x_trace_id: str | None = Header(default=None)):
    return pipeline.generate_itinerary_result(body.requirements, x_trace_id)


@router.post("/ai/itinerary-audit")
def ai3(body: ItineraryIn, x_trace_id: str | None = Header(default=None)):
    if not body.itinerary:
        raise HTTPException(400, "itinerary required")
    return pipeline.audit_itinerary(body.requirements, body.itinerary, x_trace_id)


@router.post("/ai/cost-calculate")
def ai4(body: CostIn, x_trace_id: str | None = Header(default=None)):
    return pipeline.calculate_cost(body.requirements, body.itinerary, x_trace_id)


@router.post("/ai/quote-generate")
def ai5(body: QuoteIn, x_trace_id: str | None = Header(default=None)):
    return pipeline.generate_quote(
        body.requirements, body.itinerary, body.cost_sheet, body.margin_overrides, body.service_level, x_trace_id
    )


@router.post("/ai/quote-audit")
def ai6(body: QuoteAuditIn, x_trace_id: str | None = Header(default=None)):
    from app.schemas import QuoteSheet, RiskItem

    quote = QuoteSheet.model_validate(body.quote)
    risks = [RiskItem.model_validate(r) for r in body.risks]
    return pipeline.audit_quote(body.requirements, body.itinerary, body.cost_sheet, quote, risks, x_trace_id)


@router.post("/tasks", status_code=202)
def create_task(
    body: TaskCreateRequest,
    x_trace_id: str | None = Header(default=None),
    idempotency_key: str | None = Header(default=None),
):
    if idempotency_key:
        existing = store.get_idempotent(idempotency_key)
        if existing:
            return existing
    tid = uuid4().hex
    rec = TaskRecord(
        task_id=tid,
        type=body.type,
        status=TaskStatus.RUNNING,
        case_id=body.case_id,
        idempotency_key=idempotency_key,
        trace_id=x_trace_id or uuid4().hex[:16],
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    try:
        result = _run_task_type(body.type, body.payload, rec.trace_id)
        rec.status = TaskStatus.SUCCEEDED
        rec.result = result.model_dump(mode="json")
    except Exception as e:  # noqa: BLE001
        rec.status = TaskStatus.FAILED
        rec.error = str(e)
    rec.updated_at = datetime.now(timezone.utc)
    store.put_task(rec, idempotency_key)
    return rec


@router.get("/tasks/{task_id}")
def get_task(task_id: str):
    rec = store.get_task(task_id)
    if not rec:
        raise HTTPException(404, "task not found")
    return rec


@router.get("/knowledge/routes")
def knowledge_routes():
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "destinations": r["destinations"],
            "duration_days": r["duration_days"],
            "theme": r["theme"],
            "suitable": r.get("suitable", []),
        }
        for r in ROUTES
    ]


@router.get("/knowledge/prices")
def knowledge_prices():
    return {"hotels": HOTELS, "vehicles": VEHICLES, "tickets": TICKETS, "default_margins": DEFAULT_MARGINS}


@router.get("/knowledge/auditor")
def knowledge_auditor():
    return AUDITOR


@router.get("/demo/presets")
def demo_presets():
    return PRESETS


@router.get("/demo/cases")
def list_cases():
    return store.list_cases()


@router.post("/demo/cases")
def create_case(body: DemoCaseCreate):
    intake = body.intake_text
    title = body.title
    if body.preset_id:
        preset = next((p for p in PRESETS if p["id"] == body.preset_id), None)
        if not preset:
            raise HTTPException(404, "preset not found")
        intake = intake or preset["intake"]
        title = title or preset["title"]
    if not intake.strip():
        raise HTTPException(400, "intake_text or preset_id required")
    rec = store.create_case(title or "未命名咨询", intake)
    return rec


def _need(case: CaseRecord | None, cid: str) -> CaseRecord:
    if not case:
        raise HTTPException(404, f"case {cid} not found")
    return case


@router.get("/demo/cases/{cid}")
def get_case(cid: str):
    return _need(store.get_case(cid), cid)


@router.post("/demo/cases/{cid}/run/{step}")
def run_step(cid: str, step: str):
    case = _need(store.get_case(cid), cid)
    if step == "requirement_analysis":
        result = pipeline.analyze_requirement(case.intake_text)
        case.customer = result.customer
        case.requirements = result.requirements
        case.quality_gate = result.quality_gate
        case.stage = CaseStage.REQUIREMENT_REVIEW
        case.last_trace_id = result.trace_id
        case.last_usage = result.usage
        case.last_warnings = result.warnings
        store.add_document(case, "requirement_sheet", result.model_dump(mode="json"))
        store.add_document(case, "customer_profile", result.customer.model_dump(mode="json"))
        return {"case": store.save_case(case), "result": result}
    if not case.requirements:
        raise HTTPException(400, "先完成需求解析")
    if step == "itinerary_generate":
        result = pipeline.generate_itinerary_result(case.requirements)
        case.itinerary = result.itinerary
        case.stage = CaseStage.ITINERARY_REVIEW
        case.last_trace_id = result.trace_id
        case.last_usage = result.usage
        case.last_warnings = result.warnings
        store.add_document(case, "itinerary", result.itinerary.model_dump(mode="json"))
        return {"case": store.save_case(case), "result": result}
    if step == "itinerary_audit":
        if not case.itinerary:
            raise HTTPException(400, "先生成行程")
        result = pipeline.audit_itinerary(case.requirements, case.itinerary)
        case.itinerary_audit = result
        case.stage = CaseStage.ITINERARY_AUDIT
        case.last_trace_id = result.trace_id
        store.add_document(case, "itinerary_audit", result.model_dump(mode="json"))
        return {"case": store.save_case(case), "result": result}
    if step == "cost_calculate":
        if not case.itinerary:
            raise HTTPException(400, "先确认行程")
        result = pipeline.calculate_cost(case.requirements, case.itinerary)
        case.cost_sheet = result.cost_sheet
        case.stage = CaseStage.COST_REVIEW
        case.last_trace_id = result.trace_id
        case.last_warnings = result.warnings
        store.add_document(case, "cost_sheet", result.cost_sheet.model_dump(mode="json"))
        return {"case": store.save_case(case), "result": result}
    if step == "quote_generate":
        if not case.cost_sheet or not case.itinerary:
            raise HTTPException(400, "先完成成本核算")
        result = pipeline.generate_quote(
            case.requirements,
            case.itinerary,
            case.cost_sheet,
            case.margin_overrides,
            case.service_level,
        )
        case.quote = result.quote
        case.procurement = result.procurement
        case.risks = result.risks
        case.stage = CaseStage.QUOTE_REVIEW
        case.last_trace_id = result.trace_id
        store.add_document(case, "quote_sheet", result.quote.model_dump(mode="json"))
        store.add_document(case, "procurement_sheet", {"items": [p.model_dump(mode="json") for p in result.procurement]})
        store.add_document(case, "risk_sheet", {"items": [r.model_dump(mode="json") for r in result.risks]})
        return {"case": store.save_case(case), "result": result}
    if step == "quote_audit":
        if not case.quote or not case.cost_sheet or not case.itinerary:
            raise HTTPException(400, "先生成报价")
        result = pipeline.audit_quote(case.requirements, case.itinerary, case.cost_sheet, case.quote, case.risks)
        case.quote_audit = result
        case.stage = CaseStage.QUOTE_AUDIT if result.verdict.value == "pass" else CaseStage.REVISION
        case.last_trace_id = result.trace_id
        store.add_document(case, "audit_record", result.model_dump(mode="json"))
        return {"case": store.save_case(case), "result": result}
    if step == "revise_suggest":
        if not case.quote_audit or not case.itinerary:
            raise HTTPException(400, "先完成报价审核")
        result = pipeline.suggest_revision(case.requirements, case.itinerary, case.quote_audit)
        if result.suggested_itinerary:
            case.itinerary = result.suggested_itinerary
            store.add_document(case, "itinerary", result.suggested_itinerary.model_dump(mode="json"))
        case.stage = CaseStage.REVISION
        store.add_document(case, "revision_notes", result.model_dump(mode="json"))
        return {"case": store.save_case(case), "result": result}
    raise HTTPException(400, f"unknown step {step}")


@router.post("/demo/cases/{cid}/gate/{gate}")
def human_gate(cid: str, gate: str):
    case = _need(store.get_case(cid), cid)
    mapping = {
        "confirm_requirement": CaseStage.REQUIREMENT_REVIEW,
        "confirm_itinerary": CaseStage.ITINERARY_CONFIRMED,
        "confirm_cost": CaseStage.COST_REVIEW,
        "confirm_quote": CaseStage.QUOTE_REVIEW,
        "customer_confirm_itinerary": CaseStage.ITINERARY_CONFIRMED,
        "customer_confirm_quote": CaseStage.DONE,
    }
    if gate == "confirm_requirement":
        case.stage = CaseStage.REQUIREMENT_REVIEW
        store.add_document(case, "requirement_sheet", {"confirmed": True, "requirements": case.requirements.model_dump(mode="json") if case.requirements else {}}, by="human")
    elif gate == "confirm_itinerary":
        case.stage = CaseStage.ITINERARY_AUDIT
        store.add_document(case, "itinerary", case.itinerary.model_dump(mode="json") if case.itinerary else {}, by="human")
    elif gate == "customer_confirm_itinerary":
        case.stage = CaseStage.ITINERARY_CONFIRMED
        store.add_document(case, "itinerary", {"customer_confirmed": True}, by="customer")
    elif gate == "confirm_cost":
        store.add_document(case, "cost_sheet", case.cost_sheet.model_dump(mode="json") if case.cost_sheet else {}, by="human")
    elif gate == "confirm_quote":
        store.add_document(case, "quote_sheet", case.quote.model_dump(mode="json") if case.quote else {}, by="human")
    elif gate == "customer_confirm_quote":
        case.stage = CaseStage.DONE
        store.add_document(case, "quote_sheet", {"customer_confirmed": True}, by="customer")
    else:
        raise HTTPException(400, f"unknown gate {gate}")
    if gate in mapping and gate not in ("confirm_requirement", "confirm_itinerary", "customer_confirm_itinerary", "customer_confirm_quote"):
        case.stage = mapping[gate]
    return store.save_case(case)


@router.patch("/demo/cases/{cid}")
def patch_case(cid: str, body: PatchCase):
    case = _need(store.get_case(cid), cid)
    if body.itinerary:
        case.itinerary = Itinerary.model_validate(body.itinerary)
        store.add_document(case, "itinerary", case.itinerary.model_dump(mode="json"), by="human")
    if body.cost_sheet:
        case.cost_sheet = CostSheet.model_validate(body.cost_sheet)
        store.add_document(case, "cost_sheet", case.cost_sheet.model_dump(mode="json"), by="human")
    if body.margin_overrides is not None:
        case.margin_overrides = body.margin_overrides
    if body.service_level:
        case.service_level = body.service_level
    if body.customer:
        from app.schemas import CustomerProfile

        case.customer = CustomerProfile.model_validate({**case.customer.model_dump(), **body.customer})
        store.add_document(case, "customer_profile", case.customer.model_dump(mode="json"), by="human")
    if body.requirements:
        case.requirements = Requirements.model_validate({**case.requirements.model_dump(), **body.requirements} if case.requirements else body.requirements)
        store.add_document(case, "requirement_sheet", case.requirements.model_dump(mode="json"), by="human")
    if body.human_note and case.itinerary:
        case.itinerary.notes = (case.itinerary.notes or "") + "\n[计调] " + body.human_note
    return store.save_case(case)


EXPORT_TYPES = {
    "requirement_sheet": "客户需求单",
    "customer_profile": "客户资料单",
    "itinerary": "行程单",
    "itinerary_audit": "行程审核记录",
    "cost_sheet": "成本单",
    "quote_sheet": "报价单",
    "procurement_sheet": "采购单",
    "risk_sheet": "风险项",
    "audit_record": "报价审核记录",
    "revision_notes": "改单建议",
}


@router.get("/demo/cases/{cid}/export/{doc_type}")
def export_doc(cid: str, doc_type: str, version: int | None = None):
    case = _need(store.get_case(cid), cid)
    docs = [d for d in case.documents if d.doc_type == doc_type]
    if not docs:
        # synthesize current
        payload = _current_payload(case, doc_type)
        if payload is None:
            raise HTTPException(404, "document not found")
        return {
            "case_id": cid,
            "doc_type": doc_type,
            "title": EXPORT_TYPES.get(doc_type, doc_type),
            "version": 1,
            "format": "json",
            "payload": payload,
        }
    doc = docs[-1] if version is None else next((d for d in docs if d.version == version), None)
    if not doc:
        raise HTTPException(404, "version not found")
    return {
        "case_id": cid,
        "doc_type": doc_type,
        "title": EXPORT_TYPES.get(doc_type, doc_type),
        "version": doc.version,
        "created_at": doc.created_at,
        "created_by": doc.created_by,
        "format": "json",
        "payload": doc.payload,
        "versions": [d.version for d in docs],
    }


@router.get("/demo/cases/{cid}/export")
def export_all(cid: str):
    case = _need(store.get_case(cid), cid)
    bundle = {k: _current_payload(case, k) for k in EXPORT_TYPES}
    return {"case_id": cid, "title": case.title, "stage": case.stage, "documents": bundle}


def _current_payload(case: CaseRecord, doc_type: str) -> Any:
    mapping = {
        "requirement_sheet": case.requirements.model_dump(mode="json") if case.requirements else None,
        "customer_profile": case.customer.model_dump(mode="json"),
        "itinerary": case.itinerary.model_dump(mode="json") if case.itinerary else None,
        "itinerary_audit": case.itinerary_audit.model_dump(mode="json") if case.itinerary_audit else None,
        "cost_sheet": case.cost_sheet.model_dump(mode="json") if case.cost_sheet else None,
        "quote_sheet": case.quote.model_dump(mode="json") if case.quote else None,
        "procurement_sheet": [p.model_dump(mode="json") for p in case.procurement] if case.procurement else None,
        "risk_sheet": [r.model_dump(mode="json") for r in case.risks] if case.risks else None,
        "audit_record": case.quote_audit.model_dump(mode="json") if case.quote_audit else None,
    }
    return mapping.get(doc_type)
