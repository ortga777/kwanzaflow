from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db import Base, engine, get_db
from app.models import Product
from app.schemas import ProductCreate, ProductRead

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name, version="0.1.0", description="Gestão simples para pequenos negócios angolanos.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

@app.get("/health")
def health():
    return {"status": "ok", "service": "kwanzaflow-api"}

@app.get(f"{settings.api_v1_prefix}/products", response_model=list[ProductRead])
def list_products(db: Session = Depends(get_db)):
    return db.scalars(select(Product).order_by(Product.id.desc())).all()

@app.post(f"{settings.api_v1_prefix}/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    product = Product(**payload.model_dump())
    db.add(product)
    try:
        db.commit()
        db.refresh(product)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Já existe um produto com esse SKU.")
    return product

@app.delete(f"{settings.api_v1_prefix}/products/{{product_id}}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado.")
    db.delete(product)
    db.commit()
    return None
