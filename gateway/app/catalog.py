"""Owned route library, price book, and auditor persona."""

from __future__ import annotations

ROUTES: list[dict] = [
    {
        "id": "yn-dali-lijiang-8d",
        "name": "云南大理·丽江·香格里拉双飞8日",
        "theme": "风光人文小包团",
        "destinations": ["云南", "大理", "丽江", "香格里拉"],
        "duration_days": 8,
        "nights": 7,
        "pace": "standard",
        "hotel_level": "four_star",
        "suitable": ["couple", "family", "photo"],
        "must_avoid_default": ["强制购物"],
        "highlights": ["洱海环湖", "玉龙雪山", "普达措", "独克宗古城"],
        "days": [
            {
                "day": 1,
                "title": "抵达昆明，高铁赴大理",
                "city": "大理",
                "cities": ["昆明", "大理"],
                "summary": "接机后乘高铁前往大理，入住洱海边，傍晚自由活动。",
                "activities": [
                    {"time_of_day": "afternoon", "title": "昆明长水接机", "description": "专车接机并协助乘坐高铁。"},
                    {"time_of_day": "evening", "title": "洱海漫步 / 人民路晚餐", "description": "轻松适应高原边缘气候。"},
                ],
                "stay": {"city": "大理", "hotel_name": "大理风花雪月海景酒店", "hotel_level": "four_star", "nights": 1},
                "driving_hours": 0.5,
                "shopping": False,
            },
            {
                "day": 2,
                "title": "大理古城 · 喜洲 · 双廊",
                "city": "大理",
                "cities": ["大理"],
                "summary": "慢游洱海北岸，喜洲白族民居与双廊风貌。",
                "activities": [
                    {"time_of_day": "morning", "title": "大理古城与洋人街", "attraction_id": "dali-old-town"},
                    {"time_of_day": "afternoon", "title": "喜洲古镇 + 双廊", "attraction_id": "xizhou-shuanglang"},
                ],
                "stay": {"city": "大理", "hotel_name": "大理风花雪月海景酒店", "hotel_level": "four_star", "nights": 1},
                "driving_hours": 3.0,
                "shopping": False,
            },
            {
                "day": 3,
                "title": "大理赴丽江，束河古镇",
                "city": "丽江",
                "cities": ["大理", "丽江"],
                "summary": "沿途经苍山视野路段，下午入住丽江，晚间束河。",
                "activities": [
                    {"time_of_day": "morning", "title": "大理赴丽江（包车）", "description": "车程约3.5小时。"},
                    {"time_of_day": "afternoon", "title": "束河古镇", "attraction_id": "shuhe"},
                ],
                "stay": {"city": "丽江", "hotel_name": "丽江悦榕庄附近四星精品", "hotel_level": "four_star", "nights": 1},
                "driving_hours": 3.5,
                "shopping": False,
            },
            {
                "day": 4,
                "title": "玉龙雪山 · 蓝月谷 · 甘海子",
                "city": "丽江",
                "cities": ["丽江"],
                "summary": "高山项目，预留吸氧与弹性退改。",
                "activities": [
                    {"time_of_day": "morning", "title": "玉龙雪山（大索道视体质）", "attraction_id": "yulong"},
                    {"time_of_day": "afternoon", "title": "蓝月谷", "attraction_id": "blue-moon"},
                ],
                "stay": {"city": "丽江", "hotel_name": "丽江悦榕庄附近四星精品", "hotel_level": "four_star", "nights": 1},
                "driving_hours": 2.0,
                "altitude_m": 3200,
                "shopping": False,
            },
            {
                "day": 5,
                "title": "丽江赴香格里拉，虎跳峡远观",
                "city": "香格里拉",
                "cities": ["丽江", "香格里拉"],
                "summary": "金沙江峡谷路段，傍晚抵达独克宗。",
                "activities": [
                    {"time_of_day": "morning", "title": "虎跳峡观景台", "attraction_id": "hutiao"},
                    {"time_of_day": "afternoon", "title": "独克宗古城转经", "attraction_id": "dukezong"},
                ],
                "stay": {"city": "香格里拉", "hotel_name": "香格里拉天堂湾酒店", "hotel_level": "four_star", "nights": 1},
                "driving_hours": 4.5,
                "altitude_m": 3200,
                "shopping": False,
            },
            {
                "day": 6,
                "title": "普达措国家公园",
                "city": "香格里拉",
                "cities": ["香格里拉"],
                "summary": "高原森林与湖泊，控制步行强度。",
                "activities": [
                    {"time_of_day": "all_day", "title": "普达措国家公园", "attraction_id": "pudacuo"},
                ],
                "stay": {"city": "香格里拉", "hotel_name": "香格里拉天堂湾酒店", "hotel_level": "four_star", "nights": 1},
                "driving_hours": 2.0,
                "altitude_m": 3500,
                "shopping": False,
            },
            {
                "day": 7,
                "title": "香格里拉返回丽江，自由活动",
                "city": "丽江",
                "cities": ["香格里拉", "丽江"],
                "summary": "下行适应，下午丽江古城自由购物（非强制）。",
                "activities": [
                    {"time_of_day": "morning", "title": "返丽江", "description": "可停纳帕海远观。"},
                    {"time_of_day": "afternoon", "title": "丽江古城自由活动", "attraction_id": "lijiang-old-town"},
                ],
                "stay": {"city": "丽江", "hotel_name": "丽江悦榕庄附近四星精品", "hotel_level": "four_star", "nights": 1},
                "driving_hours": 4.0,
                "shopping": False,
            },
            {
                "day": 8,
                "title": "丽江送机返回",
                "city": "丽江",
                "cities": ["丽江"],
                "summary": "按航班时间送机，行程结束。",
                "activities": [
                    {"time_of_day": "morning", "title": "酒店退房，专车送机"},
                ],
                "stay": None,
                "driving_hours": 1.0,
                "shopping": False,
            },
        ],
    },
    {
        "id": "yn-family-6d",
        "name": "云南昆明大理丽江亲子6日",
        "theme": "亲子休闲",
        "destinations": ["云南", "昆明", "大理", "丽江"],
        "duration_days": 6,
        "nights": 5,
        "pace": "relaxed",
        "hotel_level": "four_star",
        "suitable": ["family"],
        "highlights": ["滇池海埂大坝", "大理洱海亲子骑行", "丽江束河"],
        "days": [
            {"day": 1, "title": "抵达昆明，滇池", "city": "昆明", "cities": ["昆明"], "summary": "低海拔适应日。", "activities": [{"time_of_day": "afternoon", "title": "滇池海埂大坝"}], "stay": {"city": "昆明", "hotel_name": "昆明翠湖附近四星", "hotel_level": "four_star", "nights": 1}, "driving_hours": 1.0, "shopping": False},
            {"day": 2, "title": "昆明赴大理", "city": "大理", "cities": ["昆明", "大理"], "summary": "高铁移动日，下午洱海生态廊。", "activities": [{"time_of_day": "afternoon", "title": "洱海生态廊"}], "stay": {"city": "大理", "hotel_name": "大理风花雪月海景酒店", "hotel_level": "four_star", "nights": 1}, "driving_hours": 0.8, "shopping": False},
            {"day": 3, "title": "大理轻松环洱海", "city": "大理", "cities": ["大理"], "summary": "不安排索道与长途。", "activities": [{"time_of_day": "all_day", "title": "喜洲 + 才村码头"}], "stay": {"city": "大理", "hotel_name": "大理风花雪月海景酒店", "hotel_level": "four_star", "nights": 1}, "driving_hours": 2.5, "shopping": False},
            {"day": 4, "title": "大理赴丽江束河", "city": "丽江", "cities": ["大理", "丽江"], "summary": "下午束河，避开酒吧街。", "activities": [{"time_of_day": "afternoon", "title": "束河古镇", "attraction_id": "shuhe"}], "stay": {"city": "丽江", "hotel_name": "丽江束河四星亲子房", "hotel_level": "four_star", "nights": 1}, "driving_hours": 3.5, "shopping": False},
            {"day": 5, "title": "丽江白沙 / 玉水寨", "city": "丽江", "cities": ["丽江"], "summary": "不高海拔强制项目。", "activities": [{"time_of_day": "all_day", "title": "白沙古镇与玉水寨"}], "stay": {"city": "丽江", "hotel_name": "丽江束河四星亲子房", "hotel_level": "four_star", "nights": 1}, "driving_hours": 1.5, "shopping": False},
            {"day": 6, "title": "丽江送机", "city": "丽江", "cities": ["丽江"], "summary": "返程。", "activities": [{"time_of_day": "morning", "title": "送机"}], "stay": None, "driving_hours": 1.0, "shopping": False},
        ],
    },
    {
        "id": "xz-lhasa-nyingchi-7d",
        "name": "西藏拉萨林芝7日（含高原适应）",
        "theme": "高原深度",
        "destinations": ["西藏", "拉萨", "林芝"],
        "duration_days": 7,
        "nights": 6,
        "pace": "relaxed",
        "hotel_level": "four_star",
        "suitable": ["photo", "couple"],
        "highlights": ["布达拉宫", "八廓街", "巴松措", "林芝桃花季视季节"],
        "days": [
            {"day": 1, "title": "抵达拉萨，适应", "city": "拉萨", "cities": ["拉萨"], "summary": "禁剧烈运动，吸氧备用。", "activities": [{"time_of_day": "afternoon", "title": "布达拉宫广场远观"}], "stay": {"city": "拉萨", "hotel_name": "拉萨圣地天堂洲际", "hotel_level": "four_star", "nights": 1}, "driving_hours": 0.8, "altitude_m": 3650, "shopping": False},
            {"day": 2, "title": "布达拉宫 · 八廓街", "city": "拉萨", "cities": ["拉萨"], "summary": "预约门票，控制步行。", "activities": [{"time_of_day": "morning", "title": "布达拉宫", "attraction_id": "potala"}, {"time_of_day": "afternoon", "title": "大昭寺八廓街", "attraction_id": "jokhang"}], "stay": {"city": "拉萨", "hotel_name": "拉萨圣地天堂洲际", "hotel_level": "four_star", "nights": 1}, "driving_hours": 0.5, "altitude_m": 3650, "shopping": False},
            {"day": 3, "title": "拉萨赴林芝", "city": "林芝", "cities": ["拉萨", "林芝"], "summary": "沿雅鲁藏布，海拔先升后降。", "activities": [{"time_of_day": "all_day", "title": "米拉山口远观 + 抵达林芝"}], "stay": {"city": "林芝", "hotel_name": "林芝希尔顿", "hotel_level": "four_star", "nights": 1}, "driving_hours": 6.0, "altitude_m": 3000, "shopping": False},
            {"day": 4, "title": "巴松措", "city": "林芝", "cities": ["林芝"], "summary": "湖景轻松日。", "activities": [{"time_of_day": "all_day", "title": "巴松措", "attraction_id": "basongtso"}], "stay": {"city": "林芝", "hotel_name": "林芝希尔顿", "hotel_level": "four_star", "nights": 1}, "driving_hours": 3.5, "altitude_m": 3500, "shopping": False},
            {"day": 5, "title": "林芝镇周边", "city": "林芝", "cities": ["林芝"], "summary": "可选雅鲁藏布大峡谷观景。", "activities": [{"time_of_day": "all_day", "title": "雅鲁藏布观景"}], "stay": {"city": "林芝", "hotel_name": "林芝希尔顿", "hotel_level": "four_star", "nights": 1}, "driving_hours": 2.5, "altitude_m": 2900, "shopping": False},
            {"day": 6, "title": "返回拉萨", "city": "拉萨", "cities": ["林芝", "拉萨"], "summary": "移动日。", "activities": [{"time_of_day": "all_day", "title": "返拉萨"}], "stay": {"city": "拉萨", "hotel_name": "拉萨圣地天堂洲际", "hotel_level": "four_star", "nights": 1}, "driving_hours": 6.0, "altitude_m": 3650, "shopping": False},
            {"day": 7, "title": "拉萨送机", "city": "拉萨", "cities": ["拉萨"], "summary": "预留吸氧与延误缓冲。", "activities": [{"time_of_day": "morning", "title": "送机"}], "stay": None, "driving_hours": 0.8, "altitude_m": 3650, "shopping": False},
        ],
    },
    {
        "id": "hn-sanya-5d",
        "name": "海南三亚亲子度假5日",
        "theme": "海滨亲子",
        "destinations": ["海南", "三亚"],
        "duration_days": 5,
        "nights": 4,
        "pace": "relaxed",
        "hotel_level": "five_star",
        "suitable": ["family"],
        "highlights": ["亚龙湾海滩", "蜈支洲岛", "热带森林公园"],
        "days": [
            {"day": 1, "title": "抵达三亚，亚龙湾", "city": "三亚", "cities": ["三亚"], "summary": "入住即度假。", "activities": [{"time_of_day": "afternoon", "title": "亚龙湾海滩"}], "stay": {"city": "三亚", "hotel_name": "三亚亚龙湾瑞吉", "hotel_level": "five_star", "nights": 1}, "driving_hours": 0.8, "shopping": False},
            {"day": 2, "title": "蜈支洲岛", "city": "三亚", "cities": ["三亚"], "summary": "海岛日，注意防晒与儿童救生。", "activities": [{"time_of_day": "all_day", "title": "蜈支洲岛", "attraction_id": "wuzhizhou"}], "stay": {"city": "三亚", "hotel_name": "三亚亚龙湾瑞吉", "hotel_level": "five_star", "nights": 1}, "driving_hours": 1.5, "shopping": False},
            {"day": 3, "title": "雨林与不夜城可选", "city": "三亚", "cities": ["三亚"], "summary": "半天项目+酒店泳池。", "activities": [{"time_of_day": "morning", "title": "热带森林公园"}], "stay": {"city": "三亚", "hotel_name": "三亚亚龙湾瑞吉", "hotel_level": "five_star", "nights": 1}, "driving_hours": 2.0, "shopping": False},
            {"day": 4, "title": "酒店度假日", "city": "三亚", "cities": ["三亚"], "summary": "完全放松，无强制景点。", "activities": [{"time_of_day": "all_day", "title": "酒店度假"}], "stay": {"city": "三亚", "hotel_name": "三亚亚龙湾瑞吉", "hotel_level": "five_star", "nights": 1}, "driving_hours": 0.2, "shopping": False},
            {"day": 5, "title": "送机", "city": "三亚", "cities": ["三亚"], "summary": "返程。", "activities": [{"time_of_day": "morning", "title": "送机"}], "stay": None, "driving_hours": 0.8, "shopping": False},
        ],
    },
    {
        "id": "sc-jiuzhai-5d",
        "name": "四川九寨沟黄龙5日",
        "theme": "世界自然遗产",
        "destinations": ["四川", "成都", "九寨沟", "黄龙"],
        "duration_days": 5,
        "nights": 4,
        "pace": "standard",
        "hotel_level": "four_star",
        "suitable": ["photo", "family"],
        "highlights": ["九寨沟", "黄龙"],
        "days": [
            {"day": 1, "title": "成都集合，赴川主寺", "city": "川主寺", "cities": ["成都", "川主寺"], "summary": "长途车，傍晚适应。", "activities": [{"time_of_day": "all_day", "title": "成都赴川主寺"}], "stay": {"city": "川主寺", "hotel_name": "川主寺四星", "hotel_level": "four_star", "nights": 1}, "driving_hours": 7.0, "altitude_m": 2900, "shopping": False},
            {"day": 2, "title": "黄龙景区", "city": "川主寺", "cities": ["黄龙"], "summary": "高原栈道，老人小孩需评估。", "activities": [{"time_of_day": "all_day", "title": "黄龙", "attraction_id": "huanglong"}], "stay": {"city": "川主寺", "hotel_name": "川主寺四星", "hotel_level": "four_star", "nights": 1}, "driving_hours": 2.5, "altitude_m": 3500, "shopping": False},
            {"day": 3, "title": "九寨沟全日", "city": "九寨沟", "cities": ["九寨沟"], "summary": "景区内观光车。", "activities": [{"time_of_day": "all_day", "title": "九寨沟", "attraction_id": "jiuzhai"}], "stay": {"city": "九寨沟", "hotel_name": "九寨沟口四星", "hotel_level": "four_star", "nights": 1}, "driving_hours": 2.0, "altitude_m": 2500, "shopping": False},
            {"day": 4, "title": "九寨沟二日或返程缓冲", "city": "茂县", "cities": ["九寨沟", "茂县"], "summary": "下行适应。", "activities": [{"time_of_day": "all_day", "title": "返程至茂县/成都方向"}], "stay": {"city": "成都", "hotel_name": "成都春熙路四星", "hotel_level": "four_star", "nights": 1}, "driving_hours": 8.0, "shopping": False},
            {"day": 5, "title": "成都送机", "city": "成都", "cities": ["成都"], "summary": "可加宽窄巷子视航班。", "activities": [{"time_of_day": "morning", "title": "送机"}], "stay": None, "driving_hours": 0.8, "shopping": False},
        ],
    },
]


