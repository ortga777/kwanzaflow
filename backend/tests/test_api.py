from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app


@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.state.testing_session_local = TestingSessionLocal

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    del app.state.testing_session_local
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def register_user(client, email=None):
    email = email or f"{uuid4().hex}@example.com"

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "KwanzaFlow-Test-2026!",
            "full_name": "Utilizador de Teste",
        },
    )

    assert response.status_code == 201, response.text
    return email


def login_user(client, email):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "KwanzaFlow-Test-2026!",
        },
    )

    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_organization(client, headers, name="Empresa de Teste"):
    suffix = uuid4().hex[:10]

    response = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={
            "name": name,
            "slug": f"empresa-{suffix}",
        },
    )

    assert response.status_code == 201, response.text
    return response.json()


def create_product(
    client,
    headers,
    organization_id,
    stock_quantity=0,
):
    response = client.post(
        f"/api/v1/organizations/{organization_id}/products",
        headers=headers,
        json={
            "name": "Arroz 5 kg",
            "price": "4500.00",
            "stock_quantity": stock_quantity,
        },
    )

    assert response.status_code == 201, response.text
    return response.json()


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_and_login(client):
    email = register_user(client)
    headers = login_user(client, email)

    assert headers["Authorization"].startswith("Bearer ")


def test_user_can_belong_to_multiple_organizations(client):
    email = register_user(client)
    headers = login_user(client, email)

    first = create_organization(client, headers, "Empresa Um")
    second = create_organization(client, headers, "Empresa Dois")

    response = client.get("/api/v1/organizations", headers=headers)

    assert response.status_code == 200
    organization_ids = {item["id"] for item in response.json()}

    assert first["id"] in organization_ids
    assert second["id"] in organization_ids


def test_unauthenticated_user_cannot_access_products(client):
    response = client.get(
        "/api/v1/organizations/1/products"
    )

    assert response.status_code == 401


def test_user_cannot_access_another_organization(client):
    email_a = register_user(client)
    headers_a = login_user(client, email_a)
    organization_a = create_organization(client, headers_a, "Empresa A")

    email_b = register_user(client)
    headers_b = login_user(client, email_b)
    organization_b = create_organization(client, headers_b, "Empresa B")

    response = client.get(
        f"/api/v1/organizations/{organization_b['id']}/products",
        headers=headers_a,
    )

    assert response.status_code == 403


def test_products_are_isolated_between_organizations(client):
    email_a = register_user(client)
    headers_a = login_user(client, email_a)
    organization_a = create_organization(client, headers_a, "Empresa A")

    email_b = register_user(client)
    headers_b = login_user(client, email_b)
    organization_b = create_organization(client, headers_b, "Empresa B")

    product_a = create_product(
        client, headers_a, organization_a["id"]
    )
    product_b = create_product(
        client, headers_b, organization_b["id"]
    )

    listing_a = client.get(
        f"/api/v1/organizations/{organization_a['id']}/products",
        headers=headers_a,
    )
    listing_b = client.get(
        f"/api/v1/organizations/{organization_b['id']}/products",
        headers=headers_b,
    )

    assert listing_a.status_code == 200
    assert listing_b.status_code == 200

    assert [item["id"] for item in listing_a.json()] == [product_a["id"]]
    assert [item["id"] for item in listing_b.json()] == [product_b["id"]]


