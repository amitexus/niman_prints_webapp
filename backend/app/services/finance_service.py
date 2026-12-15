
from datetime import datetime, timezone

from bson import ObjectId
from pymongo.database import Database


def serialize_finance_transaction(document: dict) -> dict:
    document["id"] = str(document.pop("_id"))
    document["business_id"] = str(document["business_id"])
    return document


def create_finance_transaction(
    db: Database,
    business_id: str,
    data: dict,
):
    currency = data.get("currency", "NPR")
    exchange_rate = (
        1.0
        if currency == "NPR"
        else float(data.get("exchange_rate", 1))
    )

    if exchange_rate <= 0:
        raise ValueError("Exchange rate must be greater than zero")

    amount = round(float(data["amount"]), 2)
    npr_equivalent = round(amount * exchange_rate, 2)

    now = datetime.now(timezone.utc)

    document = {
        "business_id": business_id,
        "date": data["date"].isoformat(),
        "description": data["description"].strip(),
        "type": data["type"],
        "category": data["category"],
        "amount": amount,
        "currency": currency,
        "exchange_rate": exchange_rate,
        "npr_equivalent": npr_equivalent,
        "payment_method": data.get("payment_method", "Cash"),
        "reference": data.get("reference", "").strip(),
        "notes": data.get("notes", "").strip(),
        "source": "manual",
        "created_at": now,
        "updated_at": now,
    }

    result = db.finance_transactions.insert_one(document)

    return db.finance_transactions.find_one({
        "_id": result.inserted_id,
        "business_id": business_id,
    })


def get_finance_transactions(
    db: Database,
    business_id: str,
    transaction_type: str | None = None,
    category: str | None = None,
    search: str = "",
    start_date: str | None = None,
    end_date: str | None = None,
):
    query = {
        "business_id": business_id,
        "source": "manual",
    }

    if transaction_type:
        query["type"] = transaction_type

    if category:
        query["category"] = category

    if start_date or end_date:
        date_filter = {}

        if start_date:
            date_filter["$gte"] = start_date

        if end_date:
            date_filter["$lte"] = end_date

        query["date"] = date_filter

    if search:
        query["$or"] = [
            {
                "description": {
                    "$regex": search,
                    "$options": "i",
                }
            },
            {
                "reference": {
                    "$regex": search,
                    "$options": "i",
                }
            },
        ]

    return list(
        db.finance_transactions.find(query).sort(
            [("date", -1), ("created_at", -1)]
        )
    )


def get_finance_transaction(
    db: Database,
    business_id: str,
    transaction_id: str,
):
    if not ObjectId.is_valid(transaction_id):
        return None

    return db.finance_transactions.find_one({
        "_id": ObjectId(transaction_id),
        "business_id": business_id,
        "source": "manual",
    })


def update_finance_transaction(
    db: Database,
    business_id: str,
    transaction_id: str,
    data: dict,
):
    if not ObjectId.is_valid(transaction_id):
        raise ValueError("Invalid finance transaction ID")

    existing = get_finance_transaction(
        db,
        business_id,
        transaction_id,
    )

    if not existing:
        raise ValueError("Finance transaction not found")

    currency = data.get("currency", "NPR")
    exchange_rate = (
        1.0
        if currency == "NPR"
        else float(data.get("exchange_rate", 1))
    )

    if exchange_rate <= 0:
        raise ValueError("Exchange rate must be greater than zero")

    amount = round(float(data["amount"]), 2)

    update_data = {
        "date": data["date"].isoformat(),
        "description": data["description"].strip(),
        "type": data["type"],
        "category": data["category"],
        "amount": amount,
        "currency": currency,
        "exchange_rate": exchange_rate,
        "npr_equivalent": round(amount * exchange_rate, 2),
        "payment_method": data.get("payment_method", "Cash"),
        "reference": data.get("reference", "").strip(),
        "notes": data.get("notes", "").strip(),
        "updated_at": datetime.now(timezone.utc),
    }

    db.finance_transactions.update_one(
        {
            "_id": ObjectId(transaction_id),
            "business_id": business_id,
            "source": "manual",
        },
        {"$set": update_data},
    )

    return get_finance_transaction(
        db,
        business_id,
        transaction_id,
    )


def delete_finance_transaction(
    db: Database,
    business_id: str,
    transaction_id: str,
):
    if not ObjectId.is_valid(transaction_id):
        raise ValueError("Invalid finance transaction ID")

    result = db.finance_transactions.delete_one({
        "_id": ObjectId(transaction_id),
        "business_id": business_id,
        "source": "manual",
    })

    return result.deleted_count > 0



