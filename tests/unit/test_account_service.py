from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from ledger.application.account_service import AccountService
from ledger.application.ports import AbstractAccountRepository
from ledger.domain.enums import AccountType
from ledger.domain.exceptions import AccountNameTakenError, AccountNotFoundError
from ledger.domain.models import Account


class FakeAccountRepository(AbstractAccountRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, Account] = {}
        self._debit_totals: dict[UUID, Decimal] = {}
        self._credit_totals: dict[UUID, Decimal] = {}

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
        d = self._debit_totals.get(account_id, Decimal("0"))
        c = self._credit_totals.get(account_id, Decimal("0"))
        return d, c

    def get_all_with_totals(self) -> list[tuple[Account, Decimal, Decimal]]:
        return [
            (
                a,
                self._debit_totals.get(a.id, Decimal("0")),
                self._credit_totals.get(a.id, Decimal("0")),
            )
            for a in self._store.values()
        ]

    def seed_totals(self, account_id: UUID, debit: Decimal, credit: Decimal) -> None:
        self._debit_totals[account_id] = debit
        self._credit_totals[account_id] = credit


@pytest.fixture()
def repo() -> FakeAccountRepository:
    return FakeAccountRepository()


@pytest.fixture()
def service(repo: FakeAccountRepository) -> AccountService:
    return AccountService(repo)


class TestCreateAccount:
    def test_creates_account_with_zero_balance(self, service: AccountService) -> None:
        account = service.create_account("Cash", AccountType.ASSET)
        assert account.name == "Cash"
        assert account.type == AccountType.ASSET
        assert isinstance(account.id, UUID)

    def test_strips_whitespace_from_name(self, service: AccountService) -> None:
        account = service.create_account("  Revenue  ", AccountType.REVENUE)
        assert account.name == "Revenue"

    def test_raises_on_empty_name(self, service: AccountService) -> None:
        with pytest.raises(ValueError):
            service.create_account("   ", AccountType.ASSET)

    def test_raises_on_duplicate_name(self, service: AccountService) -> None:
        service.create_account("Cash", AccountType.ASSET)
        with pytest.raises(AccountNameTakenError):
            service.create_account("Cash", AccountType.EXPENSE)


class TestGetAccount:
    def test_get_existing_account(self, service: AccountService) -> None:
        created = service.create_account("Expenses", AccountType.EXPENSE)
        fetched = service.get_account(created.id)
        assert fetched.id == created.id

    def test_raises_on_missing_account(self, service: AccountService) -> None:
        with pytest.raises(AccountNotFoundError):
            service.get_account(uuid4())


class TestGetAccountWithBalance:
    def test_zero_balance_on_new_account(self, service: AccountService) -> None:
        account = service.create_account("Cash", AccountType.ASSET)
        result = service.get_account_with_balance(account.id)
        assert result.balance == Decimal("0")

    def test_asset_balance_reflects_debits_minus_credits(
        self, service: AccountService, repo: FakeAccountRepository
    ) -> None:
        account = service.create_account("Cash", AccountType.ASSET)
        repo.seed_totals(account.id, debit=Decimal("500"), credit=Decimal("200"))
        result = service.get_account_with_balance(account.id)
        assert result.balance == Decimal("300")

    def test_liability_balance_reflects_credits_minus_debits(
        self, service: AccountService, repo: FakeAccountRepository
    ) -> None:
        account = service.create_account("Loan", AccountType.LIABILITY)
        repo.seed_totals(account.id, debit=Decimal("100"), credit=Decimal("600"))
        result = service.get_account_with_balance(account.id)
        assert result.balance == Decimal("500")


class TestListAccountsWithBalances:
    def test_returns_all_accounts_with_balances(
        self, service: AccountService, repo: FakeAccountRepository
    ) -> None:
        cash = service.create_account("Cash", AccountType.ASSET)
        loan = service.create_account("Loan", AccountType.LIABILITY)
        repo.seed_totals(cash.id, Decimal("1000"), Decimal("200"))
        repo.seed_totals(loan.id, Decimal("0"), Decimal("500"))

        results = service.list_accounts_with_balances()
        balances = {r.name: r.balance for r in results}

        assert balances["Cash"] == Decimal("800")
        assert balances["Loan"] == Decimal("500")
