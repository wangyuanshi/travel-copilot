"""Price lookup: owned first, then AI-search index, else missing. LLM never invents amounts."""

from __future__ import annotations

from app.catalog import GUIDES, MEALS, VEHICLES, WEB_PRICES, find_hotel, find_ticket
from app.schemas import CostLine, CostSheet, Itinerary, PriceSource, Requirements, ResourcePlan


def _owned_hotel_line(city: str, level: str, qty: int, nights: int, idx: int) -> CostLine:
    hotel = find_hotel(city, level)
    if hotel:
        unit = float(hotel["room_cost"])
        return CostLine(
            id=f"hotel-{idx}-{city}",
            category="hotel",
            name=hotel["name"],
            spec=f"{city} / {hotel['level']} / {nights}晚",
            qty=qty * nights,
            unit="间夜",
            unit_cost=unit,
            amount=round(unit * qty * nights, 2),
            source=PriceSource.OWNED,
            source_ref=hotel["id"],
            confidence=0.95,
            city=city,
        )
    # try web then missing
    web = _search(f"{city}四星酒店") or _search(f"{city}酒店")
    if web:
        return CostLine(
            id=f"hotel-{idx}-{city}",
            category="hotel",
            name=web["name"],
            spec=f"{city} / 网络参考",
            qty=qty * nights,
            unit="间夜",
            unit_cost=web["unit_cost"],
            amount=round(web["unit_cost"] * qty * nights, 2),
            source=PriceSource.AI_SEARCH,
            source_ref="web-index",
            confidence=0.55,
            city=city,
            note=web.get("note", "需人工复核"),
        )
    return CostLine(
        id=f"hotel-{idx}-{city}",
        category="hotel",
        name=f"{city}住宿（待询）",
        spec=level,
        qty=qty * nights,
        unit="间夜",
        source=PriceSource.MISSING,
        confidence=0.0,
        city=city,
        note="自有价格库与外网检索均无匹配，留空待计调询价",
    )


def _search(query: str) -> dict | None:
    q = query.replace(" ", "")
    for item in WEB_PRICES:
        if any(tok in q for tok in item["query"] if len(tok) >= 2) or item["query"] in q:
            return item
        if any(tok in item["query"] for tok in [query[:2], query[:3]] if len(tok) >= 2):
            return item
    for item in WEB_PRICES:
        if item["name"][:2] in query or query[:2] in item["name"]:
            return item
    return None


