from decimal import Decimal
from uuid import uuid4

import pytest

from ledger.domain.enums import AccountType, EntryType
from ledger.domain.models import Account, TransactionEntry


class TestAccountComputeBalance:
    def _account(self, account_type: AccountType) -> Account:
        return Account(id=uuid4(), name="Test", type=account_type)

    def test_asset_debit_increases_balance(self) -> None:
        account = self._account(AccountType.ASSET)
        assert account.compute_balance(Decimal("1000"), Decimal("300")) == Decimal("700")

    def test_asset_zero_activity(self) -> None:
        account = self._account(AccountType.ASSET)
        assert account.compute_balance(Decimal("0"), Decimal("0")) == Decimal("0")

    def test_asset_can_go_negative(self) -> None:
        account = self._account(AccountType.ASSET)
        assert account.compute_balance(Decimal("100"), Decimal("200")) == Decimal("-100")

    def test_liability_credit_increases_balance(self) -> None:
        account = self._account(AccountType.LIABILITY)
        assert account.compute_balance(Decimal("100"), Decimal("500")) == Decimal("400")

    def test_liability_zero_balance(self) -> None:
        account = self._account(AccountType.LIABILITY)
        assert account.compute_balance(Decimal("500"), Decimal("500")) == Decimal("0")

    def test_revenue_credit_increases_balance(self) -> None:
        account = self._account(AccountType.REVENUE)
        assert account.compute_balance(Decimal("0"), Decimal("1000")) == Decimal("1000")

    def test_expense_debit_increases_balance(self) -> None:
        account = self._account(AccountType.EXPENSE)
        assert account.compute_balance(Decimal("500"), Decimal("100")) == Decimal("400")

    def test_expense_zero_balance(self) -> None:
        account = self._account(AccountType.EXPENSE)
        assert account.compute_balance(Decimal("0"), Decimal("0")) == Decimal("0")

    @pytest.mark.parametrize(
        "account_type,debit,credit,expected",
        [
            (AccountType.ASSET, "200", "50", "150"),
            (AccountType.EXPENSE, "200", "50", "150"),
            (AccountType.LIABILITY, "50", "200", "150"),
            (AccountType.REVENUE, "50", "200", "150"),
        ],
    )
    def test_all_types_parametrized(
        self,
        account_type: AccountType,
        debit: str,
        credit: str,
        expected: str,
    ) -> None:
        account = self._account(account_type)
        result = account.compute_balance(Decimal(debit), Decimal(credit))
        assert result == Decimal(expected)


# TransactionEntry validation

class TestTransactionEntryValidation:
    def test_valid_entry_is_created(self) -> None:
        entry = TransactionEntry(
            id=uuid4(),
            account_id=uuid4(),
            entry_type=EntryType.DEBIT,
            amount=Decimal("100"),
        )
        assert entry.amount == Decimal("100")

    def test_rejects_zero_amount(self) -> None:
        with pytest.raises(Exception):
            TransactionEntry(
                id=uuid4(),
                account_id=uuid4(),
                entry_type=EntryType.DEBIT,
                amount=Decimal("0"),
            )

    def test_rejects_negative_amount(self) -> None:
        with pytest.raises(Exception):
            TransactionEntry(
                id=uuid4(),
                account_id=uuid4(),
                entry_type=EntryType.CREDIT,
                amount=Decimal("-50"),
            )

    def test_domain_models_are_immutable(self) -> None:
        account = Account(id=uuid4(), name="Cash", type=AccountType.ASSET)
        with pytest.raises(Exception):
            account.name = "Changed"