def test_product_sku_is_generated_unique_and_stable(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    first = create_product(client, headers, organization["id"])
    second = create_product(client, headers, organization["id"])

    first_sku = first["sku"]

    assert first_sku.startswith("KF-")
    assert len(first_sku) == 35
    assert all(char in "0123456789ABCDEF" for char in first_sku[3:])
    assert first_sku != second["sku"]

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/products/{first['id']}",
        headers=headers,
        json={"name": "Produto Atualizado"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["sku"] == first_sku


def test_product_creation_rejects_manual_sku(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    response = client.post(
        f"/api/v1/organizations/{organization['id']}/products",
        headers=headers,
        json={
            "name": "Produto de Teste",
            "price": "1500.00",
            "stock_quantity": 10,
            "sku": "SKU-MANUAL",
        },
    )

    assert response.status_code == 422


def test_user_cannot_delete_product_from_another_organization(client):
    email_a = register_user(client)
    headers_a = login_user(client, email_a)
    organization_a = create_organization(client, headers_a, "Empresa A")

    email_b = register_user(client)
    headers_b = login_user(client, email_b)
    organization_b = create_organization(client, headers_b, "Empresa B")

    product_a = create_product(client, headers_a, organization_a["id"])

    response = client.delete(
        f"/api/v1/organizations/{organization_b['id']}/products/{product_a['id']}",
        headers=headers_b,
    )

    assert response.status_code == 404


def test_legacy_global_products_endpoint_is_not_exposed(client):
    response = client.get("/api/v1/products")

    assert response.status_code == 404




def add_membership(client, email, organization_id, role):
    from sqlalchemy import select
    from app.models import User, Membership

    SessionFactory = client.app.state.testing_session_local

    with SessionFactory() as db:
        user = db.scalar(
            select(User).where(User.email == email)
        )
        assert user is not None, f"Utilizador não encontrado: {email}"

        membership = db.scalar(
            select(Membership).where(
                Membership.user_id == user.id,
                Membership.organization_id == organization_id,
            )
        )

        if membership is None:
            membership = Membership(
                user_id=user.id,
                organization_id=organization_id,
                role=role,
                is_active=True,
            )
            db.add(membership)
        else:
            membership.role = role
            membership.is_active = True

        db.commit()



@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        ("owner", 201),
        ("admin", 201),
        ("manager", 201),
        ("employee", 201),
        ("accountant", 403),
    ],
)
def test_product_creation_permissions(client, role, expected_status):
    owner_email = register_user(client)
    owner_headers = login_user(client, owner_email)
    organization = create_organization(
        client, owner_headers, "Empresa Permissões"
    )

    if role == "owner":
        headers = owner_headers
    else:
        member_email = register_user(client)
        headers = login_user(client, member_email)
        add_membership(
            client, member_email, organization["id"], role
        )

    response = client.post(
        f"/api/v1/organizations/{organization['id']}/products",
        headers=headers,
        json={
            "name": "Produto de Teste",
            "price": 1500,
            "stock_quantity": 10,
        },
    )

    assert response.status_code == expected_status, response.text


@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        ("owner", 204),
        ("admin", 204),
        ("manager", 204),
        ("employee", 403),
        ("accountant", 403),
    ],
)
def test_product_deletion_permissions(client, role, expected_status):
    owner_email = register_user(client)
    owner_headers = login_user(client, owner_email)
    organization = create_organization(
        client, owner_headers, "Empresa Eliminação"
    )

    product = create_product(
        client, owner_headers, organization["id"]
    )

    if role == "owner":
        headers = owner_headers
    else:
        member_email = register_user(client)
        headers = login_user(client, member_email)
        add_membership(
            client, member_email, organization["id"], role
        )

    response = client.delete(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}",
        headers=headers,
    )

    assert response.status_code == expected_status, response.text


def test_inactive_user_cannot_access_api(client):
    from sqlalchemy import select
    from app.models import User

    email = register_user(client)
    headers = login_user(client, email)
    SessionFactory = client.app.state.testing_session_local

    with SessionFactory() as db:
        user = db.scalar(select(User).where(User.email == email))
        user.is_active = False
        db.commit()

    response = client.get("/api/v1/organizations", headers=headers)
    assert response.status_code == 401


def test_inactive_membership_cannot_access_organization(client):
    from sqlalchemy import select
    from app.models import User, Membership

    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(
        client, headers, "Empresa Membership Inactiva"
    )
    SessionFactory = client.app.state.testing_session_local

    with SessionFactory() as db:
        user = db.scalar(select(User).where(User.email == email))
        membership = db.scalar(
            select(Membership).where(
                Membership.user_id == user.id,
                Membership.organization_id == organization["id"],
            )
        )
        membership.is_active = False
        db.commit()

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/products",
        headers=headers,
    )
    assert response.status_code == 403


def test_inactive_organization_cannot_be_accessed(client):
    from sqlalchemy import select
    from app.models import Organization

    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(
        client, headers, "Empresa Inactiva"
    )
    SessionFactory = client.app.state.testing_session_local

    with SessionFactory() as db:
        company = db.scalar(
            select(Organization).where(
                Organization.id == organization["id"]
            )
        )
        company.is_active = False
        db.commit()

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/products",
        headers=headers,
    )
    assert response.status_code == 403


