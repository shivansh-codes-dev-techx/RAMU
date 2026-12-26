from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_marketplace_lists_all_items():
    body = client.get("/api/v1/marketplace").json()
    assert body["items"] and body["categories"]
    assert all(i["category"] in body["categories"] for i in body["items"])


def test_marketplace_filters_by_category():
    items = client.get("/api/v1/marketplace", params={"category": "soil"}).json()["items"]
    assert items and all(i["category"] == "soil" for i in items)


def test_marketplace_never_marks_unchecked_contacts_verified():
    items = client.get("/api/v1/marketplace").json()["items"]
    assert all("url_verified" in i and "contact_verified" in i for i in items)
    assert not any(i["contact_verified"] for i in items)
