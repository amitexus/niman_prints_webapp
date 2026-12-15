
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


FinanceTransactionType = Literal["Income", "Expense"]

FinanceCategory = Literal[
    "Sales",
    "Product Cost",
    "Advertising",
    "Packaging",
    "Delivery",
    "Salary",
    "Rent",
    "Utilities",
    "Equipment",
    "EMI",
    "Other",
]

FinanceCurrency = Literal["NPR", "INR"]

FinancePaymentMethod = Literal[
    "Cash",
    "Bank",
    "Bank Transfer",
    "eSewa",
    "Khalti",
    "Other",
]


class FinanceTransactionCreate(BaseModel):
    date: date
    description: str = Field(min_length=2, max_length=200)

    type: FinanceTransactionType
    category: FinanceCategory

    amount: float = Field(gt=0)
    currency: FinanceCurrency = "NPR"
    exchange_rate: float = Field(default=1, gt=0)

    payment_method: FinancePaymentMethod = "Cash"

    reference: str = Field(default="", max_length=150)
    notes: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def validate_exchange_rate(self):
        if self.currency == "NPR" and self.exchange_rate != 1:
            raise ValueError(
                "NPR transactions must have an exchange rate of 1"
            )
        return self


class FinanceTransactionUpdate(FinanceTransactionCreate):
    pass


class FinanceTransactionResponse(BaseModel):
    id: str
    business_id: str

    date: date
    description: str

    type: FinanceTransactionType
    category: FinanceCategory

    amount: float
    currency: FinanceCurrency
    exchange_rate: float
    npr_equivalent: float

    payment_method: FinancePaymentMethod

    reference: str = ""
    notes: str = ""

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(extra="ignore")
