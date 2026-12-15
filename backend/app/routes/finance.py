
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_database
from app.core.dependencies import get_current_user
from app.schemas.finance import (
    FinanceTransactionCreate,
    FinanceTransactionUpdate,
    FinanceTransactionResponse,
)
from app.services.finance_service import (
    serialize_finance_transaction,
    create_finance_transaction,
    get_finance_transactions,
    get_finance_transaction,
    update_finance_transaction,
    delete_finance_transaction,
    get_finance_dashboard,
    get_finance_reports,
    get_finance_transaction_history,
)


router = APIRouter(prefix="/finance", tags=["Finance"])


def get_business_id(current_user: dict) -> str:
    return str(current_user["business_id"])


@router.post(
    "/transactions",
    response_model=FinanceTransactionResponse,
    status_code=201,
)
def create_transaction(
    data: FinanceTransactionCreate,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()

    try:
        transaction = create_finance_transaction(
            db=db,
            business_id=get_business_id(current_user),
            data=data.model_dump(),
        )
        return serialize_finance_transaction(transaction)

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get(
    "/transactions",
    response_model=list[FinanceTransactionResponse],
)
def list_transactions(
    transaction_type: str | None = Query(default=None, alias="type"),
    category: str | None = None,
    search: str = Query(default="", max_length=100),
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: dict = Depends(get_current_user),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date",
        )

    db = get_database()

    transactions = get_finance_transactions(
        db=db,
        business_id=get_business_id(current_user),
        transaction_type=transaction_type,
        category=category,
        search=search,
        start_date=start_date.isoformat() if start_date else None,
        end_date=end_date.isoformat() if end_date else None,
    )

    return [
        serialize_finance_transaction(transaction)
        for transaction in transactions
    ]


@router.get("/transactions/history")
def transaction_history(
    transaction_type: str | None = Query(
        default=None,
        alias="type",
    ),
    search: str = Query(default="", max_length=100),
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: dict = Depends(get_current_user),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date",
        )

    db = get_database()

    return get_finance_transaction_history(
        db=db,
        business_id=get_business_id(current_user),
        transaction_type=transaction_type,
        search=search,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/transactions/{transaction_id}",
    response_model=FinanceTransactionResponse,
)
def get_transaction(
    transaction_id: str,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()

    transaction = get_finance_transaction(
        db=db,
        business_id=get_business_id(current_user),
        transaction_id=transaction_id,
    )

    if not transaction:
        raise HTTPException(
            status_code=404,
            detail="Finance transaction not found",
        )

    return serialize_finance_transaction(transaction)


@router.put(
    "/transactions/{transaction_id}",
    response_model=FinanceTransactionResponse,
)
def update_transaction(
    transaction_id: str,
    data: FinanceTransactionUpdate,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()

    try:
        transaction = update_finance_transaction(
            db=db,
            business_id=get_business_id(current_user),
            transaction_id=transaction_id,
            data=data.model_dump(),
        )

        if not transaction:
            raise HTTPException(
                status_code=404,
                detail="Finance transaction not found",
            )

        return serialize_finance_transaction(transaction)

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.delete("/transactions/{transaction_id}")
def remove_transaction(
    transaction_id: str,
    current_user: dict = Depends(get_current_user),
):
    db = get_database()

    try:
        deleted = delete_finance_transaction(
            db=db,
            business_id=get_business_id(current_user),
            transaction_id=transaction_id,
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Finance transaction not found",
            )

        return {
            "success": True,
            "message": "Finance transaction deleted successfully",
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@router.get("/dashboard")
def finance_dashboard(
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: dict = Depends(get_current_user),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date",
        )

    db = get_database()

    return get_finance_dashboard(
        db=db,
        business_id=get_business_id(current_user),
        start_date=start_date,
        end_date=end_date,
    )

@router.get("/reports")
def finance_reports(
    start_date: date | None = None,
    end_date: date | None = None,
    current_user: dict = Depends(get_current_user),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date",
        )

    db = get_database()

    return get_finance_reports(
        db=db,
        business_id=get_business_id(current_user),
        start_date=start_date,
        end_date=end_date,
    )