def test_initial_stock_creates_opening_movement(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    product = create_product(
        client,
        headers,
        organization["id"],
        stock_quantity=12,
    )

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}/stock-movements",
        headers=headers,
    )

    assert response.status_code == 200, response.text
    movements = response.json()

    assert len(movements) == 1
    assert movements[0]["movement_type"] == "opening"
    assert movements[0]["quantity"] == 12
    assert movements[0]["stock_before"] == 0
    assert movements[0]["stock_after"] == 12
    from sqlalchemy import select
    from app.models import User

    SessionFactory = client.app.state.testing_session_local
    with SessionFactory() as db:
        user = db.scalar(select(User).where(User.email == email))

    assert user is not None
    assert movements[0]["user_id"] == user.id


def test_stock_entry_and_exit_update_balance(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    product = create_product(
        client,
        headers,
        organization["id"],
        stock_quantity=10,
    )

    movement_url = (
        f"/api/v1/organizations/{organization['id']}"
        f"/products/{product['id']}/stock-movements"
    )

    entry = client.post(
        movement_url,
        headers=headers,
        json={
            "movement_type": "entry",
            "quantity": 5,
            "notes": "Reposição de stock",
        },
    )

    assert entry.status_code == 201, entry.text
    assert entry.json()["stock_before"] == 10
    assert entry.json()["stock_after"] == 15

    exit_response = client.post(
        movement_url,
        headers=headers,
        json={
            "movement_type": "exit",
            "quantity": 3,
            "notes": "Venda",
        },
    )

    assert exit_response.status_code == 201, exit_response.text
    assert exit_response.json()["stock_before"] == 15
    assert exit_response.json()["stock_after"] == 12

    products = client.get(
        f"/api/v1/organizations/{organization['id']}/products",
        headers=headers,
    )

    assert products.status_code == 200
    saved_product = next(
        item for item in products.json()
        if item["id"] == product["id"]
    )
    assert saved_product["stock_quantity"] == 12

    history = client.get(movement_url, headers=headers)

    assert history.status_code == 200
    movements = history.json()

    assert len(movements) == 3
    assert {item["movement_type"] for item in movements} == {
        "opening", "entry", "exit"
    }


def test_stock_exit_cannot_make_balance_negative(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    product = create_product(
        client,
        headers,
        organization["id"],
        stock_quantity=10,
    )

    movement_url = (
        f"/api/v1/organizations/{organization['id']}"
        f"/products/{product['id']}/stock-movements"
    )

    response = client.post(
        movement_url,
        headers=headers,
        json={
            "movement_type": "exit",
            "quantity": 11,
        },
    )

    assert response.status_code == 409

    products = client.get(
        f"/api/v1/organizations/{organization['id']}/products",
        headers=headers,
    )

    saved_product = products.json()[0]
    assert saved_product["stock_quantity"] == 10

    history = client.get(movement_url, headers=headers)

    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["movement_type"] == "opening"


@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        ("owner", 201),
        ("admin", 201),
        ("manager", 201),
        ("employee", 201),
        ("accountant", 403),
    ],
)
def test_stock_movement_permissions(client, role, expected_status):
    owner_email = register_user(client)
    owner_headers = login_user(client, owner_email)
    organization = create_organization(client, owner_headers)

    product = create_product(
        client,
        owner_headers,
        organization["id"],
        stock_quantity=10,
    )

    if role == "owner":
        headers = owner_headers
    else:
        member_email = register_user(client)
        headers = login_user(client, member_email)
        add_membership(
            client, member_email, organization["id"], role
        )

    movement_url = (
        f"/api/v1/organizations/{organization['id']}"
        f"/products/{product['id']}/stock-movements"
    )

    response = client.post(
        movement_url,
        headers=headers,
        json={
            "movement_type": "entry",
            "quantity": 2,
        },
    )

    assert response.status_code == expected_status, response.text

    history = client.get(movement_url, headers=headers)
    assert history.status_code == 200

    if role == "accountant":
        assert len(history.json()) == 1
    else:
        assert len(history.json()) == 2


