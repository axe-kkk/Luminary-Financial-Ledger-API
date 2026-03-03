from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from ledger.application.ports import AbstractAccountRepository, AbstractTransactionRepository
from ledger.application.transaction_service import (
    CreateEntryCommand,
    CreateTransactionCommand,
    TransactionService,
)
from ledger.domain.enums import AccountType, EntryType
from ledger.domain.exceptions import AccountNotFoundError, InvalidTransactionError
from ledger.domain.models import Account, Transaction


# Fakes


class FakeAccountRepository(AbstractAccountRepository):
    def __init__(self, accounts: list[Account] | None = None) -> None:
        self._store: dict[UUID, Account] = {a.id: a for a in (accounts or [])}

    def get_by_id(self, account_id: UUID) -> Account | None:
        return self._store.get(account_id)

    def get_by_name(self, name: str) -> Account | None:
        return next((a for a in self._store.values() if a.name == name), None)

    def get_all(self) -> list[Account]:
        return list(self._store.values())

    def save(self, account: Account) -> Account:
        self._store[account.id] = account
        return account

    def get_debit_credit_totals(self, account_id: UUID) -> tuple[Decimal, Decimal]:
        return Decimal("0"), Decimal("0")

    def get_all_with_totals(self) -> list[tuple[Account, Decimal, Decimal]]:
        return []


class FakeTransactionRepository(AbstractTransactionRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, Transaction] = {}

    def get_by_id(self, transaction_id: UUID) -> Transaction | None:
        return self._store.get(transaction_id)

    def get_by_account_id(self, account_id: UUID) -> list[Transaction]:
        return [
            t for t in self._store.values()
            if any(e.account_id == account_id for e in t.entries)
        ]

    def save(self, transaction: Transaction) -> Transaction:
        self._store[transaction.id] = transaction
        return transaction


@pytest.fixture()
def cash_id() -> UUID:
    return uuid4()


@pytest.fixture()
def supplies_id() -> UUID:
    return uuid4()


@pytest.fixture()
def service(cash_id: UUID, supplies_id: UUID) -> TransactionService:
    accounts = [
        Account(id=cash_id, name="Cash", type=AccountType.ASSET),
        Account(id=supplies_id, name="Supplies", type=AccountType.EXPENSE),
    ]
    return TransactionService(
        account_repo=FakeAccountRepository(accounts),
        transaction_repo=FakeTransactionRepository(),
    )


def _entry(account_id: UUID, entry_type: EntryType, amount: str = "100") -> CreateEntryCommand:
    return CreateEntryCommand(account_id=account_id, entry_type=entry_type, amount=Decimal(amount))


def _balanced_cmd(
    debit_account: UUID,
    credit_account: UUID,
    amount: str = "100",
) -> CreateTransactionCommand:
    return CreateTransactionCommand(
        description="Test transaction",
        timestamp=None,
        entries=[
            _entry(debit_account, EntryType.DEBIT, amount),
            _entry(credit_account, EntryType.CREDIT, amount),
        ],
    )


class TestCreateTransaction:
    def test_creates_balanced_transaction(
        self, service: TransactionService, cash_id: UUID, supplies_id: UUID
    ) -> None:
        cmd = _balanced_cmd(debit_account=supplies_id, credit_account=cash_id)
        t = service.create_transaction(cmd)
        assert len(t.entries) == 2
        assert t.description == "Test transaction"

    def test_timestamp_defaults_to_now_when_not_provided(
        self, service: TransactionService, cash_id: UUID, supplies_id: UUID
    ) -> None:
        cmd = _balanced_cmd(debit_account=supplies_id, credit_account=cash_id)
        t = service.create_transaction(cmd)
        assert t.timestamp is not None
        assert t.timestamp.tzinfo is not None

    def test_multiple_debit_and_credit_entries(
        self, service: TransactionService, cash_id: UUID, supplies_id: UUID
    ) -> None:
        cmd = CreateTransactionCommand(
            description="Split payment",
            timestamp=None,
            entries=[
                _entry(supplies_id, EntryType.DEBIT, "60"),
                _entry(supplies_id, EntryType.DEBIT, "40"),
                _entry(cash_id, EntryType.CREDIT, "100"),
            ],
        )
        t = service.create_transaction(cmd)
        assert len(t.entries) == 3


# Validation error tests

class TestTransactionValidation:
    def test_rejects_single_entry(
        self, service: TransactionService, cash_id: UUID
    ) -> None:
        cmd = CreateTransactionCommand(
            description="Solo",
            timestamp=None,
            entries=[_entry(cash_id, EntryType.DEBIT)],
        )
        with pytest.raises(InvalidTransactionError, match="at least 2 entries"):
            service.create_transaction(cmd)

    def test_rejects_all_debits(
        self, service: TransactionService, cash_id: UUID, supplies_id: UUID
    ) -> None:
        cmd = CreateTransactionCommand(
            description="No credit",
            timestamp=None,
            entries=[
                _entry(cash_id, EntryType.DEBIT, "50"),
                _entry(supplies_id, EntryType.DEBIT, "50"),
            ],
        )
        with pytest.raises(InvalidTransactionError, match="CREDIT"):
            service.create_transaction(cmd)

    def test_rejects_all_credits(
        self, service: TransactionService, cash_id: UUID, supplies_id: UUID
    ) -> None:
        cmd = CreateTransactionCommand(
            description="No debit",
            timestamp=None,
            entries=[
                _entry(cash_id, EntryType.CREDIT, "50"),
                _entry(supplies_id, EntryType.CREDIT, "50"),
            ],
        )
        with pytest.raises(InvalidTransactionError, match="DEBIT"):
            service.create_transaction(cmd)

    def test_rejects_unbalanced_transaction(
        self, service: TransactionService, cash_id: UUID, supplies_id: UUID
    ) -> None:
        cmd = CreateTransactionCommand(
            description="Unbalanced",
            timestamp=None,
            entries=[
                _entry(supplies_id, EntryType.DEBIT, "100"),
                _entry(cash_id, EntryType.CREDIT, "99"),
            ],
        )
        with pytest.raises(InvalidTransactionError, match="equal"):
            service.create_transaction(cmd)

    def test_rejects_zero_amount(
        self, service: TransactionService, cash_id: UUID, supplies_id: UUID
    ) -> None:
        cmd = CreateTransactionCommand(
            description="Zero",
            timestamp=None,
            entries=[
                _entry(supplies_id, EntryType.DEBIT, "0"),
                _entry(cash_id, EntryType.CREDIT, "0"),
            ],
        )
        with pytest.raises(InvalidTransactionError, match="positive"):
            service.create_transaction(cmd)

    def test_rejects_negative_amount(
        self, service: TransactionService, cash_id: UUID, supplies_id: UUID
    ) -> None:
        cmd = CreateTransactionCommand(
            description="Negative",
            timestamp=None,
            entries=[
                _entry(supplies_id, EntryType.DEBIT, "-50"),
                _entry(cash_id, EntryType.CREDIT, "-50"),
            ],
        )
        with pytest.raises(InvalidTransactionError, match="positive"):
            service.create_transaction(cmd)

    def test_rejects_nonexistent_account(
        self, service: TransactionService, cash_id: UUID
    ) -> None:
        unknown = uuid4()
        cmd = _balanced_cmd(debit_account=unknown, credit_account=cash_id)
        with pytest.raises(AccountNotFoundError):
            service.create_transaction(cmd)
