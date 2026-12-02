
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_database
from app.core.dependencies import get_current_user
from app.schemas.purchase import (
    PurchaseCreate,
    PurchaseUpdate,
    PurchaseReceive,
    PurchaseResponse,
    PurchasePaymentCreate,
)
from app.services.purchase_service import (
    serialize_purchase,
    create_purchase,
    update_purchase,
    cancel_purchase,
    get_purchases,
    get_purchase_by_id,
    receive_purchase,
    record_purchase_payment,
)

router = APIRouter(prefix="/purchases", tags=["Purchases"])


def get_business_id(current_user: dict) -> str:
    business_id = current_user.get("business_id")

    if not business_id or not ObjectId.is_valid(str(business_id)):
        raise HTTPException(
            status_code=403,
            detail="User is not linked to a valid business",
        )

    return str(business_id)


@router.post("", response_model=PurchaseResponse, status_code=201)
def add_purchase(
    data: PurchaseCreate,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    try:
        purchase = create_purchase(
            db,
            business_id,
            data.model_dump(),
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    return serialize_purchase(purchase)


@router.get("", response_model=list[PurchaseResponse])
def list_all_purchases(
    search: str = Query(default="", max_length=100),
    status: str | None = None,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    purchases = get_purchases(
        db,
        business_id,
        search,
        status,
    )

    return [
        serialize_purchase(purchase)
        for purchase in purchases
    ]


@router.get("/{purchase_id}", response_model=PurchaseResponse)
def get_purchase(
    purchase_id: str,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(purchase_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid purchase ID",
        )

    db = get_database()
    business_id = get_business_id(current_user)

    purchase = get_purchase_by_id(
        db,
        business_id,
        purchase_id,
    )

    if not purchase:
        raise HTTPException(
            status_code=404,
            detail="Purchase not found",
        )

    return serialize_purchase(purchase)


@router.post(
    "/{purchase_id}/receive",
    response_model=PurchaseResponse,
)
def receive_purchase_items(
    purchase_id: str,
    data: PurchaseReceive,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    try:
        purchase = receive_purchase(
            db=db,
            business_id=business_id,
            purchase_id=purchase_id,
            received_items=[
                item.model_dump()
                for item in data.items
            ],
            notes=data.notes,
        )
    except ValueError as error:
        message = str(error)

        status_code = (
            404 if message == "Purchase not found"
            else 400
        )

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )

    return serialize_purchase(purchase)


@router.post(
    "/{purchase_id}/payments",
    response_model=PurchaseResponse,
    status_code=201,
)
def add_purchase_payment(
    purchase_id: str,
    data: PurchasePaymentCreate,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    try:
        purchase = record_purchase_payment(
            db=db,
            business_id=business_id,
            purchase_id=purchase_id,
            payment_data=data.model_dump(),
        )

    except ValueError as error:
        message = str(error)

        status_code = (
            404 if message == "Purchase not found"
            else 400
        )

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )

    return serialize_purchase(purchase)

@router.put("/{purchase_id}", response_model=PurchaseResponse)
def edit_purchase(
    purchase_id: str,
    data: PurchaseUpdate,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    try:
        purchase = update_purchase(
            db=db,
            business_id=business_id,
            purchase_id=purchase_id,
            data=data.model_dump(),
        )
    except ValueError as error:
        message = str(error)

        status_code = (
            404 if message == "Purchase not found"
            else 400
        )

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )

    return serialize_purchase(purchase)
@router.post(
    "/{purchase_id}/cancel",
    response_model=PurchaseResponse,
)
def cancel_purchase_order(
    purchase_id: str,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    try:
        purchase = cancel_purchase(
            db=db,
            business_id=business_id,
            purchase_id=purchase_id,
        )
    except ValueError as error:
        message = str(error)

        status_code = (
            404 if message == "Purchase not found"
            else 400
        )

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )

    return serialize_purchase(purchase)