HOTELS: list[dict] = [
    {"id": "htl-dali-fenghua", "name": "大理风花雪月海景酒店", "city": "大理", "level": "four_star", "room_cost": 680, "breakfast": True},
    {"id": "htl-dali-5", "name": "大理希尔顿逸林", "city": "大理", "level": "five_star", "room_cost": 980, "breakfast": True},
    {"id": "htl-lj-boutique", "name": "丽江束河四星亲子房", "city": "丽江", "level": "four_star", "room_cost": 720, "breakfast": True},
    {"id": "htl-lj-5", "name": "丽江金茂君悦", "city": "丽江", "level": "five_star", "room_cost": 1280, "breakfast": True},
    {"id": "htl-xqgl-4", "name": "香格里拉天堂湾酒店", "city": "香格里拉", "level": "four_star", "room_cost": 760, "breakfast": True},
    {"id": "htl-km-4", "name": "昆明翠湖附近四星", "city": "昆明", "level": "four_star", "room_cost": 520, "breakfast": True},
    {"id": "htl-lhasa-4", "name": "拉萨圣地天堂洲际", "city": "拉萨", "level": "four_star", "room_cost": 890, "breakfast": True},
    {"id": "htl-nyingchi-4", "name": "林芝希尔顿", "city": "林芝", "level": "four_star", "room_cost": 1100, "breakfast": True},
    {"id": "htl-sanya-5", "name": "三亚亚龙湾瑞吉", "city": "三亚", "level": "five_star", "room_cost": 1880, "breakfast": True},
    {"id": "htl-cd-4", "name": "成都春熙路四星", "city": "成都", "level": "four_star", "room_cost": 560, "breakfast": True},
    {"id": "htl-jiuzhai-4", "name": "九寨沟口四星", "city": "九寨沟", "level": "four_star", "room_cost": 780, "breakfast": True},
    {"id": "htl-chuanzhu-4", "name": "川主寺四星", "city": "川主寺", "level": "four_star", "room_cost": 480, "breakfast": True},
]

