from uuid import UUID

from fastapi import APIRouter, Depends, status

from ledger.api.dependencies import get_transaction_service
from ledger.api.schemas import CreateTransactionRequest, TransactionEntryResponse, TransactionResponse
from ledger.application.transaction_service import CreateEntryCommand, CreateTransactionCommand, TransactionService

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post(
    "",
    response_model=TransactionResponse,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Create a balanced double-entry transaction",
)
def create_transaction(
    body: CreateTransactionRequest,
    service: TransactionService = Depends(get_transaction_service),
) -> TransactionResponse:
    cmd = CreateTransactionCommand(
        description=body.description,
        timestamp=body.timestamp,
        entries=[
            CreateEntryCommand(
                account_id=e.account_id,
                entry_type=e.type,
                amount=e.amount,
            )
            for e in body.entries
        ],
    )
    transaction = service.create_transaction(cmd)
    return _to_response(transaction)


@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse,
    response_model_by_alias=True,
    summary="Get a transaction by ID",
)
def get_transaction(
    transaction_id: UUID,
    service: TransactionService = Depends(get_transaction_service),
) -> TransactionResponse:
    transaction = service.get_transaction(transaction_id)
    return _to_response(transaction)


def _to_response(transaction: object) -> TransactionResponse:  # type: ignore[return]
    from ledger.domain.models import Transaction

    assert isinstance(transaction, Transaction)
    return TransactionResponse(
        id=transaction.id,
        description=transaction.description,
        timestamp=transaction.timestamp,
        entries=[
            TransactionEntryResponse(
                id=e.id,
                account_id=e.account_id,
                type=e.entry_type,
                amount=e.amount,
            )
            for e in transaction.entries
        ],
    )
