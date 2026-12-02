
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_database
from app.core.dependencies import get_current_user
from app.schemas.supplier import (
    SupplierCreate,
    SupplierUpdate,
    SupplierResponse,
)
from app.services.supplier_service import (
    serialize_supplier,
    create_supplier,
    get_suppliers,
    get_supplier_by_id,
    update_supplier,
    get_supplier_purchase_summary,
)

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


def get_business_id(current_user: dict) -> str:
    business_id = current_user.get("business_id")

    if not business_id or not ObjectId.is_valid(str(business_id)):
        raise HTTPException(
            status_code=403,
            detail="User is not linked to a valid business",
        )

    return str(business_id)


@router.post("", response_model=SupplierResponse, status_code=201)
def add_supplier(
    data: SupplierCreate,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    supplier = create_supplier(
        db,
        business_id,
        data.model_dump(),
    )

    return serialize_supplier(supplier)


@router.get("", response_model=list[SupplierResponse])
def list_suppliers(
    search: str = Query(default="", max_length=100),
    active_only: bool = True,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    suppliers = get_suppliers(
        db,
        business_id,
        search,
        active_only,
    )

    return [
        serialize_supplier(supplier)
        for supplier in suppliers
    ]


@router.get("/{supplier_id}", response_model=SupplierResponse)
def get_supplier(
    supplier_id: str,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(supplier_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid supplier ID",
        )

    db = get_database()
    business_id = get_business_id(current_user)

    supplier = get_supplier_by_id(
        db,
        business_id,
        supplier_id,
    )

    if not supplier:
        raise HTTPException(
            status_code=404,
            detail="Supplier not found",
        )

    return serialize_supplier(supplier)

@router.get("/{supplier_id}/purchase-summary")
def supplier_purchase_summary(
    supplier_id: str,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(supplier_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid supplier ID",
        )

    db = get_database()
    business_id = get_business_id(current_user)

    summary = get_supplier_purchase_summary(
        db=db,
        business_id=business_id,
        supplier_id=supplier_id,
    )

    if not summary:
        raise HTTPException(
            status_code=404,
            detail="Supplier not found",
        )

    return summary


@router.put("/{supplier_id}", response_model=SupplierResponse)
def edit_supplier(
    supplier_id: str,
    data: SupplierUpdate,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(supplier_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid supplier ID",
        )

    db = get_database()
    business_id = get_business_id(current_user)

    supplier = update_supplier(
        db,
        business_id,
        supplier_id,
        data.model_dump(),
    )

    if not supplier:
        raise HTTPException(
            status_code=404,
            detail="Supplier not found",
        )

    return serialize_supplier(supplier)


@router.delete("/{supplier_id}")
def archive_supplier(
    supplier_id: str,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(supplier_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid supplier ID",
        )

    db = get_database()
    business_id = get_business_id(current_user)

    result = db.suppliers.update_one(
        {
            "_id": ObjectId(supplier_id),
            "business_id": business_id,
        },
        {
            "$set": {
                "is_active": False,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Supplier not found",
        )

    return {
        "success": True,
        "message": "Supplier archived successfully",
    }
