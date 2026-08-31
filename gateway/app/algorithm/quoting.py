"""Deterministic quotation math. LLM only writes copy, never numbers."""

from __future__ import annotations

from app.catalog import DEFAULT_MARGINS
from app.schemas import (
    CostSheet,
    PriceSource,
    ProcurementItem,
    QuoteLine,
    QuoteSheet,
    Requirements,
    RiskItem,
)


def compute_quote(
    req: Requirements,
    cost: CostSheet,
    margin_overrides: dict[str, float] | None = None,
    service_level: str = "标准小包团",
) -> QuoteSheet:
    margins = {**DEFAULT_MARGINS, **(margin_overrides or {})}
    qlines: list[QuoteLine] = []
    cost_total = 0.0
    sell_total = 0.0
    for line in cost.lines:
        if line.amount is None:
            continue
        rate = margins.get(line.category, margins["other"])
        sell = round(line.amount * (1 + rate), 2)
        cost_total += line.amount
        sell_total += sell
        qlines.append(
            QuoteLine(
                cost_line_id=line.id,
                category=line.category,
                name=line.name,
                cost_amount=line.amount,
                margin_rate=rate,
                sell_amount=sell,
                source=line.source,
            )
        )
    party = max(1, req.party.total)
    margin_rate = 0.0 if sell_total <= 0 else (sell_total - cost_total) / sell_total
    return QuoteSheet(
        party_size=party,
        cost_total=round(cost_total, 2),
        sell_total=round(sell_total, 2),
        gross_margin_rate=round(margin_rate, 4),
        per_person=round(sell_total / party, 2),
        lines=qlines,
        category_margins=margins,
        service_level=service_level,
    )


def build_procurement(cost: CostSheet) -> list[ProcurementItem]:
    items: list[ProcurementItem] = []
    for line in cost.lines:
        if line.source == PriceSource.OWNED:
            status = "ready"
        elif line.source == PriceSource.MISSING or line.amount is None:
            status = "missing"
        else:
            status = "need_confirm"
        items.append(
            ProcurementItem(
                name=line.name,
                category=line.category,
                qty=line.qty,
                unit=line.unit,
                estimated_cost=line.amount,
                source=line.source,
                vendor_hint="自有协议供应商" if line.source == PriceSource.OWNED else "待询价/外采",
                status=status,
            )
        )
    return items


def detect_risks(req: Requirements, cost: CostSheet, itinerary_findings: list) -> list[RiskItem]:
    risks: list[RiskItem] = []
    if cost.missing_count:
        risks.append(
            RiskItem(
                code="MISSING_PRICE",
                level="high",
                title="存在空价成本项",
                detail=f"{cost.missing_count} 条成本无价格，对客报价可能缺口。",
                owner="ops",
                mitigation="计调补齐后再锁报价；或在报价中标注不含此项。",
            )
        )
    if cost.subtotal_ai_search > 0:
        risks.append(
            RiskItem(
                code="AI_PRICE_UNVERIFIED",
                level="medium",
                title="含 AI 检索价格",
                detail="外网参考价不得直接写入合同成本，需人工复核。",
                owner="ops",
                mitigation="采购确认后将 source 改为 manual/owned。",
            )
        )
    if req.party.seniors or req.party.children:
        risks.append(
            RiskItem(
                code="VULNERABLE_TRAVELERS",
                level="medium",
                title="老人或儿童出行",
                detail="需确认高反、车程、保险与紧急联系人。",
                owner="sales",
                mitigation="行程中高山项目改为可选，投保含高反与取消。",
            )
        )
    if req.budget.amount and cost.estimated_total:
        budget_total = req.budget.amount * (req.party.total if req.budget.per_person else 1)
        if cost.estimated_total > budget_total * 0.85:
            risks.append(
                RiskItem(
                    code="BUDGET_TIGHT",
                    level="medium",
                    title="成本已接近客户预算",
                    detail="毛利空间可能不足，需提前管理预期。",
                    owner="sales",
                    mitigation="降低酒店星级或减少付费景点。",
                )
            )
    if any(getattr(f, "code", "") == "DRIVE_TOO_LONG" for f in itinerary_findings):
        risks.append(
            RiskItem(
                code="FATIGUE",
                level="medium",
                title="单日车程过长",
                detail="投诉与安全风险上升。",
                owner="ops",
                mitigation="拆日或改飞机/火车。",
            )
        )
    return risks
