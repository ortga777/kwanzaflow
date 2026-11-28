from uuid import uuid4
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_create_and_list_product():
    sku = f"TEST-{uuid4().hex[:12]}"
    response = client.post("/api/v1/products", json={
        "name": "Arroz 5 kg",
        "sku": sku,
        "price": "4500.00",
        "stock_quantity": 12
    })
    assert response.status_code == 201
    assert response.json()["name"] == "Arroz 5 kg"
    listing = client.get("/api/v1/products")
    assert listing.status_code == 200
    assert any(item["sku"] == sku for item in listing.json())