from datetime import date, datetime


def _payment_date(value):
    """Normalize stored payment dates to a calendar date."""
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            ).date()
        except ValueError:
            try:
                return date.fromisoformat(value[:10])
            except ValueError:
                return None

    return None


def _date_in_range(
    value,
    start_date: date | None,
    end_date: date | None,
) -> bool:
    payment_date = _payment_date(value)

    if payment_date is None:
        return False

    if start_date and payment_date < start_date:
        return False

    if end_date and payment_date > end_date:
        return False

    return True


def get_finance_dashboard(
    db: Database,
    business_id: str,
    start_date: date | None = None,
    end_date: date | None = None,
):
    customer_income = 0.0
    supplier_payments = 0.0
    manual_income = 0.0
    manual_expenses = 0.0

    customer_payment_count = 0
    supplier_payment_count = 0
    manual_transaction_count = 0

    monthly_totals = {}

    def add_monthly_amount(payment_date, income=0, expense=0):
        normalized_date = _payment_date(payment_date)

        if normalized_date is None:
            return

        month = normalized_date.strftime("%Y-%m")

        if month not in monthly_totals:
            monthly_totals[month] = {
                "month": month,
                "income": 0.0,
                "expenses": 0.0,
            }

        monthly_totals[month]["income"] += income
        monthly_totals[month]["expenses"] += expense

    # 1. Customer payments from manual orders.
    orders = db.orders.find({
        "business_id": business_id,
        "source": {"$ne": "excel_import"},
    })

    for order in orders:
        history = order.get("payment_history")

        # Support older manual orders without payment history.
        if history is None:
            online_payment = float(
                order.get("online_payment", 0) or 0
            )

            history = []

            if online_payment > 0:
                history.append({
                    "amount": online_payment,
                    "method": "Online",
                    "payment_date": (
                        order.get("created_at")
                        or order.get("order_date")
                    ),
                })

        for payment in history:
            payment_amount = float(
                payment.get("amount", 0) or 0
            )

            payment_date = payment.get("payment_date")

            if payment_amount <= 0:
                continue

            if not _date_in_range(
                payment_date,
                start_date,
                end_date,
            ):
                continue

            customer_income += payment_amount
            customer_payment_count += 1

            add_monthly_amount(
                payment_date,
                income=payment_amount,
            )

    # 2. Supplier payments from existing purchases.
    purchases = db.purchases.find({
        "business_id": business_id,
        "status": {"$ne": "Cancelled"},
    })

    for purchase in purchases:
        currency = purchase.get("currency", "NPR")

        exchange_rate = (
            1.0
            if currency == "NPR"
            else float(purchase.get("exchange_rate", 1) or 1)
        )

        payments = purchase.get("payments", [])

        for payment in payments:
            payment_amount = float(
                payment.get("amount", 0) or 0
            )

            payment_date = payment.get("payment_date")

            if payment_amount <= 0:
                continue

            if not _date_in_range(
                payment_date,
                start_date,
                end_date,
            ):
                continue

            npr_amount = round(
                payment_amount * exchange_rate,
                2,
            )

            supplier_payments += npr_amount
            supplier_payment_count += 1

            add_monthly_amount(
                payment_date,
                expense=npr_amount,
            )

    # 3. Manual Finance transactions.
    manual_transactions = db.finance_transactions.find({
        "business_id": business_id,
        "source": "manual",
    })

    for transaction in manual_transactions:
        transaction_date = transaction.get("date")

        if not _date_in_range(
            transaction_date,
            start_date,
            end_date,
        ):
            continue

        amount = float(
            transaction.get("npr_equivalent", 0) or 0
        )

        if amount <= 0:
            continue

        manual_transaction_count += 1

        if transaction.get("type") == "Income":
            manual_income += amount

            add_monthly_amount(
                transaction_date,
                income=amount,
            )

        elif transaction.get("type") == "Expense":
            manual_expenses += amount

            add_monthly_amount(
                transaction_date,
                expense=amount,
            )

    total_income = round(
        customer_income + manual_income,
        2,
    )

    total_expenses = round(
        supplier_payments + manual_expenses,
        2,
    )

    monthly_summary = []

    for month_data in sorted(
        monthly_totals.values(),
        key=lambda item: item["month"],
    ):
        income = round(month_data["income"], 2)
        expenses = round(month_data["expenses"], 2)

        monthly_summary.append({
            "month": month_data["month"],
            "income": income,
            "expenses": expenses,
            "net_cash_flow": round(income - expenses, 2),
        })

    return {
        "currency": "NPR",
        "period": {
            "start_date": (
                start_date.isoformat() if start_date else None
            ),
            "end_date": (
                end_date.isoformat() if end_date else None
            ),
        },
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_cash_flow": round(
            total_income - total_expenses,
            2,
        ),
        "customer_income": round(customer_income, 2),
        "manual_income": round(manual_income, 2),
        "supplier_payments": round(supplier_payments, 2),
        "manual_expenses": round(manual_expenses, 2),
        "counts": {
            "customer_payments": customer_payment_count,
            "supplier_payments": supplier_payment_count,
            "manual_transactions": manual_transaction_count,
        },
        "monthly_summary": monthly_summary,
    }



