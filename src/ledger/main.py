from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ledger.api import accounts, transactions
from ledger.api.error_handlers import (
    account_name_taken_handler,
    account_not_found_handler,
    invalid_transaction_handler,
    transaction_not_found_handler,
    value_error_handler,
)
from ledger.domain.exceptions import (
    AccountNameTakenError,
    AccountNotFoundError,
    InvalidTransactionError,
    TransactionNotFoundError,
)

app = FastAPI(
    title="Luminary Financial Ledger API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AccountNotFoundError, account_not_found_handler)  # type: ignore[arg-type]
app.add_exception_handler(TransactionNotFoundError, transaction_not_found_handler)  # type: ignore[arg-type]
app.add_exception_handler(AccountNameTakenError, account_name_taken_handler)  # type: ignore[arg-type]
app.add_exception_handler(InvalidTransactionError, invalid_transaction_handler)  # type: ignore[arg-type]
app.add_exception_handler(ValueError, value_error_handler)  # type: ignore[arg-type]

app.include_router(accounts.router, prefix="/api")
app.include_router(transactions.router, prefix="/api")


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
