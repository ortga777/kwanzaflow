from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_active_membership
from app.db import get_db
from app.models import Membership, Product
from app.routers.auth import router as auth_router
from app.schemas import ProductCreate, ProductRead


app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="Plataforma de gestão multiempresa para pequenos negócios angolanos.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router, prefix=settings.api_v1_prefix)


@app.get("/health")
def health():
    return {"status": "ok", "service": "kwanzaflow-api"}


@app.get(
    f"{settings.api_v1_prefix}/organizations/{{organization_id}}/products",
    response_model=list[ProductRead],
)
def list_products(
    organization_id: int,
    membership: Membership = Depends(get_active_membership),
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Product)
        .where(Product.organization_id == organization_id)
        .order_by(Product.id.desc())
    ).all()


@app.post(
    f"{settings.api_v1_prefix}/organizations/{{organization_id}}/products",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    organization_id: int,
    payload: ProductCreate,
    membership: Membership = Depends(get_active_membership),
    db: Session = Depends(get_db),
):
    if membership.role not in {"owner", "admin", "manager", "employee"}:
        raise HTTPException(
            status_code=403,
            detail="Não tens permissão para criar produtos.",
        )

    product = Product(
        organization_id=organization_id,
        **payload.model_dump(),
    )

    db.add(product)

    try:
        db.commit()
        db.refresh(product)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Já existe um produto com esse SKU nesta empresa.",
        )

    return product


@app.delete(
    f"{settings.api_v1_prefix}/organizations/{{organization_id}}/products/{{product_id}}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_product(
    organization_id: int,
    product_id: int,
    membership: Membership = Depends(get_active_membership),
    db: Session = Depends(get_db),
):
    if membership.role not in {"owner", "admin", "manager"}:
        raise HTTPException(
            status_code=403,
            detail="Não tens permissão para eliminar produtos.",
        )

    product = db.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.organization_id == organization_id,
        )
    )

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Produto não encontrado nesta empresa.",
        )

    db.delete(product)
    db.commit()
    return None
