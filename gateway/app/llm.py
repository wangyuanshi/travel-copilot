"""LLM adapters. Production would call Dify; demo uses a structured mock."""

from __future__ import annotations

import re
from datetime import date

from app.catalog import AUDITOR
from app.schemas import (
    AuditFinding,
    AuditVerdict,
    Budget,
    CustomerProfile,
    HotelLevel,
    Pace,
    Party,
    QualityGate,
    QualityIssue,
    QualityStatus,
    Requirements,
    TravelWindow,
)


MONTHS = {
    "1月": 1, "2月": 2, "3月": 3, "4月": 4, "5月": 5, "6月": 6,
    "7月": 7, "8月": 8, "9月": 9, "10月": 10, "11月": 11, "12月": 12,
    "春节": 2, "暑假": 7, "国庆": 10, "五一": 5,
}

DEST_VOCAB = [
    "香格里拉", "西双版纳", "九寨沟", "青海湖", "茶卡盐湖", "蜈支洲",
    "大理", "丽江", "昆明", "拉萨", "林芝", "三亚", "海南", "西藏",
    "新疆", "四川", "成都", "云南", "青海", "西宁", "德令哈", "黄龙",
]


def _party_from_text(text: str) -> Party:
    adults = 2
    children = 0
    infants = 0
    seniors = 0
    ages: list[int] = []
    if m := re.search(r"一家四口|四口之家", text):
        adults, children = 2, 2
    if m := re.search(r"(\d+)\s*位?成人", text):
        adults = int(m.group(1))
    if m := re.search(r"两个大人|2个大人|俩大人", text):
        adults = 2
    if m := re.search(r"(\d+)\s*个?(小孩|孩子|儿童)", text):
        children = int(m.group(1))
    if "两个孩子" in text or "俩孩子" in text:
        children = 2
    if m := re.search(r"(\d+)\s*位?(老人|岁以上)", text):
        seniors = int(m.group(1))
    if re.search(r"\d+位65岁|老人", text) and seniors == 0:
        if m := re.search(r"(\d+)位.{0,6}老人", text):
            seniors = int(m.group(1))
        elif "老人" in text:
            seniors = max(seniors, 1)
    for m in re.finditer(r"(\d{1,2})\s*岁", text):
        age = int(m.group(1))
        if age <= 2:
            infants += 1
        elif age < 18:
            ages.append(age)
            children = max(children, len(ages))
        elif age >= 60:
            seniors += 1
    if "情侣" in text or "两人" in text or "两个人" in text:
        if children == 0 and seniors == 0:
            adults = 2
    if "一家三口" in text:
        adults, children = 2, 1
    return Party(
        adults=max(1, adults),
        children=children,
        infants=infants,
        seniors=seniors,
        child_ages=ages,
        total=adults + children + infants,
    )


def _destinations(text: str) -> list[str]:
    found: list[str] = []
    for d in DEST_VOCAB:
        if d in text and d not in found:
            found.append(d)
    return found


def _duration(text: str) -> int | None:
    if m := re.search(r"(\d+)\s*天\s*(\d+)\s*晚", text):
        return int(m.group(1))
    if m := re.search(r"(\d+)\s*天", text):
        return int(m.group(1))
    if m := re.search(r"(\d+)\s*日", text):
        return int(m.group(1))
    return None


def _budget(text: str) -> Budget:
    per_person = "人均" in text or "不含大交通" in text
    amount = None
    if m := re.search(r"人均.{0,6}?(\d+)\s*万", text):
        amount = float(m.group(1)) * 10000
        per_person = True
    elif m := re.search(r"人均预算.{0,4}?(\d+)", text):
        amount = float(m.group(1))
        per_person = True
    elif m := re.search(r"预算.{0,6}?(\d+)\s*元", text):
        amount = float(m.group(1))
    elif m := re.search(r"预算.{0,4}?(\d+)", text):
        amount = float(m.group(1))
    flex = "flexible" if "灵活" in text else "unknown"
    if "必须" in text and amount:
        flex = "strict"
    return Budget(amount=amount, per_person=per_person, flexibility=flex)


