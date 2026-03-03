from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from ledger.domain.enums import AccountType, EntryType


class TransactionEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    account_id: UUID
    entry_type: EntryType
    amount: Decimal

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, v: Decimal) -> Decimal:
        if v <= Decimal("0"):
            raise ValueError("Entry amount must be positive.")
        return v


class Transaction(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    description: str
    timestamp: datetime
    entries: list[TransactionEntry] = []


class Account(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    name: str
    type: AccountType

    def compute_balance(self, debit_total: Decimal, credit_total: Decimal) -> Decimal:
        if self.type in (AccountType.ASSET, AccountType.EXPENSE):
            return debit_total - credit_total
        return credit_total - debit_total
