"""Resource aggregation: rooms, vehicles, guides — deterministic."""

from __future__ import annotations

from math import ceil

from app.catalog import VEHICLES, region_of
from app.schemas import Itinerary, Requirements, ResourcePlan


def plan_rooms(req: Requirements) -> tuple[list[dict], list[str]]:
    notes: list[str] = []
    adults = req.party.adults
    children = req.party.children
    infants = req.party.infants
    ages = req.party.child_ages or [8] * children

    extra_beds = 0
    own_rooms_for_teens = 0
    shareable = 0
    for age in ages:
        if age >= 12:
            own_rooms_for_teens += 1
        elif age >= 6:
            extra_beds += 1
            shareable += 1
        else:
            shareable += 1
            notes.append(f"{age}岁儿童按加床或与家长同住计")

    base_rooms = ceil(adults / 2) if adults else 1
    # teens get extra room if odd adult leftover cannot absorb
    leftover_adult_beds = base_rooms * 2 - adults
    teen_need = max(0, own_rooms_for_teens - leftover_adult_beds)
    rooms = base_rooms + ceil(teen_need / 2) if teen_need else base_rooms
    if extra_beds > leftover_adult_beds + (rooms * 2 - adults - leftover_adult_beds):
        # if too many extra beds, add a room
        if extra_beds > rooms:
            rooms += 1
            notes.append("儿童加床数量较多，增开一间房")

    if infants:
        notes.append("婴儿不占床，请确认酒店婴儿床政策")

    room_list = [
        {
            "type": "标准间/亲子房",
            "qty": rooms,
            "extra_bed": min(extra_beds, rooms),
            "occupancy_note": f"{adults}成人 + {children}儿童 + {infants}婴儿",
        }
    ]
    return room_list, notes


def plan_vehicles(req: Requirements, itinerary: Itinerary) -> list[dict]:
    pax = req.party.adults + req.party.children + req.party.infants
    luggage_factor = 1 if pax <= 2 else 0
    need_seats = pax + luggage_factor
    # guide may take a seat
    need_seats += 1
    vehicle_days = max(1, itinerary.duration_days - (1 if itinerary.days[-1].driving_hours <= 1 else 0))
    chosen = None
    for v in sorted(VEHICLES, key=lambda x: x["seats"]):
        if v["seats"] >= need_seats:
            chosen = v
            break
    if chosen is None:
        chosen = VEHICLES[-1]
        qty = ceil(need_seats / chosen["seats"])
    else:
        qty = 1
    return [
        {
            "vehicle_id": chosen["id"],
            "name": chosen["name"],
            "qty": qty,
            "days": max(vehicle_days, itinerary.nights),
            "seats": chosen["seats"],
            "pax": pax,
        }
    ]


def plan_guides(req: Requirements, itinerary: Itinerary) -> list[dict]:
    pax = req.party.total
    region = region_of(itinerary.destinations or req.destinations)
    qty = 1 if pax <= 10 else 2
    return [
        {
            "name": f"{region}全程导游",
            "region": region,
            "qty": qty,
            "days": itinerary.duration_days,
            "language": "中文",
        }
    ]


def plan_tickets(itinerary: Itinerary) -> list[dict]:
    items = []
    for day in itinerary.days:
        for act in day.activities:
            if act.attraction_id:
                items.append(
                    {
                        "attraction_id": act.attraction_id,
                        "name": act.title,
                        "day": day.day,
                        "city": day.city,
                    }
                )
    return items


def plan_meals(req: Requirements, itinerary: Itinerary) -> list[dict]:
    lunch_days = max(0, itinerary.duration_days - 1)
    return [
        {
            "name": "团队午餐",
            "qty": lunch_days * req.party.total,
            "unit": "人餐",
            "per_pax_days": lunch_days,
        }
    ]


def aggregate(req: Requirements, itinerary: Itinerary) -> ResourcePlan:
    rooms, notes = plan_rooms(req)
    nights = itinerary.nights or max(1, itinerary.duration_days - 1)
    return ResourcePlan(
        rooms=rooms,
        room_nights=rooms[0]["qty"] * nights,
        vehicles=plan_vehicles(req, itinerary),
        guides=plan_guides(req, itinerary),
        tickets=plan_tickets(itinerary),
        meals=plan_meals(req, itinerary),
        notes=notes,
    )
