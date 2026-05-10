from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class OrderEvent(BaseModel):
    event_id: str
    user_id: str
    product_id: str
    product_name: str
    category: str
    quantity: int
    price: float
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ViewEvent(BaseModel):
    event_id: str
    user_id: str
    product_id: str
    product_name: str
    category: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class CartEvent(BaseModel):
    event_id: str
    user_id: str
    product_id: str
    action: str  # "add" | "remove"
    quantity: int
    price: float
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
