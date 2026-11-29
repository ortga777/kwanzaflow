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


def create_product(client, headers, organization_id, sku=None):
    response = client.post(
        f"/api/v1/organizations/{organization_id}/products",
        headers=headers,
        json={
            "name": "Arroz 5 kg",
            "sku": sku or f"ARROZ-{uuid4().hex[:10]}",
            "price": "4500.00",
            "stock_quantity": 12,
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
        client, headers_a, organization_a["id"], "SKU-COMPARTILHADO"
    )
    product_b = create_product(
        client, headers_b, organization_b["id"], "SKU-COMPARTILHADO"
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
            "sku": f"SKU-{uuid4().hex[:10]}",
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