def get_finance_reports(
    db: Database,
    business_id: str,
    start_date: date | None = None,
    end_date: date | None = None,
):
    dashboard = get_finance_dashboard(
        db=db,
        business_id=business_id,
        start_date=start_date,
        end_date=end_date,
    )

    income_by_source = {
        "Customer Payments": dashboard["customer_income"],
        "Manual Income": dashboard["manual_income"],
    }

    income_by_method = {}
    outflows_by_method = {}
    income_by_category = {}
    outflows_by_category = {}

    # Customer payments from existing orders.
    orders = db.orders.find({
        "business_id": business_id,
        "source": {"$ne": "excel_import"},
    })

    for order in orders:
        history = order.get("payment_history")

        if history is None:
            online_payment = float(
                order.get("online_payment", 0) or 0
            )

            history = []

            if online_payment > 0:
                history.append({
                    "amount": online_payment,
                    "method": "Online",
                    "payment_date": (
                        order.get("created_at")
                        or order.get("order_date")
                    ),
                })

        for payment in history:
            amount = float(payment.get("amount", 0) or 0)
            payment_date = payment.get("payment_date")

            if amount <= 0 or not _date_in_range(
                payment_date, start_date, end_date
            ):
                continue

            method = payment.get("method", "Other")

            income_by_method[method] = (
                income_by_method.get(method, 0) + amount
            )

    # Supplier payments from existing purchases.
    purchases = db.purchases.find({
        "business_id": business_id,
        "status": {"$ne": "Cancelled"},
    })

    for purchase in purchases:
        currency = purchase.get("currency", "NPR")
        exchange_rate = (
            1.0
            if currency == "NPR"
            else float(purchase.get("exchange_rate", 1) or 1)
        )

        for payment in purchase.get("payments", []):
            amount = float(payment.get("amount", 0) or 0)
            payment_date = payment.get("payment_date")

            if amount <= 0 or not _date_in_range(
                payment_date, start_date, end_date
            ):
                continue

            npr_amount = round(amount * exchange_rate, 2)
            method = payment.get("payment_method", "Other")

            outflows_by_method[method] = (
                outflows_by_method.get(method, 0) + npr_amount
            )

    # Manual income and expenses.
    manual_transactions = db.finance_transactions.find({
        "business_id": business_id,
        "source": "manual",
    })

    for transaction in manual_transactions:
        transaction_date = transaction.get("date")

        if not _date_in_range(
            transaction_date, start_date, end_date
        ):
            continue

        amount = float(
            transaction.get("npr_equivalent", 0) or 0
        )

        if amount <= 0:
            continue

        transaction_type = transaction.get("type")
        category = transaction.get("category", "Other")
        method = transaction.get("payment_method", "Other")

        if transaction_type == "Income":
            income_by_category[category] = (
                income_by_category.get(category, 0) + amount
            )
            income_by_method[method] = (
                income_by_method.get(method, 0) + amount
            )

        elif transaction_type == "Expense":
            outflows_by_category[category] = (
                outflows_by_category.get(category, 0) + amount
            )
            outflows_by_method[method] = (
                outflows_by_method.get(method, 0) + amount
            )

    if dashboard["supplier_payments"] > 0:
        outflows_by_category["Supplier Payments (Inventory)"] = (
            dashboard["supplier_payments"]
        )

    def round_values(values):
        return {
            key: round(value, 2)
            for key, value in values.items()
        }

    return {
        "currency": "NPR",
        "period": dashboard["period"],
        "summary": {
            "total_income": dashboard["total_income"],
            "total_cash_outflows": dashboard["total_expenses"],
            "net_cash_flow": dashboard["net_cash_flow"],
        },
        "income_by_source": income_by_source,
        "income_by_category": round_values(income_by_category),
        "income_by_payment_method": round_values(income_by_method),
        "cash_outflows_by_category": round_values(
            outflows_by_category
        ),
        "cash_outflows_by_payment_method": round_values(
            outflows_by_method
        ),
        "monthly_summary": dashboard["monthly_summary"],
    }


