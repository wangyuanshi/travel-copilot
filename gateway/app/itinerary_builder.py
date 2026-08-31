"""AI-2 itinerary builder: owned-route adjust or custom generate."""

from __future__ import annotations

from copy import deepcopy

from app.algorithm.constraints import evaluate_itinerary
from app.algorithm.matching import match_routes
from app.catalog import find_route
from app.llm import itinerary_copy
from app.schemas import (
    Activity,
    DayPlan,
    Itinerary,
    MealPlan,
    Requirements,
    Stay,
    TransportLeg,
)


def _day_from_dict(raw: dict) -> DayPlan:
    stay = None
    if raw.get("stay"):
        stay = Stay(**raw["stay"])
    acts = [Activity(**a) if not isinstance(a, Activity) else a for a in raw.get("activities", [])]
    return DayPlan(
        day=raw["day"],
        title=raw["title"],
        city=raw["city"],
        cities=raw.get("cities") or [raw["city"]],
        summary=raw.get("summary", ""),
        activities=acts,
        stay=stay,
        meals=MealPlan(),
        transport=[
            TransportLeg(mode="包车", from_place=raw["cities"][0], to_place=raw["cities"][-1], duration_hours=raw.get("driving_hours", 0))
        ]
        if raw.get("cities") and len(raw.get("cities", [])) > 1
        else [],
        driving_hours=raw.get("driving_hours", 0),
        altitude_m=raw.get("altitude_m"),
        shopping=raw.get("shopping", False),
        notes=raw.get("notes", ""),
    )


def _adjust_owned(route: dict, req: Requirements) -> tuple[list[DayPlan], list[str]]:
    days = [_day_from_dict(d) for d in deepcopy(route["days"])]
    notes: list[str] = []
    if req.party.children:
        for d in days:
            for a in d.activities:
                if "索道" in a.title or "玉龙" in a.title:
                    a.optional = True
                    a.description = (a.description or "") + " 亲子团改为可选，儿童可不登顶。"
            if d.altitude_m and d.altitude_m >= 3200:
                d.notes += " 预留吸氧；不适立即下行。"
        notes.append("高山索道改为可选")
    if any("购物" in x for x in req.must_avoid):
        for d in days:
            d.shopping = False
        notes.append("已关闭购物站")
    if req.pace.value == "relaxed":
        for d in days:
            if d.driving_hours > 4.5:
                d.notes += " 建议拆段或增加途中休息。"
                d.driving_hours = min(d.driving_hours, 4.8)
        notes.append("按轻松节奏限制车程")
    target_days = req.duration_days or len(days)
    if target_days < len(days):
        # drop last sightseeing before return
        keep = days[: target_days - 1] + [days[-1]]
        for i, d in enumerate(keep, start=1):
            d.day = i
        days = keep
        notes.append(f"压缩为 {target_days} 天")
    elif target_days > len(days):
        extra = target_days - len(days)
        insert_at = max(1, len(days) - 2)
        for i in range(extra):
            base = days[min(insert_at, len(days) - 1)]
            days.insert(
                insert_at,
                DayPlan(
                    day=0,
                    title=f"{base.city}自由活动日",
                    city=base.city,
                    cities=[base.city],
                    summary="缓冲日：补觉、轻步行或备选景点，不新增长途。",
                    activities=[Activity(time_of_day="all_day", title="自由活动 / 缓冲", optional=True)],
                    stay=base.stay,
                    driving_hours=0.5,
                ),
            )
        for i, d in enumerate(days, start=1):
            d.day = i
        notes.append(f"增加 {extra} 个缓冲日")
    return days, notes


