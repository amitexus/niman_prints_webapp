
from datetime import date, datetime, time, timedelta, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.dependencies import get_current_user
from app.database import get_database
from app.services.finance_service import get_finance_dashboard


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)


NEPAL_TIMEZONE = timezone(timedelta(hours=5, minutes=45))

ORDER_STATUSES = [
    "New",
    "Design Approval",
    "In Production",
    "Ready to Ship",
    "Shipped",
    "Delivered",
    "Completed",
    "Cancelled",
    "Returned",
]

PRODUCTION_STATUSES = [
    "Pending Design",
    "Design Approval",
    "Printing",
    "Quality Check",
    "Packaging",
    "Ready for Dispatch",
    "Completed",
    "Cancelled",
]

ACTIVE_PRODUCTION_STATUSES = [
    "Pending Design",
    "Design Approval",
    "Printing",
    "Quality Check",
    "Packaging",
    "Ready for Dispatch",
]


def get_business_id(current_user: dict) -> str:
    business_id = current_user.get("business_id")

    if not business_id or not ObjectId.is_valid(str(business_id)):
        raise HTTPException(
            status_code=403,
            detail="Valid business account required",
        )

    return str(business_id)


@router.get("")
def get_dashboard(
    days: int = Query(default=30, ge=1, le=365),
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    business_id = get_business_id(current_user)

    # Use Nepal's calendar date for the selected dashboard period.
    end_date = datetime.now(NEPAL_TIMEZONE).date()
    start_date = end_date - timedelta(days=days - 1)

    # Previous period: same number of days immediately
    # before the selected current period.
    previous_end_date = start_date - timedelta(days=1)
    previous_start_date = previous_end_date - timedelta(days=days - 1)

    # Finance service accepts calendar dates and performs
    # all existing cash-flow calculations.
    finance = get_finance_dashboard(
        db=db,
        business_id=business_id,
        start_date=start_date,
        end_date=end_date,
    )

    previous_finance = get_finance_dashboard(
    db=db,
    business_id=business_id,
    start_date=previous_start_date,
    end_date=previous_end_date,
    )

    # Convert Nepal midnight boundaries to UTC for MongoDB
    # datetime fields.
    start_datetime = datetime.combine(
        start_date,
        time.min,
        tzinfo=NEPAL_TIMEZONE,
    ).astimezone(timezone.utc)

    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
        tzinfo=NEPAL_TIMEZONE,
    ).astimezone(timezone.utc)

    # Historical Excel imports are excluded from operational
    # order metrics.
    operational_orders_query = {
        "business_id": business_id,
        "source": {"$ne": "excel_import"},
    }

    period_orders_query = {
        **operational_orders_query,
        "order_date": {
            "$gte": start_datetime,
            "$lt": end_datetime,
        },
    }

    orders_received = db.orders.count_documents(
        period_orders_query
    )

    previous_start_datetime = datetime.combine(
    previous_start_date,
    time.min,
    tzinfo=NEPAL_TIMEZONE,
    ).astimezone(timezone.utc)

    previous_end_datetime = datetime.combine(
    previous_end_date + timedelta(days=1),
    time.min,
    tzinfo=NEPAL_TIMEZONE,
    ).astimezone(timezone.utc)

    previous_period_orders_query = {
    **operational_orders_query,
    "order_date": {
        "$gte": previous_start_datetime,
        "$lt": previous_end_datetime,
     },
    }

    previous_orders_received = db.orders.count_documents(
      previous_period_orders_query
    )

    # Current order pipeline distribution.
    order_status_breakdown = {
        status: 0 for status in ORDER_STATUSES
    }

    for order in db.orders.find(
        operational_orders_query,
        {"status": 1},
    ):
        status = order.get("status", "Unknown")

        if status in order_status_breakdown:
            order_status_breakdown[status] += 1

    # Current production pipeline.
    production_query = {
        "business_id": business_id,
    }

    production_status_breakdown = {
        status: 0 for status in PRODUCTION_STATUSES
    }

    for job in db.production_jobs.find(
        production_query,
        {"status": 1},
    ):
        status = job.get("status", "Unknown")

        if status in production_status_breakdown:
            production_status_breakdown[status] += 1

    pending_production = sum(
        production_status_breakdown[status]
        for status in ACTIVE_PRODUCTION_STATUSES
    )

        # Production priority monitor.
    # Use Nepal's calendar date for deadline calculations.
    today_nepal = datetime.now(NEPAL_TIMEZONE).date()
    soon_limit = today_nepal + timedelta(days=2)

    priority_rank = {
        "Urgent": 0,
        "High": 1,
        "Normal": 2,
        "Low": 3,
    }

    attention_rank = {
        "Overdue": 0,
        "Due today": 1,
        "Due soon": 2,
        "Urgent priority": 3,
        "High priority": 4,
        "Normal queue": 5,
    }

    priority_jobs = []

    active_jobs = list(
        db.production_jobs.find(
            {
                "business_id": business_id,
                "status": {"$in": ACTIVE_PRODUCTION_STATUSES},
            },
            {
                "product_name": 1,
                "quantity": 1,
                "customer_name": 1,
                "order_number": 1,
                "priority": 1,
                "status": 1,
                "assigned_to": 1,
                "due_date": 1,
            },
        )
    )

    for job in active_jobs:
        raw_due_date = job.get("due_date")
        due_date = None

        if isinstance(raw_due_date, datetime):
            due_date = raw_due_date.date()
        elif isinstance(raw_due_date, date):
            due_date = raw_due_date
        elif isinstance(raw_due_date, str) and raw_due_date:
            try:
                due_date = date.fromisoformat(raw_due_date[:10])
            except ValueError:
                due_date = None

        priority = job.get("priority", "Normal")

        if due_date and due_date < today_nepal:
            attention = "Overdue"
        elif due_date == today_nepal:
            attention = "Due today"
        elif due_date and due_date <= soon_limit:
            attention = "Due soon"
        elif priority == "Urgent":
            attention = "Urgent priority"
        elif priority == "High":
            attention = "High priority"
        else:
            attention = "Normal queue"

        priority_jobs.append({
            "id": str(job["_id"]),
            "product_name": job.get("product_name", ""),
            "quantity": job.get("quantity", 0),
            "customer_name": job.get("customer_name"),
            "order_number": job.get("order_number"),
            "priority": priority,
            "status": job.get("status", ""),
            "assigned_to": job.get("assigned_to"),
            "due_date": due_date.isoformat() if due_date else None,
            "attention": attention,
        })

    priority_jobs.sort(
        key=lambda job: (
            attention_rank.get(job["attention"], 5),
            priority_rank.get(job["priority"], 2),
            job["due_date"] or "9999-12-31",
        )
    )

    priority_jobs = priority_jobs[:10]

    # Latest five operational orders.
    recent_orders = []

    latest_orders = (
        db.orders.find(
            operational_orders_query,
            {
                "order_number": 1,
                "customer_name": 1,
                "product_name": 1,
                "total_order": 1,
                "status": 1,
                "payment_status": 1,
                "order_date": 1,
            },
        )
        .sort("order_date", -1)
        .limit(5)
    )

    for order in latest_orders:
        recent_orders.append({
            "id": str(order["_id"]),
            "order_number": order.get("order_number", ""),
            "customer_name": order.get("customer_name", ""),
            "product_name": order.get("product_name", ""),
            "total_order": float(
                order.get("total_order", 0) or 0
            ),
            "status": order.get("status", "New"),
            "payment_status": order.get(
                "payment_status",
                "Unpaid",
            ),
            "order_date": order.get("order_date"),
        })

    return {
        "success": True,
        "period": {
            "days": days,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        },
        "financial": {
            "currency": finance["currency"],
            "total_income": finance["total_income"],
            "total_expenses": finance["total_expenses"],
            "net_cash_flow": finance["net_cash_flow"],
            "customer_income": finance["customer_income"],
            "manual_income": finance["manual_income"],
            "supplier_payments": finance["supplier_payments"],
            "manual_expenses": finance["manual_expenses"],
            "monthly_summary": finance["monthly_summary"],
        },
        "orders": {
            "received_in_period": orders_received,
            "status_breakdown": order_status_breakdown,
            "recent": recent_orders,
        },
        
        "production": {
           "pending": pending_production,
           "status_breakdown": production_status_breakdown,
           "priority_jobs": priority_jobs,
        },

        "comparison": {
           "previous_period": {
           "days": days,
           "start_date": previous_start_date.isoformat(),
           "end_date": previous_end_date.isoformat(),
        },

        "financial": {
          "total_income": previous_finance["total_income"],
          "total_expenses": previous_finance["total_expenses"],
          "net_cash_flow": previous_finance["net_cash_flow"],
        },

        "orders": {
          "received_in_period": previous_orders_received,
          },
        },
    }
