from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict

from ledger.application.ports import AbstractAccountRepository, AbstractTransactionRepository
from ledger.domain.enums import EntryType
from ledger.domain.exceptions import AccountNotFoundError, InvalidTransactionError, TransactionNotFoundError
from ledger.domain.models import Transaction, TransactionEntry


class CreateEntryCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    account_id: UUID
    entry_type: EntryType
    amount: Decimal


class CreateTransactionCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    description: str
    timestamp: datetime | None = None
    entries: list[CreateEntryCommand]


class TransactionService:
    def __init__(
        self,
        account_repo: AbstractAccountRepository,
        transaction_repo: AbstractTransactionRepository,
    ) -> None:
        self._account_repo = account_repo
        self._transaction_repo = transaction_repo

    def create_transaction(self, cmd: CreateTransactionCommand) -> Transaction:
        self._validate_entries(cmd.entries)
        self._assert_accounts_exist(cmd.entries)

        entries = [
            TransactionEntry(
                id=uuid4(),
                account_id=e.account_id,
                entry_type=e.entry_type,
                amount=e.amount,
            )
            for e in cmd.entries
        ]

        transaction = Transaction(
            id=uuid4(),
            description=cmd.description.strip(),
            timestamp=cmd.timestamp or datetime.now(tz=timezone.utc),
            entries=entries,
        )
        return self._transaction_repo.save(transaction)

    def get_transaction(self, transaction_id: UUID) -> Transaction:
        transaction = self._transaction_repo.get_by_id(transaction_id)
        if transaction is None:
            raise TransactionNotFoundError(transaction_id)
        return transaction

    def list_transactions_for_account(self, account_id: UUID) -> list[Transaction]:
        if self._account_repo.get_by_id(account_id) is None:
            raise AccountNotFoundError(account_id)
        return self._transaction_repo.get_by_account_id(account_id)

    @staticmethod
    def _validate_entries(entries: list[CreateEntryCommand]) -> None:
        if len(entries) < 2:
            raise InvalidTransactionError("A transaction must have at least 2 entries.")

        debits = [e for e in entries if e.entry_type == EntryType.DEBIT]
        credits = [e for e in entries if e.entry_type == EntryType.CREDIT]

        if not debits:
            raise InvalidTransactionError("A transaction must have at least one DEBIT entry.")
        if not credits:
            raise InvalidTransactionError("A transaction must have at least one CREDIT entry.")

        for entry in entries:
            if entry.amount <= Decimal("0"):
                raise InvalidTransactionError(
                    f"Entry amount must be positive; got {entry.amount}."
                )

        total_debits = sum(e.amount for e in debits)
        total_credits = sum(e.amount for e in credits)

        if total_debits != total_credits:
            raise InvalidTransactionError(
                f"Total debits ({total_debits}) must equal total credits ({total_credits})."
            )

    def _assert_accounts_exist(self, entries: list[CreateEntryCommand]) -> None:
        seen: set[UUID] = set()
        for entry in entries:
            if entry.account_id in seen:
                continue
            seen.add(entry.account_id)
            if self._account_repo.get_by_id(entry.account_id) is None:
                raise AccountNotFoundError(entry.account_id)
