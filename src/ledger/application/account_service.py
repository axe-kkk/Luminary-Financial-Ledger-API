from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict

from ledger.application.ports import AbstractAccountRepository
from ledger.domain.enums import AccountType
from ledger.domain.exceptions import AccountNameTakenError, AccountNotFoundError
from ledger.domain.models import Account


class AccountWithBalance(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    name: str
    type: AccountType
    balance: Decimal


class AccountService:
    def __init__(self, account_repo: AbstractAccountRepository) -> None:
        self._repo = account_repo

    def create_account(self, name: str, account_type: AccountType) -> Account:
        name = name.strip()
        if not name:
            raise ValueError("Account name cannot be empty.")

        if self._repo.get_by_name(name) is not None:
            raise AccountNameTakenError(name)

        account = Account(id=uuid4(), name=name, type=account_type)
        return self._repo.save(account)

    def get_account(self, account_id: UUID) -> Account:
        account = self._repo.get_by_id(account_id)
        if account is None:
            raise AccountNotFoundError(account_id)
        return account

    def get_account_with_balance(self, account_id: UUID) -> AccountWithBalance:
        account = self.get_account(account_id)
        debit_total, credit_total = self._repo.get_debit_credit_totals(account_id)
        balance = account.compute_balance(debit_total, credit_total)
        return AccountWithBalance(
            id=account.id,
            name=account.name,
            type=account.type,
            balance=balance,
        )

    def list_accounts_with_balances(self) -> list[AccountWithBalance]:
        rows = self._repo.get_all_with_totals()
        return [
            AccountWithBalance(
                id=account.id,
                name=account.name,
                type=account.type,
                balance=account.compute_balance(debit_total, credit_total),
            )
            for account, debit_total, credit_total in rows
        ]