CUSTOM_TEMPLATES = {
    "青海": [
        {"day": 1, "title": "抵达西宁，适应", "city": "西宁", "cities": ["西宁"], "summary": "接机入住，不排远途。", "activities": [{"time_of_day": "afternoon", "title": "东关清真大寺或广场轻松走"}], "stay": {"city": "西宁", "hotel_name": "西宁城西四星酒店", "hotel_level": "four_star", "nights": 1}, "driving_hours": 0.6},
        {"day": 2, "title": "西宁赴青海湖", "city": "青海湖", "cities": ["西宁", "青海湖"], "summary": "环湖取景，控制停留点。", "activities": [{"time_of_day": "all_day", "title": "青海湖二郎剑", "attraction_id": "qinghai-lake"}], "stay": {"city": "青海湖", "hotel_name": "青海湖畔民宿/酒店", "hotel_level": "four_star", "nights": 1}, "driving_hours": 3.5},
        {"day": 3, "title": "青海湖赴茶卡", "city": "茶卡", "cities": ["青海湖", "茶卡"], "summary": "盐湖摄影，注意防晒与午后人流。", "activities": [{"time_of_day": "afternoon", "title": "茶卡盐湖", "attraction_id": "chaka"}], "stay": {"city": "茶卡", "hotel_name": "茶卡盐湖附近酒店", "hotel_level": "three_star", "nights": 1}, "driving_hours": 3.0},
        {"day": 4, "title": "茶卡返西宁或德令哈方向缓冲", "city": "西宁", "cities": ["茶卡", "西宁"], "summary": "可按季节改倒淌河日落。", "activities": [{"time_of_day": "morning", "title": "盐湖补拍（可选）"}], "stay": {"city": "西宁", "hotel_name": "西宁城西四星酒店", "hotel_level": "four_star", "nights": 1}, "driving_hours": 4.0},
        {"day": 5, "title": "西宁市区", "city": "西宁", "cities": ["西宁"], "summary": "博物馆或塔尔寺，视体力。", "activities": [{"time_of_day": "morning", "title": "塔尔寺（可选）"}], "stay": {"city": "西宁", "hotel_name": "西宁城西四星酒店", "hotel_level": "four_star", "nights": 1}, "driving_hours": 1.5},
        {"day": 6, "title": "送机", "city": "西宁", "cities": ["西宁"], "summary": "按航班送机。", "activities": [{"time_of_day": "morning", "title": "送机"}], "stay": None, "driving_hours": 0.6},
    ]
}


def _custom_days(req: Requirements) -> list[DayPlan]:
    region = next((k for k in CUSTOM_TEMPLATES if any(k in d for d in req.destinations)), None)
    raw_days = CUSTOM_TEMPLATES.get(region)
    if not raw_days:
        dest = req.destinations[0] if req.destinations else "目的地"
        n = req.duration_days or 5
        days = []
        for i in range(1, n + 1):
            days.append(
                DayPlan(
                    day=i,
                    title=f"{dest} D{i}",
                    city=dest,
                    cities=[dest],
                    summary="定制骨架日，待计调填入具体景点与住宿。",
                    activities=[Activity(time_of_day="all_day", title="待排景点", optional=True)],
                    stay=None if i == n else Stay(city=dest, hotel_name=f"{dest}协议酒店待定", hotel_level=req.hotel_level.value, nights=1),
                    driving_hours=2.0 if i not in (1, n) else 0.8,
                )
            )
        return days
    days = [_day_from_dict(d) for d in deepcopy(raw_days)]
    target = req.duration_days or len(days)
    if target != len(days):
        # reuse owned adjust logic by wrapping
        fake_route = {"days": [d.model_dump() for d in days]}
        days, _ = _adjust_owned(fake_route, req)
    return days


def generate_itinerary(req: Requirements) -> Itinerary:
    match = match_routes(req)
    if match.matched and match.source_route_id:
        route = find_route(match.source_route_id)
        assert route
        days, extra = _adjust_owned(route, req)
        match.adjustments = list(dict.fromkeys([*match.adjustments, *extra]))
        title = route["name"]
        if req.duration_days and req.duration_days != route["duration_days"]:
            title = title.replace(str(route["duration_days"]) + "日", f"{req.duration_days}日")
        theme = route["theme"]
        dests = list(route["destinations"])
        for d in req.destinations:
            if d not in dests:
                dests.append(d)
        highlights = route.get("highlights", [])
    else:
        days = _custom_days(req)
        dests = req.destinations or [days[0].city]
        title = f"{'·'.join(dests[:3])}定制{len(days)}日"
        theme = "定制"
        highlights = req.must_include or dests[:3]
    itinerary = Itinerary(
        title=title,
        theme=theme,
        duration_days=len(days),
        nights=max(0, len(days) - 1),
        destinations=dests,
        days=days,
        highlights=highlights,
        inclusions=["酒店", "包车", "导游", "行程所列门票", "团队午餐"],
        exclusions=["往返大交通", "个人消费", "行程外门票", "单房差"],
        route_match=match,
        notes=itinerary_copy(title, match.mode, match.adjustments),
    )
    itinerary.constraint_findings = evaluate_itinerary(itinerary, req)
    return itinerary
