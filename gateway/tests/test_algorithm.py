from app.algorithm.matching import match_routes
from app.algorithm.quoting import compute_quote
from app.algorithm.resources import plan_rooms, plan_vehicles
from app.catalog import find_hotel
from app.itinerary_builder import generate_itinerary
from app.pipeline import analyze_requirement, audit_quote, calculate_cost, generate_quote
from app.schemas import HotelLevel, Itinerary, Pace, Party, Requirements, RouteMatch, Stay, DayPlan


def _req(**kwargs) -> Requirements:
    base = dict(
        party=Party(adults=2, children=2, child_ages=[6, 9], total=4),
        duration_days=8,
        destinations=["云南", "大理", "丽江"],
        pace=Pace.RELAXED,
        hotel_level=HotelLevel.FOUR_STAR,
        must_avoid=["强制购物"],
    )
    base.update(kwargs)
    return Requirements(**base)


def test_rooms_family_of_four():
    rooms, _ = plan_rooms(_req())
    assert rooms[0]["qty"] == 2 or rooms[0]["qty"] == 1
    assert rooms[0]["qty"] >= 1


def test_vehicle_fits_family_plus_guide():
    it = generate_itinerary(_req())
    vehicles = plan_vehicles(_req(), it)
    assert vehicles[0]["seats"] >= 5


def test_owned_hotel_preferred():
    hotel = find_hotel("大理", "four_star")
    assert hotel is not None
    assert hotel["room_cost"] == 680


def test_yunnan_hits_owned_route():
    m: RouteMatch = match_routes(_req())
    assert m.matched
    assert m.mode == "owned_adjust"
    assert m.source_route_id is not None


def test_qinghai_is_custom():
    req = _req(destinations=["青海", "茶卡盐湖", "青海湖"], duration_days=6, party=Party(adults=2, total=2))
    m = match_routes(req)
    assert m.mode == "custom"
    it = generate_itinerary(req)
    assert it.route_match.mode == "custom"
    assert any("茶卡" in d.city or "茶卡" in d.title for d in it.days)


def test_quality_gate_blocks_impossible_tibet():
    result = analyze_requirement(
        "3位65岁以上老人，想3天玩遍拉萨和林芝，住经济型但要五星海景，必须含布达拉宫和巴松措，预算人均2000，要轻松不赶路。"
    )
    assert result.quality_gate.status.value in ("block", "warn")
    assert result.quality_gate.contradictions or result.quality_gate.issues


def test_cost_uses_owned_prices_for_yunnan():
    req = _req()
    it = generate_itinerary(req)
    cost = calculate_cost(req, it)
    assert cost.cost_sheet.subtotal_owned > 0
    assert any(l.source.value == "owned" for l in cost.cost_sheet.lines)


def test_quote_math_is_deterministic():
    req = _req()
    it = generate_itinerary(req)
    cost = calculate_cost(req, it).cost_sheet
    q1 = compute_quote(req, cost)
    q2 = compute_quote(req, cost)
    assert q1.sell_total == q2.sell_total
    assert q1.sell_total >= q1.cost_total


def test_audit_rejects_low_margin():
    req = _req()
    it = generate_itinerary(req)
    cost = calculate_cost(req, it).cost_sheet
    quote = generate_quote(req, it, cost, margin_overrides={k: 0.02 for k in ("hotel", "vehicle", "guide", "ticket", "meal", "other")})
    audit = audit_quote(req, it, cost, quote.quote, quote.risks)
    assert audit.verdict.value in ("reject", "conditional")
    assert "quote" in audit.revision_targets or any(f.code == "MARGIN_LOW" for f in audit.findings)
