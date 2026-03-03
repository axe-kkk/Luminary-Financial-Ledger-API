from fastapi import Request
from fastapi.responses import JSONResponse

from ledger.domain.exceptions import (
    AccountNameTakenError,
    AccountNotFoundError,
    InvalidTransactionError,
    TransactionNotFoundError,
)


async def account_not_found_handler(request: Request, exc: AccountNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


async def transaction_not_found_handler(
    request: Request, exc: TransactionNotFoundError
) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


async def account_name_taken_handler(
    request: Request, exc: AccountNameTakenError
) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


async def invalid_transaction_handler(
    request: Request, exc: InvalidTransactionError
) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})
