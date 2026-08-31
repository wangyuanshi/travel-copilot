from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_requirement_and_case_flow():
    intake = "上海一家四口，孩子6岁和9岁，云南大理丽江8天，不要购物店，四星，人均预算8000。"
    r = client.post("/v1/ai/requirement-analysis", json={"intake_text": intake})
    assert r.status_code == 200
    body = r.json()
    assert body["requirements"]["duration_days"] == 8
    assert "大理" in body["requirements"]["destinations"] or "云南" in body["requirements"]["destinations"]

    created = client.post("/v1/demo/cases", json={"intake_text": intake, "title": "测试单"}).json()
    cid = created["id"]
    step = client.post(f"/v1/demo/cases/{cid}/run/requirement_analysis")
    assert step.status_code == 200
    step2 = client.post(f"/v1/demo/cases/{cid}/run/itinerary_generate")
    assert step2.status_code == 200
    it = step2.json()["result"]["itinerary"]
    assert it["route_match"]["matched"] is True
    step3 = client.post(f"/v1/demo/cases/{cid}/run/cost_calculate")
    assert step3.status_code == 200
    assert step3.json()["result"]["cost_sheet"]["estimated_total"] > 0
