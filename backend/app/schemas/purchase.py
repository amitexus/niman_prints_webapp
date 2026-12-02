
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


PurchaseStatus = Literal[
    "Draft",
    "Ordered",
    "Partially Received",
    "Received",
    "Cancelled",
]

PurchasePaymentStatus = Literal[
    "Unpaid",
    "Partially Paid",
    "Paid",
]

PurchaseCurrency = Literal["NPR", "INR"]


class PurchaseItemCreate(BaseModel):
    inventory_item_id: str
    item_name: str = Field(min_length=2, max_length=150)
    sku: str = Field(default="", max_length=50)
    quantity: int = Field(gt=0)
    received_quantity: int = Field(default=0, ge=0)
    unit_cost: float = Field(ge=0)
    total: float = Field(ge=0)


class PurchaseCreate(BaseModel):
    supplier_id: str
    purchase_date: date
    expected_date: date | None = None
    currency: PurchaseCurrency = "NPR"
    exchange_rate: float = Field(default=1, gt=0)
    items: list[PurchaseItemCreate] = Field(min_length=1)

    subtotal: float = Field(ge=0)
    discount: float = Field(default=0, ge=0)
    tax: float = Field(default=0, ge=0)
    shipping_cost: float = Field(default=0, ge=0)
    grand_total: float = Field(ge=0)

    notes: str = Field(default="", max_length=1000)
    status: Literal["Draft", "Ordered"] = "Draft"

    @model_validator(mode="after")
    def validate_purchase(self):
        inventory_ids = [
            item.inventory_item_id for item in self.items
        ]

        if len(inventory_ids) != len(set(inventory_ids)):
            raise ValueError(
                "Duplicate inventory items are not allowed in a purchase"
            )

        for item in self.items:
            if item.received_quantity > item.quantity:
                raise ValueError(
                    "Received quantity cannot exceed ordered quantity"
                )

        return self


class PurchaseUpdate(BaseModel):
    supplier_id: str
    purchase_date: date
    expected_date: date | None = None
    currency: PurchaseCurrency = "NPR"
    exchange_rate: float = Field(default=1, gt=0)
    items: list[PurchaseItemCreate] = Field(min_length=1)

    subtotal: float = Field(ge=0)
    discount: float = Field(default=0, ge=0)
    tax: float = Field(default=0, ge=0)
    shipping_cost: float = Field(default=0, ge=0)
    grand_total: float = Field(ge=0)

    notes: str = Field(default="", max_length=1000)
    status: Literal["Draft", "Ordered"]
    @model_validator(mode="after")
    def validate_purchase(self):
        inventory_ids = [
            item.inventory_item_id for item in self.items
        ]

        if len(inventory_ids) != len(set(inventory_ids)):
            raise ValueError(
                "Duplicate inventory items are not allowed in a purchase"
            )

        return self


class PurchaseReceiveItem(BaseModel):
    inventory_item_id: str
    quantity: int = Field(gt=0)


class PurchaseReceive(BaseModel):
    items: list[PurchaseReceiveItem] = Field(min_length=1)
    notes: str = Field(default="", max_length=500)


class PurchasePaymentCreate(BaseModel):
    amount: float = Field(gt=0)
    payment_date: date
    payment_method: Literal[
        "Cash",
        "Bank Transfer",
        "eSewa",
        "Khalti",
        "Other",
    ] = "Cash"
    reference: str = Field(default="", max_length=150)
    notes: str = Field(default="", max_length=500)


class PurchaseResponse(BaseModel):
    id: str
    business_id: str
    purchase_number: str
    supplier_id: str
    supplier_name: str

    purchase_date: date
    expected_date: date | None = None
    
    currency: PurchaseCurrency = "NPR"
    exchange_rate: float = 1
    npr_equivalent: float = 0

    items: list[dict]

    subtotal: float
    discount: float
    tax: float
    shipping_cost: float
    grand_total: float

    total_paid: float
    outstanding: float

    status: PurchaseStatus
    payment_status: PurchasePaymentStatus

    notes: str
    payments: list[dict] = []

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(extra="ignore")