VEHICLES: list[dict] = [
    {"id": "van-7", "name": "7座商务（别克GL8级）", "seats": 6, "day_cost": 850, "overtime_hour": 80},
    {"id": "van-9", "name": "9-14座中巴", "seats": 12, "day_cost": 1200, "overtime_hour": 100},
    {"id": "bus-17", "name": "17-23座旅游车", "seats": 20, "day_cost": 1600, "overtime_hour": 120},
    {"id": "car-5", "name": "5座舒适轿车", "seats": 4, "day_cost": 650, "overtime_hour": 70},
]

GUIDES: list[dict] = [
    {"id": "guide-yn", "name": "云南全程中文导游", "region": "云南", "day_cost": 680},
    {"id": "guide-xz", "name": "西藏持证导游（含氧气协助）", "region": "西藏", "day_cost": 900},
    {"id": "guide-hn", "name": "海南司兼导", "region": "海南", "day_cost": 500},
    {"id": "guide-sc", "name": "四川九寨线导游", "region": "四川", "day_cost": 650},
]

TICKETS: list[dict] = [
    {"id": "yulong", "name": "玉龙雪山（门票+大索道参考）", "city": "丽江", "adult": 445, "child": 220},
    {"id": "blue-moon", "name": "蓝月谷", "city": "丽江", "adult": 0, "child": 0, "note": "常与雪山套票"},
    {"id": "pudacuo", "name": "普达措国家公园", "city": "香格里拉", "adult": 258, "child": 130},
    {"id": "hutiao", "name": "虎跳峡观景", "city": "香格里拉", "adult": 65, "child": 30},
    {"id": "dali-old-town", "name": "大理古城维护费", "city": "大理", "adult": 0, "child": 0},
    {"id": "xizhou-shuanglang", "name": "喜洲 / 双廊（无门票）", "city": "大理", "adult": 0, "child": 0},
    {"id": "dukezong", "name": "独克宗古城", "city": "香格里拉", "adult": 0, "child": 0},
    {"id": "lijiang-old-town", "name": "丽江古城", "city": "丽江", "adult": 0, "child": 0},
    {"id": "shuhe", "name": "束河古镇", "city": "丽江", "adult": 0, "child": 0},
    {"id": "potala", "name": "布达拉宫", "city": "拉萨", "adult": 200, "child": 100},
    {"id": "jokhang", "name": "大昭寺", "city": "拉萨", "adult": 85, "child": 40},
    {"id": "basongtso", "name": "巴松措", "city": "林芝", "adult": 120, "child": 60},
    {"id": "wuzhizhou", "name": "蜈支洲岛", "city": "三亚", "adult": 168, "child": 84},
    {"id": "jiuzhai", "name": "九寨沟", "city": "九寨沟", "adult": 190, "child": 95},
    {"id": "huanglong", "name": "黄龙", "city": "黄龙", "adult": 190, "child": 95},
]