def build_cost_sheet(req: Requirements, itinerary: Itinerary, plan: ResourcePlan) -> CostSheet:
    lines: list[CostLine] = []
    rooms_qty = plan.rooms[0]["qty"] if plan.rooms else 1
    # group stays by city
    city_nights: dict[str, int] = {}
    for day in itinerary.days:
        if day.stay:
            city_nights[day.stay.city] = city_nights.get(day.stay.city, 0) + day.stay.nights
    for i, (city, nights) in enumerate(city_nights.items(), start=1):
        lines.append(_owned_hotel_line(city, req.hotel_level.value, rooms_qty, nights, i))

    for i, v in enumerate(plan.vehicles, start=1):
        catalog = next((x for x in VEHICLES if x["id"] == v["vehicle_id"]), None)
        if catalog:
            days = int(v["days"])
            lines.append(
                CostLine(
                    id=f"vehicle-{i}",
                    category="vehicle",
                    name=catalog["name"],
                    spec=f"{days}天 × {v['qty']}辆",
                    qty=days * v["qty"],
                    unit="车天",
                    unit_cost=float(catalog["day_cost"]),
                    amount=round(catalog["day_cost"] * days * v["qty"], 2),
                    source=PriceSource.OWNED,
                    source_ref=catalog["id"],
                    confidence=0.92,
                )
            )
        else:
            web = _search("青海包车7座") if "青海" in "".join(itinerary.destinations) else None
            if web:
                lines.append(
                    CostLine(
                        id=f"vehicle-{i}",
                        category="vehicle",
                        name=web["name"],
                        spec=f"{v['days']}天",
                        qty=v["days"],
                        unit="车天",
                        unit_cost=web["unit_cost"],
                        amount=round(web["unit_cost"] * v["days"], 2),
                        source=PriceSource.AI_SEARCH,
                        source_ref="web-index",
                        confidence=0.5,
                        note=web.get("note", ""),
                    )
                )
            else:
                lines.append(
                    CostLine(
                        id=f"vehicle-{i}",
                        category="vehicle",
                        name=v.get("name", "包车"),
                        qty=v["days"],
                        unit="车天",
                        source=PriceSource.MISSING,
                        note="无自有车价，检索未命中",
                    )
                )

    for i, g in enumerate(plan.guides, start=1):
        catalog = next((x for x in GUIDES if x["region"] == g["region"]), None)
        if catalog:
            lines.append(
                CostLine(
                    id=f"guide-{i}",
                    category="guide",
                    name=catalog["name"],
                    spec=f"{g['days']}天 × {g['qty']}人",
                    qty=g["days"] * g["qty"],
                    unit="人天",
                    unit_cost=float(catalog["day_cost"]),
                    amount=round(catalog["day_cost"] * g["days"] * g["qty"], 2),
                    source=PriceSource.OWNED,
                    source_ref=catalog["id"],
                    confidence=0.9,
                )
            )
        else:
            web = _search(f"{g['region']}导游")
            if web:
                lines.append(
                    CostLine(
                        id=f"guide-{i}",
                        category="guide",
                        name=web["name"],
                        qty=g["days"] * g["qty"],
                        unit="人天",
                        unit_cost=web["unit_cost"],
                        amount=round(web["unit_cost"] * g["days"] * g["qty"], 2),
                        source=PriceSource.AI_SEARCH,
                        source_ref="web-index",
                        confidence=0.5,
                        note=web.get("note", ""),
                    )
                )
            else:
                lines.append(
                    CostLine(
                        id=f"guide-{i}",
                        category="guide",
                        name=g["name"],
                        qty=g["days"],
                        unit="人天",
                        source=PriceSource.MISSING,
                        note="导游价待询",
                    )
                )

    adults = req.party.adults + req.party.seniors
    children = req.party.children
    for i, t in enumerate(plan.tickets, start=1):
        ticket = find_ticket(t.get("attraction_id"))
        if ticket:
            unit_cost = ticket["adult"] * adults + ticket["child"] * children
            if unit_cost == 0:
                continue
            lines.append(
                CostLine(
                    id=f"ticket-{i}",
                    category="ticket",
                    name=ticket["name"],
                    spec=f"成人{adults}×{ticket['adult']} + 儿童{children}×{ticket['child']}",
                    qty=1,
                    unit="批",
                    unit_cost=float(unit_cost),
                    amount=float(unit_cost),
                    source=PriceSource.OWNED,
                    source_ref=ticket["id"],
                    confidence=0.88,
                    day=t.get("day"),
                    city=t.get("city", ""),
                )
            )
        else:
            web = _search(t.get("name", ""))
            if web:
                pax = req.party.total
                lines.append(
                    CostLine(
                        id=f"ticket-{i}",
                        category="ticket",
                        name=web["name"],
                        qty=pax,
                        unit="人",
                        unit_cost=web["unit_cost"],
                        amount=round(web["unit_cost"] * pax, 2),
                        source=PriceSource.AI_SEARCH,
                        source_ref="web-index",
                        confidence=0.5,
                        day=t.get("day"),
                        note=web.get("note", ""),
                    )
                )
            else:
                lines.append(
                    CostLine(
                        id=f"ticket-{i}",
                        category="ticket",
                        name=t.get("name", "门票"),
                        qty=req.party.total,
                        unit="人",
                        source=PriceSource.MISSING,
                        day=t.get("day"),
                        note="门票待询，可先按景区官网人工补录",
                    )
                )

    lunch_days = max(0, itinerary.duration_days - 1)
    if lunch_days:
        meal_cost = (
            MEALS["adult_lunch"] * (req.party.adults + req.party.seniors)
            + MEALS["child_lunch"] * req.party.children
        ) * lunch_days
        lines.append(
            CostLine(
                id="meal-lunch",
                category="meal",
                name="团队午餐（参考）",
                spec=f"{lunch_days}天",
                qty=1,
                unit="批",
                unit_cost=float(meal_cost),
                amount=float(meal_cost),
                source=PriceSource.OWNED,
                source_ref="meal-table",
                confidence=0.7,
                note="餐标可按客户升级",
            )
        )

    owned = sum(l.amount or 0 for l in lines if l.source == PriceSource.OWNED)
    ai = sum(l.amount or 0 for l in lines if l.source == PriceSource.AI_SEARCH)
    manual = sum(l.amount or 0 for l in lines if l.source == PriceSource.MANUAL)
    missing = sum(1 for l in lines if l.source == PriceSource.MISSING or l.amount is None)
    estimated = owned + ai + manual
    return CostSheet(
        resource_plan=plan,
        lines=lines,
        subtotal_owned=round(owned, 2),
        subtotal_ai_search=round(ai, 2),
        subtotal_manual=round(manual, 2),
        missing_count=missing,
        estimated_total=round(estimated, 2),
    )
