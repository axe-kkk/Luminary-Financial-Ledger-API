from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

from ledger.domain.enums import AccountType, EntryType


class _CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


class CreateAccountRequest(_CamelModel):
    name: str = Field(min_length=1, max_length=255)
    type: AccountType


class AccountResponse(_CamelModel):
    id: UUID
    name: str
    type: AccountType
    balance: Decimal


class CreateEntryRequest(_CamelModel):
    account_id: UUID
    type: EntryType
    amount: Decimal = Field(gt=Decimal("0"), decimal_places=6)

    @field_validator("amount", mode="before")
    @classmethod
    def coerce_to_decimal(cls, v: object) -> Decimal:
        return Decimal(str(v))


class TransactionEntryResponse(_CamelModel):
    id: UUID
    account_id: UUID
    type: EntryType
    amount: Decimal


class CreateTransactionRequest(_CamelModel):
    description: str = Field(min_length=1, max_length=500)
    timestamp: datetime | None = None
    entries: list[CreateEntryRequest] = Field(min_length=2)


class TransactionResponse(_CamelModel):
    id: UUID
    description: str
    timestamp: datetime
    entries: list[TransactionEntryResponse]
