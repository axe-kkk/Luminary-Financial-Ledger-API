from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ledger.application.ports import AbstractTransactionRepository
from ledger.domain.enums import EntryType
from ledger.domain.models import Transaction, TransactionEntry
from ledger.infrastructure.models import TransactionEntryORM, TransactionORM


def _entry_to_domain(row: TransactionEntryORM) -> TransactionEntry:
    return TransactionEntry(
        id=row.id,
        account_id=row.account_id,
        entry_type=EntryType(row.type),
        amount=row.amount,
    )


def _to_domain(row: TransactionORM) -> Transaction:
    return Transaction(
        id=row.id,
        description=row.description,
        timestamp=row.timestamp,
        entries=[_entry_to_domain(e) for e in row.entries],
    )


class SqlAlchemyTransactionRepository(AbstractTransactionRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, transaction_id: UUID) -> Transaction | None:
        row = self._session.execute(
            select(TransactionORM)
            .where(TransactionORM.id == transaction_id)
            .options(selectinload(TransactionORM.entries))
        ).scalar_one_or_none()
        return _to_domain(row) if row else None

    def get_by_account_id(self, account_id: UUID) -> list[Transaction]:
        rows = self._session.execute(
            select(TransactionORM)
            .join(TransactionEntryORM, TransactionEntryORM.transaction_id == TransactionORM.id)
            .where(TransactionEntryORM.account_id == account_id)
            .options(selectinload(TransactionORM.entries))
            .distinct()
            .order_by(TransactionORM.timestamp.desc())
        ).scalars().all()
        return [_to_domain(r) for r in rows]

    def save(self, transaction: Transaction) -> Transaction:
        row = TransactionORM(
            id=transaction.id,
            description=transaction.description,
            timestamp=transaction.timestamp,
            entries=[
                TransactionEntryORM(
                    id=entry.id,
                    account_id=entry.account_id,
                    type=entry.entry_type.value,
                    amount=entry.amount,
                )
                for entry in transaction.entries
            ],
        )
        self._session.add(row)
        self._session.flush()
        return _to_domain(row)