def test_stock_movements_are_isolated_between_organizations(client):
    email_a = register_user(client)
    headers_a = login_user(client, email_a)
    organization_a = create_organization(client, headers_a, "Empresa Stock A")

    email_b = register_user(client)
    headers_b = login_user(client, email_b)
    organization_b = create_organization(client, headers_b, "Empresa Stock B")

    product_a = create_product(
        client, headers_a, organization_a["id"], stock_quantity=10
    )

    movement_url_b = (
        f"/api/v1/organizations/{organization_b['id']}"
        f"/products/{product_a['id']}/stock-movements"
    )

    history = client.get(movement_url_b, headers=headers_b)
    assert history.status_code == 404

    movement = client.post(
        movement_url_b,
        headers=headers_b,
        json={
            "movement_type": "entry",
            "quantity": 5,
        },
    )
    assert movement.status_code == 404

    products = client.get(
        f"/api/v1/organizations/{organization_a['id']}/products",
        headers=headers_a,
    )

    assert products.status_code == 200
    assert products.json()[0]["stock_quantity"] == 10


def test_product_with_stock_history_cannot_be_deleted(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    product = create_product(
        client,
        headers,
        organization["id"],
        stock_quantity=10,
    )

    response = client.delete(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}",
        headers=headers,
    )

    assert response.status_code == 409

    products = client.get(
        f"/api/v1/organizations/{organization['id']}/products",
        headers=headers,
    )

    assert products.status_code == 200
    assert len(products.json()) == 1
    assert products.json()[0]["id"] == product["id"]


def create_business_party(client, headers, organization_id, party_type="customers", **overrides):
    payload = {
        "name": "Comercial Luanda",
        "nif": f"541{uuid4().hex[:9]}",
        "phone": "+244923000000",
        "email": f"{uuid4().hex}@example.com",
        "address": "Luanda",
        "contact_person": "Responsável Comercial",
    }
    payload.update(overrides)

    response = client.post(
        f"/api/v1/organizations/{organization_id}/{party_type}",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.parametrize("party_type", ["customers", "suppliers"])
def test_business_party_creation_and_listing(client, party_type):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    party = create_business_party(
        client, headers, organization["id"], party_type
    )

    response = client.get(
        f"/api/v1/organizations/{organization['id']}/{party_type}",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == party["id"]
    assert response.json()[0]["organization_id"] == organization["id"]


@pytest.mark.parametrize("party_type", ["customers", "suppliers"])
def test_business_party_search_and_active_filter(client, party_type):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    party = create_business_party(
        client,
        headers,
        organization["id"],
        party_type,
        name="Fornecedor Especial",
    )

    search_response = client.get(
        f"/api/v1/organizations/{organization['id']}/{party_type}",
        params={"search": "Especial"},
        headers=headers,
    )
    assert search_response.status_code == 200
    assert [item["id"] for item in search_response.json()] == [party["id"]]

    inactive_response = client.get(
        f"/api/v1/organizations/{organization['id']}/{party_type}",
        params={"is_active": "false"},
        headers=headers,
    )
    assert inactive_response.status_code == 200
    assert inactive_response.json() == []


@pytest.mark.parametrize("party_type", ["customers", "suppliers"])
@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        ("owner", 201),
        ("admin", 201),
        ("manager", 201),
        ("employee", 403),
        ("accountant", 403),
    ],
)
def test_business_party_creation_permissions(
    client, party_type, role, expected_status
):
    owner_email = register_user(client)
    owner_headers = login_user(client, owner_email)
    organization = create_organization(client, owner_headers)

    if role == "owner":
        headers = owner_headers
    else:
        member_email = register_user(client)
        headers = login_user(client, member_email)
        add_membership(client, member_email, organization["id"], role)

    response = client.post(
        f"/api/v1/organizations/{organization['id']}/{party_type}",
        headers=headers,
        json={"name": "Registo de Teste"},
    )

    assert response.status_code == expected_status, response.text


