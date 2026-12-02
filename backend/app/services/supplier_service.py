
from datetime import datetime, timezone

from bson import ObjectId
from pymongo.database import Database


def serialize_supplier(document: dict) -> dict:
    document["id"] = str(document.pop("_id"))
    document["business_id"] = str(document["business_id"])
    return document


def create_supplier(
    db: Database,
    business_id: str,
    data: dict,
):
    now = datetime.now(timezone.utc)

    document = data.copy()
    document.update({
        "business_id": business_id,
        "created_at": now,
        "updated_at": now,
    })

    result = db.suppliers.insert_one(document)

    return db.suppliers.find_one({
        "_id": result.inserted_id,
        "business_id": business_id,
    })


def get_suppliers(
    db: Database,
    business_id: str,
    search: str = "",
    active_only: bool = True,
):
    query = {"business_id": business_id}

    if active_only:
        query["is_active"] = True

    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"contact_person": {"$regex": search, "$options": "i"}},
            {"phone": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}},
        ]

    return list(
        db.suppliers.find(query).sort("created_at", -1)
    )


def get_supplier_by_id(
    db: Database,
    business_id: str,
    supplier_id: str,
):
    if not ObjectId.is_valid(supplier_id):
        return None

    return db.suppliers.find_one({
        "_id": ObjectId(supplier_id),
        "business_id": business_id,
    })


def update_supplier(
    db: Database,
    business_id: str,
    supplier_id: str,
    data: dict,
):
    if not ObjectId.is_valid(supplier_id):
        return None

    updated_data = data.copy()
    updated_data["updated_at"] = datetime.now(timezone.utc)

    result = db.suppliers.update_one(
        {
            "_id": ObjectId(supplier_id),
            "business_id": business_id,
        },
        {"$set": updated_data},
    )

    if result.matched_count == 0:
        return None

    return get_supplier_by_id(
        db,
        business_id,
        supplier_id,
    )

def get_supplier_purchase_summary(
    db: Database,
    business_id: str,
    supplier_id: str,
):
    if not ObjectId.is_valid(supplier_id):
        return None

    supplier_object_id = ObjectId(supplier_id)

    supplier = db.suppliers.find_one({
        "_id": supplier_object_id,
        "business_id": business_id,
    })

    if not supplier:
        return None

    # Older purchases without an exchange_rate are treated as NPR.
    exchange_rate = {"$ifNull": ["$exchange_rate", 1]}

    summary = list(db.purchases.aggregate([
        {
            "$match": {
                "business_id": business_id,
                "supplier_id": supplier_object_id,
                "status": {"$ne": "Cancelled"},
            }
        },
        {
            "$group": {
                "_id": "$supplier_id",
                "total_purchases": {"$sum": 1},

                "total_purchased": {
                    "$sum": {
                        "$multiply": [
                            {"$ifNull": ["$grand_total", 0]},
                            exchange_rate,
                        ]
                    }
                },

                "total_paid": {
                    "$sum": {
                        "$multiply": [
                            {"$ifNull": ["$total_paid", 0]},
                            exchange_rate,
                        ]
                    }
                },

                "outstanding": {
                    "$sum": {
                        "$multiply": [
                            {"$ifNull": ["$outstanding", 0]},
                            exchange_rate,
                        ]
                    }
                },

                "unpaid_purchases": {
                    "$sum": {
                        "$cond": [
                            {"$gt": ["$outstanding", 0]},
                            1,
                            0,
                        ]
                    }
                },
            }
        },
    ]))

    if summary:
        result = summary[0]
    else:
        result = {
            "total_purchases": 0,
            "total_purchased": 0,
            "total_paid": 0,
            "outstanding": 0,
            "unpaid_purchases": 0,
        }

    return {
        "supplier_id": str(supplier_object_id),
        "supplier_name": supplier["name"],
        "total_purchases": result["total_purchases"],
        "total_purchased": round(result["total_purchased"], 2),
        "total_paid": round(result["total_paid"], 2),
        "outstanding": round(result["outstanding"], 2),
        "unpaid_purchases": result["unpaid_purchases"],
    }