MEALS = {"adult_lunch": 80, "child_lunch": 50, "adult_dinner": 100, "child_dinner": 60}

# External / AI-searchable prices (not in owned book). Demo search index.
WEB_PRICES: list[dict] = [
    {"query": "茶卡盐湖门票", "name": "茶卡盐湖门票", "unit_cost": 70, "unit": "人", "note": "网络参考价，不含小火车"},
    {"query": "青海湖二郎剑", "name": "青海湖二郎剑景区", "unit_cost": 100, "unit": "人", "note": "淡旺季浮动大"},
    {"query": "西宁四星酒店", "name": "西宁城西四星酒店", "unit_cost": 480, "unit": "间夜", "note": "携程近7日均价"},
    {"query": "德令哈酒店", "name": "德令哈商务酒店", "unit_cost": 320, "unit": "间夜", "note": "可选项少"},
    {"query": "青海包车7座", "name": "青海环线7座包车", "unit_cost": 980, "unit": "天", "note": "含油费过路费另计"},
    {"query": "青海导游", "name": "青海中文导游", "unit_cost": 600, "unit": "天", "note": "旺季上浮"},
]

DEFAULT_MARGINS = {
    "hotel": 0.22,
    "vehicle": 0.22,
    "guide": 0.22,
    "ticket": 0.25,
    "meal": 0.22,
    "other": 0.22,
}

