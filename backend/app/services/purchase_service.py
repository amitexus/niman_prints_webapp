
from datetime import datetime, timezone
from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.database import Database

from app.services.inventory_service import create_stock_movement


def serialize_purchase(document: dict) -> dict:
    document["id"] = str(document.pop("_id"))
    document["business_id"] = str(document["business_id"])
    document["supplier_id"] = str(document["supplier_id"])
    return document


def generate_purchase_number(db: Database, business_id: str) -> str:
    year = datetime.now().year

    counter = db.counters.find_one_and_update(
        {
            "business_id": business_id,
            "type": "purchase",
            "year": year,
        },
        {
            "$inc": {"sequence": 1},
            "$setOnInsert": {
                "business_id": business_id,
                "type": "purchase",
                "year": year,
            },
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )

    return f"PUR-{year}-{counter['sequence']:05d}"


def calculate_purchase_totals(
    items: list[dict],
    discount: float = 0,
    tax: float = 0,
    shipping_cost: float = 0,
) -> dict:
    subtotal = round(
        sum(item["quantity"] * item["unit_cost"] for item in items),
        2,
    )

    grand_total = round(
        subtotal - discount + tax + shipping_cost,
        2,
    )

    if grand_total < 0:
        raise ValueError("Purchase total cannot be negative")

    return {
        "subtotal": subtotal,
        "discount": discount,
        "tax": tax,
        "shipping_cost": shipping_cost,
        "grand_total": grand_total,
    }


def create_purchase(
    db: Database,
    business_id: str,
    data: dict,
):
    supplier_id = data["supplier_id"]

    if not ObjectId.is_valid(supplier_id):
        raise ValueError("Invalid supplier ID")

    supplier = db.suppliers.find_one({
        "_id": ObjectId(supplier_id),
        "business_id": business_id,
        "is_active": True,
    })

    if not supplier:
        raise ValueError("Active supplier not found")

    items = data["items"]

    for item in items:
        inventory_item_id = item["inventory_item_id"]

        if not ObjectId.is_valid(inventory_item_id):
            raise ValueError("Invalid inventory item ID")

        inventory_item = db.inventory.find_one({
            "_id": ObjectId(inventory_item_id),
            "business_id": business_id,
            "is_active": True,
        })

        if not inventory_item:
            raise ValueError(
                f"Inventory item not found: {item['item_name']}"
            )

        item["item_name"] = inventory_item["name"]
        item["sku"] = inventory_item.get("sku", "")
        item["received_quantity"] = 0
        item["total"] = round(
            item["quantity"] * item["unit_cost"],
            2,
        )

        totals = calculate_purchase_totals(
        items,
        data.get("discount", 0),
        data.get("tax", 0),
        data.get("shipping_cost", 0),
    )

    currency = data.get("currency", "NPR")
    exchange_rate = (
        1.0
        if currency == "NPR"
        else float(data.get("exchange_rate", 1))
    )

    if exchange_rate <= 0:
        raise ValueError("Exchange rate must be greater than zero")

    npr_equivalent = round(
        totals["grand_total"] * exchange_rate,
        2,
    )

    now = datetime.now(timezone.utc)

    document = {
        "business_id": business_id,
        "purchase_number": generate_purchase_number(db, business_id),
        "supplier_id": ObjectId(supplier_id),
        "supplier_name": supplier["name"],
        "currency": currency,
        "exchange_rate": exchange_rate,
        "npr_equivalent": npr_equivalent,
        "purchase_date": data["purchase_date"].isoformat(),
        "expected_date": (
            data["expected_date"].isoformat()
            if data.get("expected_date")
            else None
        ),
        "items": items,
        **totals,
        "total_paid": 0,
        "outstanding": totals["grand_total"],
        "status": data.get("status", "Draft"),
        "payment_status": "Unpaid",
        "notes": data.get("notes", ""),
        "payments": [],
        "created_at": now,
        "updated_at": now,
    }

    result = db.purchases.insert_one(document)

    return db.purchases.find_one({
        "_id": result.inserted_id,
        "business_id": business_id,
    })


def get_purchases(
    db: Database,
    business_id: str,
    search: str = "",
    status: str | None = None,
):
    query = {"business_id": business_id}

    if status:
        query["status"] = status

    if search:
        query["$or"] = [
            {"purchase_number": {"$regex": search, "$options": "i"}},
            {"supplier_name": {"$regex": search, "$options": "i"}},
        ]

    return list(
        db.purchases.find(query).sort("created_at", -1)
    )


def get_purchase_by_id(
    db: Database,
    business_id: str,
    purchase_id: str,
):
    if not ObjectId.is_valid(purchase_id):
        return None

    return db.purchases.find_one({
        "_id": ObjectId(purchase_id),
        "business_id": business_id,
    })


def receive_purchase(
    db: Database,
    business_id: str,
    purchase_id: str,
    received_items: list[dict],
    notes: str = "",
):
    if not ObjectId.is_valid(purchase_id):
        raise ValueError("Invalid purchase ID")

    purchase_object_id = ObjectId(purchase_id)

    def transaction_operation(session):
        purchase = db.purchases.find_one(
            {
                "_id": purchase_object_id,
                "business_id": business_id,
            },
            session=session,
        )

        if not purchase:
            raise ValueError("Purchase not found")

        if purchase["status"] in ("Draft", "Cancelled", "Received"):
            raise ValueError(
                f"Cannot receive purchase with status {purchase['status']}"
            )

        for received in received_items:
            inventory_item_id = received["inventory_item_id"]
            quantity = received["quantity"]

            matching_item = next(
                (
                    item for item in purchase["items"]
                    if item["inventory_item_id"] == inventory_item_id
                ),
                None,
            )

            if not matching_item:
                raise ValueError(
                    "Inventory item is not part of this purchase"
                )

            remaining = (
                matching_item["quantity"]
                - matching_item["received_quantity"]
            )

            if quantity > remaining:
                raise ValueError(
                    f"Cannot receive {quantity}. Remaining quantity: {remaining}"
                )

            movement = create_stock_movement(
                db=db,
                business_id=business_id,
                item_id=inventory_item_id,
                movement_type="Stock In",
                quantity=quantity,
                reference=purchase["purchase_number"],
                session=session,
            )

            if not movement:
                raise ValueError(
                    f"Could not update inventory for {matching_item['item_name']}"
                )

            matching_item["received_quantity"] += quantity

        all_received = all(
            item["received_quantity"] == item["quantity"]
            for item in purchase["items"]
        )

        any_received = any(
            item["received_quantity"] > 0
            for item in purchase["items"]
        )

        new_status = (
            "Received" if all_received
            else "Partially Received" if any_received
            else "Ordered"
        )

        update_result = db.purchases.update_one(
            {
                "_id": purchase_object_id,
                "business_id": business_id,
            },
            {
                "$set": {
                    "items": purchase["items"],
                    "status": new_status,
                    "receiving_notes": notes,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
            session=session,
        )

        if update_result.matched_count == 0:
            raise ValueError("Purchase update failed")

        return db.purchases.find_one(
            {
                "_id": purchase_object_id,
                "business_id": business_id,
            },
            session=session,
        )

    with db.client.start_session() as session:
        return session.with_transaction(transaction_operation)


def record_purchase_payment(
    db: Database,
    business_id: str,
    purchase_id: str,
    payment_data: dict,
):
    if not ObjectId.is_valid(purchase_id):
        raise ValueError("Invalid purchase ID")

    purchase_object_id = ObjectId(purchase_id)
    amount = round(float(payment_data["amount"]), 2)

    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero")

    def transaction_operation(session):
        purchase = db.purchases.find_one(
            {
                "_id": purchase_object_id,
                "business_id": business_id,
            },
            session=session,
        )

        if not purchase:
            raise ValueError("Purchase not found")

        if purchase["status"] == "Cancelled":
            raise ValueError("Cannot pay for a cancelled purchase")

        outstanding = round(
            purchase["grand_total"] - purchase["total_paid"],
            2,
        )

        if amount > outstanding:
            raise ValueError(
                f"Payment exceeds outstanding balance of NPR {outstanding}"
            )

        new_total_paid = round(
            purchase["total_paid"] + amount,
            2,
        )

        new_outstanding = round(
            purchase["grand_total"] - new_total_paid,
            2,
        )

        if new_outstanding == 0:
            payment_status = "Paid"
        elif new_total_paid > 0:
            payment_status = "Partially Paid"
        else:
            payment_status = "Unpaid"

        payment = {
            "payment_id": str(ObjectId()),
            "amount": amount,
            "payment_date": payment_data["payment_date"].isoformat(),
            "payment_method": payment_data.get(
                "payment_method", "Cash"
            ),
            "reference": payment_data.get("reference", ""),
            "notes": payment_data.get("notes", ""),
            "created_at": datetime.now(timezone.utc),
        }

        result = db.purchases.update_one(
            {
                "_id": purchase_object_id,
                "business_id": business_id,
                "total_paid": purchase["total_paid"],
            },
            {
                "$push": {
                    "payments": payment,
                },
                "$set": {
                    "total_paid": new_total_paid,
                    "outstanding": new_outstanding,
                    "payment_status": payment_status,
                    "updated_at": datetime.now(timezone.utc),
                },
            },
            session=session,
        )

        if result.modified_count == 0:
            raise ValueError(
                "Payment could not be recorded. Please retry."
            )

        return db.purchases.find_one(
            {
                "_id": purchase_object_id,
                "business_id": business_id,
            },
            session=session,
        )

    with db.client.start_session() as session:
        return session.with_transaction(transaction_operation)

def update_purchase(
    db: Database,
    business_id: str,
    purchase_id: str,
    data: dict,
):
    if not ObjectId.is_valid(purchase_id):
        raise ValueError("Invalid purchase ID")

    purchase_object_id = ObjectId(purchase_id)

    purchase = db.purchases.find_one({
        "_id": purchase_object_id,
        "business_id": business_id,
    })

    if not purchase:
        raise ValueError("Purchase not found")

    if purchase["status"] not in ("Draft", "Ordered"):
        raise ValueError(
            f"Cannot edit purchase with status {purchase['status']}"
        )

    if purchase.get("total_paid", 0) > 0:
        raise ValueError(
            "Cannot edit a purchase after payments have been recorded"
        )

    if any(
        item.get("received_quantity", 0) > 0
        for item in purchase["items"]
    ):
        raise ValueError(
            "Cannot edit a purchase after goods have been received"
        )

    supplier_id = data["supplier_id"]

    if not ObjectId.is_valid(supplier_id):
        raise ValueError("Invalid supplier ID")

    supplier = db.suppliers.find_one({
        "_id": ObjectId(supplier_id),
        "business_id": business_id,
        "is_active": True,
    })

    if not supplier:
        raise ValueError("Active supplier not found")

    items = data["items"]

    for item in items:
        inventory_item_id = item["inventory_item_id"]

        if not ObjectId.is_valid(inventory_item_id):
            raise ValueError("Invalid inventory item ID")

        inventory_item = db.inventory.find_one({
            "_id": ObjectId(inventory_item_id),
            "business_id": business_id,
            "is_active": True,
        })

        if not inventory_item:
            raise ValueError(
                f"Inventory item not found: {item['item_name']}"
            )

        item["item_name"] = inventory_item["name"]
        item["sku"] = inventory_item.get("sku", "")
        item["received_quantity"] = 0
        item["total"] = round(
            item["quantity"] * item["unit_cost"],
            2,
        )

        totals = calculate_purchase_totals(
        items,
        data.get("discount", 0),
        data.get("tax", 0),
        data.get("shipping_cost", 0),
    )

    currency = data.get("currency", "NPR")
    exchange_rate = (
        1.0
        if currency == "NPR"
        else float(data.get("exchange_rate", 1))
    )

    if exchange_rate <= 0:
        raise ValueError("Exchange rate must be greater than zero")

    npr_equivalent = round(
        totals["grand_total"] * exchange_rate,
        2,
    )

    now = datetime.now(timezone.utc)

    update_result = db.purchases.update_one(
        {
            "_id": purchase_object_id,
            "business_id": business_id,
            "status": purchase["status"],
            "total_paid": 0,
            "updated_at": purchase["updated_at"],
            "items": {
                "$not": {
                    "$elemMatch": {
                        "received_quantity": {"$gt": 0}
                    }
                }
            },
        },
        {
            "$set": {
                "supplier_id": ObjectId(supplier_id),
                "supplier_name": supplier["name"],
                "currency": currency,
                "exchange_rate": exchange_rate,
                "npr_equivalent": npr_equivalent,
                "purchase_date": data["purchase_date"].isoformat(),
                "expected_date": (
                    data["expected_date"].isoformat()
                    if data.get("expected_date")
                    else None
                ),
                "items": items,
                **totals,
                "outstanding": totals["grand_total"],
                "payment_status": "Unpaid",
                "status": data["status"],
                "notes": data.get("notes", ""),
                "updated_at": now,
            }
        },
    )

    if update_result.matched_count == 0:
        raise ValueError(
            "Purchase changed during update. Please refresh and retry."
        )

    return db.purchases.find_one({
        "_id": purchase_object_id,
        "business_id": business_id,
    })

def cancel_purchase(
    db: Database,
    business_id: str,
    purchase_id: str,
):
    if not ObjectId.is_valid(purchase_id):
        raise ValueError("Invalid purchase ID")

    purchase_object_id = ObjectId(purchase_id)

    purchase = db.purchases.find_one({
        "_id": purchase_object_id,
        "business_id": business_id,
    })

    if not purchase:
        raise ValueError("Purchase not found")

    if purchase["status"] in ("Received", "Partially Received"):
        raise ValueError(
            "Cannot cancel a purchase after goods have been received"
        )

    if purchase["status"] == "Cancelled":
        raise ValueError("Purchase is already cancelled")

    if purchase.get("total_paid", 0) > 0:
        raise ValueError(
            "Cannot cancel a purchase after payments have been recorded"
        )

    result = db.purchases.update_one(
        {
            "_id": purchase_object_id,
            "business_id": business_id,
            "status": purchase["status"],
            "total_paid": 0,
            "updated_at": purchase["updated_at"],
        },
        {
            "$set": {
                "status": "Cancelled",
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    if result.matched_count == 0:
        raise ValueError(
            "Purchase changed during cancellation. Please refresh and retry."
        )

    return db.purchases.find_one({
        "_id": purchase_object_id,
        "business_id": business_id,
    })