def get_finance_transaction_history(
    db: Database,
    business_id: str,
    transaction_type: str | None = None,
    search: str = "",
    start_date: date | None = None,
    end_date: date | None = None,
):
    transactions = []

    # 1. Customer payments from orders.
    orders = db.orders.find({
        "business_id": business_id,
        "source": {"$ne": "excel_import"},
    })

    for order in orders:
        history = order.get("payment_history")

        if history is None:
            online_payment = float(
                order.get("online_payment", 0) or 0
            )

            history = []

            if online_payment > 0:
                history.append({
                    "amount": online_payment,
                    "method": "Online",
                    "payment_date": (
                        order.get("created_at")
                        or order.get("order_date")
                    ),
                })

        for index, payment in enumerate(history):
            amount = float(payment.get("amount", 0) or 0)
            payment_date = _payment_date(
                payment.get("payment_date")
            )

            if amount <= 0 or payment_date is None:
                continue

            if not _date_in_range(
                payment_date, start_date, end_date
            ):
                continue

            transactions.append({
                "id": (
                    f"order:{order['_id']}:payment:{index}"
                ),
                "date": payment_date.isoformat(),
                "description": "Customer order payment",
                "type": "Income",
                "category": "Sales",
                "amount": round(amount, 2),
                "currency": "NPR",
                "exchangeRate": 1.0,
                "paymentMethod": payment.get("method", "Other"),
                "reference": (
                   payment.get("reference")
                   or order.get("order_number")
                   or str(order.get("_id", ""))
                ),
                "notes": payment.get("notes", ""),
                "source": "customer_payment",
                "canDelete": False,
            })

    # 2. Supplier payments from purchases.
    purchases = db.purchases.find({
        "business_id": business_id,
        "status": {"$ne": "Cancelled"},
    })

    for purchase in purchases:
        currency = purchase.get("currency", "NPR")

        exchange_rate = (
            1.0
            if currency == "NPR"
            else float(purchase.get("exchange_rate", 1) or 1)
        )

        for index, payment in enumerate(
            purchase.get("payments", [])
        ):
            amount = float(payment.get("amount", 0) or 0)
            payment_date = _payment_date(
                payment.get("payment_date")
            )

            if amount <= 0 or payment_date is None:
                continue

            if not _date_in_range(
                payment_date, start_date, end_date
            ):
                continue

            transactions.append({
                "id": (
                    f"purchase:{purchase['_id']}:payment:"
                    f"{payment.get('payment_id', index)}"
                ),
                "date": payment_date.isoformat(),
                "description": (
                    f"Supplier payment - "
                    f"{purchase.get('purchase_number', 'Purchase')}"
                ),
                "type": "Expense",
                "category": "Supplier Payments (Inventory)",
                "amount": round(amount, 2),
                "currency": currency,
                "exchangeRate": exchange_rate,
                "paymentMethod": payment.get(
                    "payment_method", "Other"
                ),
                "reference": (
                   payment.get("reference")
                   or purchase.get("purchase_number")
                   or str(purchase.get("_id", ""))
                ),
                "notes": payment.get("notes", ""),
                "source": "supplier_payment",
                "canDelete": False,
            })

    # 3. Manually recorded Finance transactions.
    manual_transactions = get_finance_transactions(
        db=db,
        business_id=business_id,
        start_date=(
            start_date.isoformat() if start_date else None
        ),
        end_date=(
            end_date.isoformat() if end_date else None
        ),
    )

    for item in manual_transactions:
        transactions.append({
            "id": str(item["_id"]),
            "date": item["date"],
            "description": item["description"],
            "type": item["type"],
            "category": item["category"],
            "amount": item["amount"],
            "currency": item["currency"],
            "exchangeRate": item["exchange_rate"],
            "paymentMethod": item["payment_method"],
            "reference": item.get("reference", ""),
            "notes": item.get("notes", ""),
            "source": "manual",
            "canDelete": True,
        })

    # 4. Apply type and search filters.
    if transaction_type:
        transactions = [
            item for item in transactions
            if item["type"] == transaction_type
        ]

    if search:
        search_term = search.lower()

        transactions = [
            item for item in transactions
            if search_term in " ".join([
                item["description"],
                item["category"],
                item["reference"],
                item["paymentMethod"],
            ]).lower()
        ]

    # 5. Sort newest first.
    transactions.sort(
        key=lambda item: (
            item["date"],
            item["id"],
        ),
        reverse=True,
    )

    return transactions