AUDITOR = {
    "id": "auditor-chen-zhengheng",
    "name": "陈正衡",
    "title": "资深审核经理 / 前计调主管",
    "years": 15,
    "personality": [
        "严谨，先风险后利润",
        "对老人、儿童、高原、长途车程极度敏感",
        "厌恶强制购物和不可兑现的话术",
        "外部采购价必须人工复核，AI搜索价不得直接作为签约成本",
        "毛利率低于公司底线一律退回",
    ],
    "catchphrases": [
        "先把风险写清楚再谈利润。",
        "自有价一定用自有价，网上抄来的数字不能进合同。",
        "行程不是景点堆砌，是客人身体和预期能走完的路径。",
        "报价封面再漂亮，缺一口价和退改规则就是不合格。",
    ],
    "rules": {
        "min_gross_margin": 0.18,
        "max_driving_hours_relaxed": 4.5,
        "max_driving_hours_standard": 6.0,
        "require_owned_price_ratio": 0.6,
        "forbid_unverified_ai_price_in_contract": True,
        "altitude_with_seniors_or_kids_need_buffer": True,
        "no_shopping_if_customer_refused": True,
    },
    "few_shots": [
        {
            "case": "云南8日亲子，含玉龙大索道，孩子6岁，无缓冲日",
            "verdict": "conditional",
            "comment": "雪山项目改为可选，并写明拒登无退差规则。儿童高反预案写进风险单。",
        },
        {
            "case": "西藏7日，含两名65岁老人，行程D1即布达拉宫",
            "verdict": "reject",
            "comment": "进藏首日必须适应，不能排室内爬升项目。退回计调改D1。",
        },
        {
            "case": "成本单中包车价全部来自网页搜索，毛利22%",
            "verdict": "conditional",
            "comment": "利润够但成本不可信。外部价全部标黄，采购确认前不得对客锁价。",
        },
        {
            "case": "海南5日五星亲子，自有酒店价齐全，毛利19%，无购物",
            "verdict": "pass",
            "comment": "结构清楚，风险在防晒与水上项目，已在须知里。过。",
        },
    ],
}

