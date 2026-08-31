"""Deterministic constraint engine — unit-testable, no LLM."""

from __future__ import annotations

from app.schemas import ConstraintFinding, Itinerary, Pace, Requirements


def evaluate_itinerary(itinerary: Itinerary, req: Requirements) -> list[ConstraintFinding]:
    findings: list[ConstraintFinding] = []
    days = itinerary.days
    if req.duration_days and itinerary.duration_days != req.duration_days:
        findings.append(
            ConstraintFinding(
                code="DURATION_MISMATCH",
                severity="error",
                message=f"行程天数 {itinerary.duration_days} 与需求 {req.duration_days} 不一致",
            )
        )

    cities = {d.city for d in days if d.city}
    if req.destinations:
        dest_set = set(req.destinations)
        uncovered = [
            d
            for d in dest_set
            if d not in cities
            and d not in itinerary.destinations
            and not any(d in c for c in cities)
        ]
        parent_ok = any(
            parent in "".join(itinerary.destinations) or parent in "".join(cities)
            for parent in dest_set
        )
        if uncovered and not parent_ok:
            findings.append(
                ConstraintFinding(
                    code="DEST_GAP",
                    severity="warn",
                    message=f"需求目的地可能未覆盖：{', '.join(uncovered)}",
                )
            )

    max_drive = {Pace.RELAXED: 4.5, Pace.STANDARD: 6.0, Pace.TIGHT: 8.0}[req.pace]
    for day in days:
        if day.driving_hours > max_drive:
            findings.append(
                ConstraintFinding(
                    code="DRIVE_TOO_LONG",
                    severity="warn" if req.pace != Pace.RELAXED else "error",
                    message=f"D{day.day} 车程 {day.driving_hours}h，超过{req.pace.value}节奏上限 {max_drive}h",
                    day=day.day,
                )
            )
        if day.shopping and any("购物" in x for x in req.must_avoid):
            findings.append(
                ConstraintFinding(
                    code="SHOPPING_FORBIDDEN",
                    severity="error",
                    message=f"D{day.day} 含购物安排，但客户明确拒绝购物店",
                    day=day.day,
                )
            )
        if day.altitude_m and day.altitude_m >= 3000 and (req.party.seniors or req.party.children):
            findings.append(
                ConstraintFinding(
                    code="ALTITUDE_SENSITIVE",
                    severity="warn",
                    message=f"D{day.day} 海拔约 {day.altitude_m}m，团中有老人或儿童，需缓冲与可选方案",
                    day=day.day,
                )
            )

    city_count = len({d.city for d in days if d.city})
    if req.duration_days and city_count > max(2, (req.duration_days + 1) // 2 + 1):
        findings.append(
            ConstraintFinding(
                code="TOO_MANY_CITIES",
                severity="warn",
                message=f"{req.duration_days} 天安排 {city_count} 个城市，节奏可能过密",
            )
        )

    nights = sum((d.stay.nights if d.stay else 0) for d in days)
    expected_nights = (req.duration_days or itinerary.duration_days) - 1
    if expected_nights > 0 and abs(nights - expected_nights) > 1:
        findings.append(
            ConstraintFinding(
                code="NIGHTS_MISMATCH",
                severity="warn",
                message=f"间夜合计 {nights}，预期约 {expected_nights}",
            )
        )

    if req.party.children and any(
        "索道" in (a.title + a.description) for d in days for a in d.activities
    ):
        findings.append(
            ConstraintFinding(
                code="KIDS_HIGH_ACTIVITY",
                severity="warn",
                message="含高山索道类项目，建议改为可选并准备拒登方案",
            )
        )
    return findings
