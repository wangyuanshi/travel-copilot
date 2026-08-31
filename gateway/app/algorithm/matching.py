"""Owned-route matching. Keyword + structured overlap, no embeddings required for demo."""

from __future__ import annotations

from app.catalog import ROUTES
from app.config import get_settings
from app.schemas import Requirements, RouteMatch


def _norm(s: str) -> str:
    return s.replace("省", "").replace("市", "").strip()


def score_route(req: Requirements, route: dict) -> float:
    dests = {_norm(d) for d in req.destinations}
    route_dests = {_norm(d) for d in route["destinations"]}
    if not dests:
        dest_score = 0.2
    else:
        overlap = dests & route_dests
        # parent-child: 云南 covers 大理
        parent_hit = 0
        for d in dests:
            if any(d in rd or rd in d for rd in route_dests):
                parent_hit += 1
        dest_score = max(len(overlap) / max(len(dests), 1), parent_hit / max(len(dests), 1))

    duration_score = 1.0
    if req.duration_days:
        duration_score = max(0.0, 1 - abs(req.duration_days - route["duration_days"]) / 8)

    pace_score = 1.0 if req.pace.value == route.get("pace", "standard") else 0.7
    family = "family" if (req.party.children or req.party.infants) else ""
    senior = "senior" if req.party.seniors else ""
    suitable = set(route.get("suitable", []))
    crowd_score = 0.8
    if family and "family" in suitable:
        crowd_score = 1.0
    if senior and "family" not in suitable and route.get("theme") == "高原深度":
        crowd_score = 0.4

    return dest_score * 0.55 + duration_score * 0.25 + pace_score * 0.1 + crowd_score * 0.1


def match_routes(req: Requirements) -> RouteMatch:
    ranked = sorted(
        ((score_route(req, r), r) for r in ROUTES),
        key=lambda x: x[0],
        reverse=True,
    )
    threshold = get_settings().owned_route_match_threshold
    top_score, top = ranked[0]
    candidates = [
        {"id": r["id"], "name": r["name"], "similarity": round(s, 3), "days": r["duration_days"]}
        for s, r in ranked[:4]
    ]
    if top_score >= threshold:
        adjustments: list[str] = []
        if req.duration_days and req.duration_days != top["duration_days"]:
            adjustments.append(f"天数由 {top['duration_days']} 调整为 {req.duration_days}")
        if req.party.children:
            adjustments.append("按亲子节奏降低强制高山项目，改为可选")
        if any("购物" in x for x in req.must_avoid):
            adjustments.append("剔除任何进店/购物站")
        if req.pace.value == "relaxed":
            adjustments.append("压缩车程，增加自由活动")
        return RouteMatch(
            matched=True,
            mode="owned_adjust",
            source_route_id=top["id"],
            source_route_name=top["name"],
            similarity=round(top_score, 3),
            adjustments=adjustments,
            candidates=candidates,
        )
    return RouteMatch(
        matched=False,
        mode="custom",
        similarity=round(top_score, 3),
        adjustments=["自有线路库无足够贴近产品，转为定制生成"],
        candidates=candidates,
    )
