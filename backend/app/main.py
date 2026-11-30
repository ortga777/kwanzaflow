from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_active_membership, get_current_user
from app.db import get_db
from app.models import Membership, Product, StockMovement, User
from app.routers.auth import router as auth_router
from app.schemas import (
    ProductCreate,
    ProductRead,
    StockMovementCreate,
    StockMovementRead,
)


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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if membership.role not in {"owner", "admin", "manager", "employee"}:
        raise HTTPException(
            status_code=403,
            detail="Não tens permissão para criar produtos.",
        )

    initial_stock = payload.stock_quantity

    product = Product(
        organization_id=organization_id,
        stock_quantity=0,
        **payload.model_dump(exclude={"stock_quantity"}),
    )

    try:
        db.add(product)
        db.flush()

        if initial_stock > 0:
            product.stock_quantity = initial_stock

            db.add(
                StockMovement(
                    organization_id=organization_id,
                    product_id=product.id,
                    user_id=current_user.id,
                    movement_type="opening",
                    quantity=initial_stock,
                    stock_before=0,
                    stock_after=initial_stock,
                    notes="Stock inicial",
                )
            )

        db.commit()
        db.refresh(product)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Já existe um produto com esse SKU nesta empresa.",
        )

    return product


@app.post(
    f"{settings.api_v1_prefix}/organizations/{{organization_id}}/products/{{product_id}}/stock-movements",
    response_model=StockMovementRead,
    status_code=status.HTTP_201_CREATED,
)
def create_stock_movement(
    organization_id: int,
    product_id: int,
    payload: StockMovementCreate,
    membership: Membership = Depends(get_active_membership),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if membership.role not in {"owner", "admin", "manager", "employee"}:
        raise HTTPException(
            status_code=403,
            detail="Não tens permissão para movimentar stock.",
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

    delta = (
        payload.quantity
        if payload.movement_type == "entry"
        else -payload.quantity
    )

    stock_update = (
        update(Product)
        .where(
            Product.id == product_id,
            Product.organization_id == organization_id,
        )
    )

    if payload.movement_type == "exit":
        stock_update = stock_update.where(
            Product.stock_quantity >= payload.quantity
        )

    stock_update = (
        stock_update
        .values(stock_quantity=Product.stock_quantity + delta)
        .returning(Product.stock_quantity)
    )

    try:
        new_stock = db.execute(stock_update).scalar_one_or_none()

        if new_stock is None:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Stock insuficiente para realizar esta saída.",
            )

        previous_stock = new_stock - delta

        movement = StockMovement(
            organization_id=organization_id,
            product_id=product_id,
            user_id=current_user.id,
            movement_type=payload.movement_type,
            quantity=payload.quantity,
            stock_before=previous_stock,
            stock_after=new_stock,
            notes=payload.notes,
        )

        db.add(movement)
        db.commit()
        db.refresh(movement)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não foi possível registar o movimento de stock.",
        )
    except Exception:
        db.rollback()
        raise

    return movement


@app.get(
    f"{settings.api_v1_prefix}/organizations/{{organization_id}}/products/{{product_id}}/stock-movements",
    response_model=list[StockMovementRead],
)
def list_stock_movements(
    organization_id: int,
    product_id: int,
    membership: Membership = Depends(get_active_membership),
    db: Session = Depends(get_db),
):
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

    return db.scalars(
        select(StockMovement)
        .where(
            StockMovement.organization_id == organization_id,
            StockMovement.product_id == product_id,
        )
        .order_by(
            StockMovement.created_at.desc(),
            StockMovement.id.desc(),
        )
    ).all()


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

    has_movements = db.scalar(
        select(StockMovement.id)
        .where(
            StockMovement.organization_id == organization_id,
            StockMovement.product_id == product_id,
        )
        .limit(1)
    )

    if has_movements is not None:
        raise HTTPException(
            status_code=409,
            detail="Não é possível eliminar um produto com histórico de movimentos de stock.",
        )

    db.delete(product)
    db.commit()
    return None