@pytest.mark.parametrize("party_type", ["customers", "suppliers"])
def test_duplicate_business_party_nif_is_rejected(client, party_type):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    create_business_party(
        client,
        headers,
        organization["id"],
        party_type,
        nif="500123456",
    )

    response = client.post(
        f"/api/v1/organizations/{organization['id']}/{party_type}",
        headers=headers,
        json={
            "name": "Outro Registo",
            "nif": "500123456",
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize("party_type", ["customers", "suppliers"])
def test_business_party_can_be_updated_and_deactivated(client, party_type):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    party = create_business_party(
        client, headers, organization["id"], party_type
    )

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/{party_type}/{party['id']}",
        headers=headers,
        json={
            "name": "Nome Atualizado",
            "is_active": False,
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["name"] == "Nome Atualizado"
    assert response.json()["is_active"] is False


@pytest.mark.parametrize("party_type", ["customers", "suppliers"])
def test_business_party_cannot_be_updated_from_another_organization(
    client, party_type
):
    email_a = register_user(client)
    headers_a = login_user(client, email_a)
    organization_a = create_organization(client, headers_a, "Empresa A")

    email_b = register_user(client)
    headers_b = login_user(client, email_b)
    organization_b = create_organization(client, headers_b, "Empresa B")

    party = create_business_party(
        client, headers_a, organization_a["id"], party_type
    )

    response = client.patch(
        f"/api/v1/organizations/{organization_b['id']}/{party_type}/{party['id']}",
        headers=headers_b,
        json={"name": "Tentativa de Alteração"},
    )

    assert response.status_code == 404


@pytest.mark.parametrize("party_type", ["customers", "suppliers"])
def test_business_party_empty_update_is_rejected(client, party_type):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    party = create_business_party(
        client, headers, organization["id"], party_type
    )

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/{party_type}/{party['id']}",
        headers=headers,
        json={},
    )

    assert response.status_code == 400


def test_business_party_listing_requires_authentication(client):
    response = client.get("/api/v1/organizations/1/customers")
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        ("owner", 200),
        ("admin", 200),
        ("manager", 200),
        ("employee", 403),
        ("accountant", 403),
    ],
)
def test_product_update_permissions(client, role, expected_status):
    owner_email = register_user(client)
    owner_headers = login_user(client, owner_email)
    organization = create_organization(client, owner_headers)

    product = create_product(client, owner_headers, organization["id"])

    if role == "owner":
        headers = owner_headers
    else:
        member_email = register_user(client)
        headers = login_user(client, member_email)
        add_membership(client, member_email, organization["id"], role)

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}",
        headers=headers,
        json={"name": "Arroz Atualizado", "price": "5000.00"},
    )

    assert response.status_code == expected_status, response.text

    if expected_status == 200:
        assert response.json()["name"] == "Arroz Atualizado"
        assert response.json()["price"] == "5000.00"


def test_product_cannot_be_updated_from_another_organization(client):
    email_a = register_user(client)
    headers_a = login_user(client, email_a)
    organization_a = create_organization(client, headers_a, "Empresa A")

    email_b = register_user(client)
    headers_b = login_user(client, email_b)
    organization_b = create_organization(client, headers_b, "Empresa B")

    product = create_product(client, headers_a, organization_a["id"])

    response = client.patch(
        f"/api/v1/organizations/{organization_b['id']}/products/{product['id']}",
        headers=headers_b,
        json={"name": "Tentativa de Alteração"},
    )

    assert response.status_code == 404


def test_product_update_rejects_manual_sku(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    product = create_product(client, headers, organization["id"])

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}",
        headers=headers,
        json={"name": "Produto actualizado", "sku": "SKU-MANUAL"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"name": None},
        {"price": None},
    ],
)
def test_product_update_rejects_null_values(client, payload):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)
    product = create_product(client, headers, organization["id"])

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}",
        headers=headers,
        json=payload,
    )

    assert response.status_code == 422


def test_product_empty_update_is_rejected(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)
    product = create_product(client, headers, organization["id"])

    response = client.patch(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}",
        headers=headers,
        json={},
    )

    assert response.status_code == 400


def test_product_update_does_not_change_stock_or_movement_history(client):
    email = register_user(client)
    headers = login_user(client, email)
    organization = create_organization(client, headers)

    product = create_product(
        client,
        headers,
        organization["id"],
        stock_quantity=12,
    )

    update_response = client.patch(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}",
        headers=headers,
        json={
            "name": "Arroz Atualizado",
            "price": "5200.00",
        },
    )

    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["stock_quantity"] == 12

    history_response = client.get(
        f"/api/v1/organizations/{organization['id']}/products/{product['id']}/stock-movements",
        headers=headers,
    )

    assert history_response.status_code == 200
    movements = history_response.json()
    assert len(movements) == 1
    assert movements[0]["movement_type"] == "opening"
    assert movements[0]["quantity"] == 12
