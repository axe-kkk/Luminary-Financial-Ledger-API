from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from ledger.application.account_service import AccountService
from ledger.application.transaction_service import TransactionService
from ledger.infrastructure.database import get_session
from ledger.infrastructure.repositories.account_repository import SqlAlchemyAccountRepository
from ledger.infrastructure.repositories.transaction_repository import SqlAlchemyTransactionRepository


def get_account_repo(
    session: Session = Depends(get_session),
) -> SqlAlchemyAccountRepository:
    return SqlAlchemyAccountRepository(session)


def get_transaction_repo(
    session: Session = Depends(get_session),
) -> SqlAlchemyTransactionRepository:
    return SqlAlchemyTransactionRepository(session)


def get_account_service(
    account_repo: SqlAlchemyAccountRepository = Depends(get_account_repo),
) -> AccountService:
    return AccountService(account_repo)


def get_transaction_service(
    account_repo: SqlAlchemyAccountRepository = Depends(get_account_repo),
    transaction_repo: SqlAlchemyTransactionRepository = Depends(get_transaction_repo),
) -> TransactionService:
    return TransactionService(account_repo, transaction_repo)