def _pace(text: str) -> Pace:
    if any(k in text for k in ("不要太赶", "轻松", "慢", "度假", "不赶路")):
        return Pace.RELAXED
    if any(k in text for k in ("紧凑", "玩遍", "全部打卡")):
        return Pace.TIGHT
    return Pace.STANDARD


def _hotel(text: str) -> HotelLevel:
    if "五星" in text or "海景" in text and "五星" in text:
        return HotelLevel.FIVE_STAR
    if "经济" in text or "快捷" in text:
        return HotelLevel.THREE_STAR
    if "精品" in text:
        return HotelLevel.BOUTIQUE
    return HotelLevel.FOUR_STAR


def _window(text: str) -> TravelWindow:
    season = ""
    month = None
    for k, v in MONTHS.items():
        if k in text:
            month = v
            season = k
            break
    start = date(2026, month, 10) if month else None
    return TravelWindow(start_date=start, season_note=season)


def parse_intake(text: str) -> tuple[CustomerProfile, Requirements, QualityGate, str]:
    party = _party_from_text(text)
    dests = _destinations(text)
    duration = _duration(text)
    budget = _budget(text)
    pace = _pace(text)
    hotel = _hotel(text)
    prefs = []
    special = []
    must_include = []
    must_avoid = []
    if "摄影" in text:
        prefs.append("摄影")
    if "亲子" in text or party.children:
        prefs.append("亲子友好")
    if "不要太赶" in text or "轻松" in text:
        prefs.append("轻松节奏")
    if "购物" in text and any(k in text for k in ("不要", "别", "拒绝", "不进店")):
        must_avoid.append("强制购物")
    if "不要进店" in text or "不要购物" in text or "不进店" in text:
        must_avoid.append("强制购物")
    if "高血压" in text or "高反" in text:
        special.append("健康关注：高血压/高反风险")
    if "包车" in text:
        prefs.append("包车")
    for token in ("布达拉宫", "巴松措", "玉龙雪山", "茶卡盐湖", "青海湖"):
        if token in text:
            must_include.append(token)

    city = ""
    for c in ("上海", "杭州", "北京", "广州", "深圳", "成都", "南京"):
        if c in text:
            city = c
            break
    traveler = "family" if party.children else ("senior" if party.seniors else ("couple" if party.adults == 2 else "custom"))
    customer = CustomerProfile(
        name="待补全",
        city=city,
        traveler_type=traveler,
        notes="由需求文本抽取，人工闸门需核对联系方式",
    )
    req = Requirements(
        party=party,
        duration_days=duration,
        destinations=dests,
        departure_city=city,
        travel_window=_window(text),
        preferences=prefs,
        special_requirements=special,
        must_include=must_include,
        must_avoid=must_avoid,
        budget=budget,
        pace=pace,
        hotel_level=hotel,
    )
    gate = quality_gate(req, text)
    summary = (
        f"{city or '客户'}{party.adults}大{party.children}小"
        f"{('+' + str(party.seniors) + '老') if party.seniors else ''}，"
        f"{'、'.join(dests) or '目的地待确认'}，"
        f"{duration or '?'}天，{pace.value}节奏，{hotel.value}酒店。"
    )
    return customer, req, gate, summary


