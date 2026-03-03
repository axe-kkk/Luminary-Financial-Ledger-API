from decimal import Decimal
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ledger.application.ports import AbstractAccountRepository
from ledger.domain.enums import AccountType, EntryType
from ledger.domain.models import Account
from ledger.infrastructure.models import AccountORM, TransactionEntryORM


def _to_domain(row: AccountORM) -> Account:
    return Account(id=row.id, name=row.name, type=AccountType(row.type))


class SqlAlchemyAccountRepository(AbstractAccountRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, account_id: UUID) -> Account | None:
        row = self._session.get(AccountORM, account_id)
        return _to_domain(row) if row else None

    def get_by_name(self, name: str) -> Account | None:
        row = self._session.execute(
            select(AccountORM).where(AccountORM.name == name)
        ).scalar_one_or_none()
        return _to_domain(row) if row else None

    def get_all(self) -> list[Account]:
        rows = self._session.execute(
            select(AccountORM).order_by(AccountORM.name)
        ).scalars().all()
        return [_to_domain(r) for r in rows]

    def save(self, account: Account) -> Account:
        row = self._session.get(AccountORM, account.id)
        if row is None:
            row = AccountORM(id=account.id, name=account.name, type=account.type.value)
            self._session.add(row)
        else:
            row.name = account.name
            row.type = account.type.value
        self._session.flush()
        return _to_domain(row)

    def get_debit_credit_totals(self, account_id: UUID) -> tuple[Decimal, Decimal]:
        """Single SQL query to fetch debit and credit sums for one account."""
        debit_sum = func.coalesce(
            func.sum(
                case((TransactionEntryORM.type == EntryType.DEBIT.value, TransactionEntryORM.amount), else_=Decimal(0))
            ),
            Decimal(0),
        )
        credit_sum = func.coalesce(
            func.sum(
                case((TransactionEntryORM.type == EntryType.CREDIT.value, TransactionEntryORM.amount), else_=Decimal(0))
            ),
            Decimal(0),
        )
        row = self._session.execute(
            select(debit_sum, credit_sum).where(
                TransactionEntryORM.account_id == account_id
            )
        ).one()
        return Decimal(str(row[0])), Decimal(str(row[1]))

    def get_all_with_totals(self) -> list[tuple[Account, Decimal, Decimal]]:
        """
        Efficient single-query JOIN to get all accounts with their debit/credit totals.
        The balance calculation (which side counts positive) is domain logic and happens
        in Account.compute_balance, keeping it out of the repository.
        """
        debit_sum = func.coalesce(
            func.sum(
                case(
                    (TransactionEntryORM.type == EntryType.DEBIT.value, TransactionEntryORM.amount),
                    else_=Decimal(0),
                )
            ),
            Decimal(0),
        ).label("debit_total")

        credit_sum = func.coalesce(
            func.sum(
                case(
                    (TransactionEntryORM.type == EntryType.CREDIT.value, TransactionEntryORM.amount),
                    else_=Decimal(0),
                )
            ),
            Decimal(0),
        ).label("credit_total")

        stmt = (
            select(AccountORM, debit_sum, credit_sum)
            .outerjoin(TransactionEntryORM, TransactionEntryORM.account_id == AccountORM.id)
            .group_by(AccountORM.id)
            .order_by(AccountORM.name)
        )

        rows = self._session.execute(stmt).all()
        return [
            (_to_domain(row.AccountORM), Decimal(str(row.debit_total)), Decimal(str(row.credit_total)))
            for row in rows
        ]
