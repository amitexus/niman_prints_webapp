
from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    EmailStr,
    field_validator,
)

SupplierCountry = Literal["Nepal", "India"]
SupplierCurrency = Literal["NPR", "INR"]


class SupplierBase(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    contact_person: str = Field(default="", max_length=150)
    phone: str = Field(default="", max_length=30)
    email: EmailStr | None = None
    address: str = Field(default="", max_length=300)
    country: SupplierCountry = "Nepal"
    currency: SupplierCurrency = "NPR"
    category: str = Field(default="General", max_length=100)
    opening_balance: float = Field(default=0, ge=0)
    pan_vat: str = Field(default="", max_length=50)
    notes: str = Field(default="", max_length=1000)

    @field_validator("email", mode="before")
    @classmethod
    def empty_email_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value


class SupplierCreate(SupplierBase):
    is_active: bool = True


class SupplierUpdate(SupplierBase):
    is_active: bool = True


class SupplierResponse(BaseModel):
    id: str
    business_id: str
    name: str
    contact_person: str
    phone: str
    email: str | None = None
    address: str
    country: SupplierCountry = "Nepal"
    currency: SupplierCurrency = "NPR"
    category: str = "General"
    opening_balance: float = 0
    pan_vat: str = ""
    notes: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(extra="ignore")
