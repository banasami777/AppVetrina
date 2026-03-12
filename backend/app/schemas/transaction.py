import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TransactionSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    request_id: uuid.UUID
    user_id: uuid.UUID
    amount_cents: int
    currency: str
    stripe_payment_intent_id: str
    stripe_charge_id: str | None
    status: str
    refunded_at: datetime | None
    created_at: datetime


class TransactionCreateResponse(BaseModel):
    id: uuid.UUID
    amount_cents: int
    stripe_client_secret: str


class TransactionListResponse(BaseModel):
    items: list[TransactionSummaryResponse]
    total: int
