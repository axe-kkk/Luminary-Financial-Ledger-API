from uuid import UUID


class LedgerError(Exception):
    """Base class for all domain errors."""


class AccountNotFoundError(LedgerError):
    def __init__(self, account_id: UUID) -> None:
        super().__init__(f"Account '{account_id}' not found.")
        self.account_id = account_id


class AccountNameTakenError(LedgerError):
    def __init__(self, name: str) -> None:
        super().__init__(f"An account named '{name}' already exists.")
        self.name = name


class TransactionNotFoundError(LedgerError):
    def __init__(self, transaction_id: UUID) -> None:
        super().__init__(f"Transaction '{transaction_id}' not found.")
        self.transaction_id = transaction_id


class InvalidTransactionError(LedgerError):
    """Raised when a transaction violates double-entry bookkeeping rules."""
