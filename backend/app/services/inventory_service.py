
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.database import Database


def serialize_inventory_item(document: dict) -> dict:
    document["id"] = str(document.pop("_id"))
    document["business_id"] = str(document["business_id"])
    return document


def serialize_stock_movement(document: dict) -> dict:
    document["id"] = str(document.pop("_id"))
    document["business_id"] = str(document["business_id"])
    document["item_id"] = str(document["item_id"])
    return document


def create_inventory_item(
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

    result = db.inventory.insert_one(document)

    return db.inventory.find_one({
        "_id": result.inserted_id,
        "business_id": business_id,
    })




def create_stock_movement(
    db: Database,
    business_id: str,
    item_id: str,
    movement_type: str,
    quantity: int,
    reference: str,
    session=None,
):
    if not ObjectId.is_valid(item_id):
        raise ValueError("Invalid inventory item ID")

    item_object_id = ObjectId(item_id)
    now = datetime.now(timezone.utc)

    if movement_type == "Stock In":
        stock_update = {
            "$inc": {"stock": quantity},
            "$set": {"updated_at": now},
        }

    elif movement_type == "Stock Out":
        stock_update = {
            "$inc": {"stock": -quantity},
            "$set": {"updated_at": now},
        }

    elif movement_type == "Adjustment":
        stock_update = {
            "$set": {
                "stock": quantity,
                "updated_at": now,
            }
        }

    else:
        raise ValueError("Invalid stock movement type")

    query = {
        "_id": item_object_id,
        "business_id": business_id,
        "is_active": True,
    }

    if movement_type == "Stock Out":
        query["stock"] = {"$gte": quantity}

    def transaction_operation(active_session):
        updated_item = db.inventory.find_one_and_update(
            query,
            stock_update,
            return_document=ReturnDocument.AFTER,
            session=active_session,
        )

        if not updated_item:
            return None

        movement = {
            "business_id": business_id,
            "item_id": item_object_id,
            "item_name": updated_item["name"],
            "type": movement_type,
            "quantity": quantity,
            "date": datetime.now(timezone.utc),
            "reference": reference,
        }

        result = db.stock_movements.insert_one(
            movement,
            session=active_session,
        )

        return db.stock_movements.find_one(
            {
                "_id": result.inserted_id,
                "business_id": business_id,
            },
            session=active_session,
        )

    # Reuse an existing transaction when supplied.
    if session is not None:
        return transaction_operation(session)

    # Otherwise, create a transaction for manual stock movements.
    with db.client.start_session() as new_session:
        return new_session.with_transaction(transaction_operation)