def quality_gate(req: Requirements, text: str) -> QualityGate:
    issues: list[QualityIssue] = []
    missing: list[str] = []
    contradictions: list[str] = []
    if not req.destinations:
        missing.append("destinations")
        issues.append(QualityIssue(code="NO_DEST", severity=QualityStatus.BLOCK, field="destinations", message="未识别到目的地", suggestion="请客户确认要去的城市/景区"))
    if not req.duration_days:
        missing.append("duration_days")
        issues.append(QualityIssue(code="NO_DAYS", severity=QualityStatus.WARN, field="duration_days", message="未识别行程天数", suggestion="补天数后再生成行程"))
    if not req.travel_window.start_date and not req.travel_window.season_note:
        missing.append("travel_window")
        issues.append(QualityIssue(code="NO_DATE", severity=QualityStatus.WARN, field="travel_window", message="出行日期不明", suggestion="至少确认月份或淡旺季"))
    if not req.budget.amount:
        missing.append("budget")
        issues.append(QualityIssue(code="NO_BUDGET", severity=QualityStatus.WARN, field="budget", message="预算未给出", suggestion="便于选酒店与是否含门票"))

    if req.duration_days and req.duration_days <= 3 and any(d in (req.destinations or []) for d in ("林芝", "拉萨", "西藏")):
        contradictions.append("3天内难以完成拉萨+林芝，且老人不适合高密度高原行程")
        issues.append(QualityIssue(code="TIBET_TOO_SHORT", severity=QualityStatus.BLOCK, field="duration_days", message="西藏线天数严重不足", suggestion="拉萨林芝建议至少6-7天并含适应日"))
    if req.party.seniors and req.pace == Pace.TIGHT:
        contradictions.append("老年团与紧凑节奏冲突")
        issues.append(QualityIssue(code="SENIOR_PACE", severity=QualityStatus.WARN, field="pace", message="老年客人与赶路型行程冲突", suggestion="改为轻松节奏并砍景点"))
    if "经济" in text and ("五星" in text or "海景" in text):
        contradictions.append("经济型预算与五星/海景住宿冲突")
        issues.append(QualityIssue(code="HOTEL_CONFLICT", severity=QualityStatus.WARN, field="hotel_level", message="酒店档次描述互相矛盾", suggestion="与客户确认星级和预算哪个优先"))
    if req.budget.amount and req.budget.amount <= 2500 and req.hotel_level == HotelLevel.FIVE_STAR:
        contradictions.append("人均预算过低无法支撑五星")
        issues.append(QualityIssue(code="BUDGET_VS_HOTEL", severity=QualityStatus.BLOCK, field="budget", message="预算与五星酒店不可同时满足", suggestion="提预算或降星级"))

    if any(i.severity == QualityStatus.BLOCK for i in issues):
        status = QualityStatus.BLOCK
    elif issues:
        status = QualityStatus.WARN
    else:
        status = QualityStatus.PASS
    return QualityGate(status=status, missing_fields=missing, contradictions=contradictions, issues=issues)


def itinerary_copy(title: str, match_mode: str, adjustments: list[str]) -> str:
    if match_mode == "owned_adjust":
        return f"在自有产品「{title}」上按客户约束做了本地化调整：" + "；".join(adjustments or ["保持原结构"])
    return f"自有线路库未命中足够相似产品，已按目的地约束定制生成《{title}》。"


def quote_copy(req: Requirements, per_person: float, service_level: str) -> tuple[str, list[str], list[str]]:
    dest = "、".join(req.destinations[:3]) or "本次行程"
    cover = (
        f"尊敬的客户，根据您提供的出行人数、天数与偏好，我们为{dest}配置了「{service_level}」。"
        f"报价按实际资源核算，人均约 {per_person:.0f} 元（含行程所列酒店、包车、导游、门票餐食，不含往返大交通，除非另行注明）。"
        "最终价格以确认版成本与库存为准。"
    )
    highlights = [
        "房间与车辆按实际人数配置，不拿购物店填利润",
        "自有协议价优先，外采价已单独标注",
        "老人/儿童相关项目默认可选，避免强制登山或超长车程",
    ]
    terms = [
        "报价有效期 7 天，旺季酒店与用车以确认库存为准。",
        "不含个人消费、行程外门票、因不可抗力产生的额外费用。",
        "AI 检索价仅供参考，须经计调复核后方可写入合同。",
        "退改规则：成团前 15 天免费改期一次（差价多退少补），之后按供应商条款。",
    ]
    return cover, highlights, terms


def audit_persona_comment(verdict: AuditVerdict, findings: list[AuditFinding]) -> str:
    voice = AUDITOR["catchphrases"][0]
    if verdict == AuditVerdict.PASS:
        return f"{voice} 这一单结构清楚，风险已写进须知，可以过。 — {AUDITOR['name']}"
    if verdict == AuditVerdict.CONDITIONAL:
        heads = "；".join(f.title for f in findings[:3])
        return f"{AUDITOR['catchphrases'][1]} 有条件通过：{heads}。补完再锁价。 — {AUDITOR['name']}"
    return f"{AUDITOR['catchphrases'][2]} 退回。先改行程和成本可信度，再谈对客报价。 — {AUDITOR['name']}"
