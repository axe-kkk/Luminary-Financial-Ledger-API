from abc import ABC, abstractmethod
from decimal import Decimal
from uuid import UUID

from ledger.domain.models import Account, Transaction


class AbstractAccountRepository(ABC):
    @abstractmethod
    def get_by_id(self, account_id: UUID) -> Account | None: ...

    @abstractmethod
    def get_by_name(self, name: str) -> Account | None: ...

    @abstractmethod
    def get_all(self) -> list[Account]: ...

    @abstractmethod
    def save(self, account: Account) -> Account: ...

    @abstractmethod
    def get_debit_credit_totals(self, account_id: UUID) -> tuple[Decimal, Decimal]:
        ...

    @abstractmethod
    def get_all_with_totals(self) -> list[tuple[Account, Decimal, Decimal]]:
        ...


class AbstractTransactionRepository(ABC):
    @abstractmethod
    def get_by_id(self, transaction_id: UUID) -> Transaction | None: ...

    @abstractmethod
    def get_by_account_id(self, account_id: UUID) -> list[Transaction]: ...

    @abstractmethod
    def save(self, transaction: Transaction) -> Transaction: ...