PRESETS = [
    {
        "id": "yunnan-family",
        "title": "上海家庭 · 云南8日（命中自有线路）",
        "intake": "我们是上海的一家四口，两个大人，孩子6岁和9岁。想在7月暑假去云南玩8天，希望大理、丽江，如果时间允许也可以去香格里拉。不要太赶，不要购物店，住四星左右，最好有亲子友好酒店。人均预算大概8000元（不含大交通）。爸爸有轻度高血压，爬山不能太猛。希望行程确定后给我们一份可以转发的行程说明。",
    },
    {
        "id": "qinghai-custom",
        "title": "杭州情侣 · 青海茶卡环线（无自有线路，走定制）",
        "intake": "杭州两人，打算9月去青海，想看茶卡盐湖和青海湖，大概6天5晚，摄影为主，住宿干净就行不一定五星。我们没有固定线路，希望你们按风景和光线帮我们排。包车可以，不要进店。预算灵活。",
    },
    {
        "id": "contradiction",
        "title": "需求矛盾样例 · 触发质量门",
        "intake": "3位65岁以上老人，想3天玩遍拉萨和林芝，住经济型但要五星海景，必须含布达拉宫和巴松措，预算人均2000，要轻松不赶路。",
    },
]


def find_route(route_id: str) -> dict | None:
    return next((r for r in ROUTES if r["id"] == route_id), None)


def find_hotel(city: str, level: str) -> dict | None:
    exact = next((h for h in HOTELS if h["city"] == city and h["level"] == level), None)
    if exact:
        return exact
    return next((h for h in HOTELS if h["city"] == city), None)


def find_ticket(attraction_id: str | None) -> dict | None:
    if not attraction_id:
        return None
    return next((t for t in TICKETS if t["id"] == attraction_id), None)


def region_of(destinations: list[str]) -> str:
    blob = "".join(destinations)
    for key, region in (
        ("西藏", "西藏"),
        ("拉萨", "西藏"),
        ("林芝", "西藏"),
        ("海南", "海南"),
        ("三亚", "海南"),
        ("四川", "四川"),
        ("九寨", "四川"),
        ("云南", "云南"),
        ("大理", "云南"),
        ("丽江", "云南"),
        ("青海", "青海"),
    ):
        if key in blob:
            return region
    return "云南"
