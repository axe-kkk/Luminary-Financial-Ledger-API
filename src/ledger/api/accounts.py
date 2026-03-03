from uuid import UUID

from fastapi import APIRouter, Depends, status

from ledger.api.dependencies import get_account_service, get_transaction_service
from ledger.api.schemas import AccountResponse, CreateAccountRequest, TransactionResponse
from ledger.application.account_service import AccountService
from ledger.application.transaction_service import TransactionService

router = APIRouter(prefix="/accounts", tags=["Accounts"])


@router.post(
    "",
    response_model=AccountResponse,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
)
def create_account(
    body: CreateAccountRequest,
    service: AccountService = Depends(get_account_service),
) -> AccountResponse:
    account = service.create_account(name=body.name, account_type=body.type)
    return AccountResponse(
        id=account.id,
        name=account.name,
        type=account.type,
        balance=service.get_account_with_balance(account.id).balance,
    )


@router.get(
    "",
    response_model=list[AccountResponse],
    response_model_by_alias=True,
    summary="List all accounts with current balances",
)
def list_accounts(
    service: AccountService = Depends(get_account_service),
) -> list[AccountResponse]:
    accounts = service.list_accounts_with_balances()
    return [
        AccountResponse(id=a.id, name=a.name, type=a.type, balance=a.balance)
        for a in accounts
    ]


@router.get(
    "/{account_id}",
    response_model=AccountResponse,
    response_model_by_alias=True,
    summary="Get a single account with its current balance",
)
def get_account(
    account_id: UUID,
    service: AccountService = Depends(get_account_service),
) -> AccountResponse:
    a = service.get_account_with_balance(account_id)
    return AccountResponse(id=a.id, name=a.name, type=a.type, balance=a.balance)


@router.get(
    "/{account_id}/transactions",
    response_model=list[TransactionResponse],
    response_model_by_alias=True,
    summary="List all transactions that affect an account",
)
def get_account_transactions(
    account_id: UUID,
    transaction_service: TransactionService = Depends(get_transaction_service),
) -> list[TransactionResponse]:
    transactions = transaction_service.list_transactions_for_account(account_id)
    return [
        TransactionResponse(
            id=t.id,
            description=t.description,
            timestamp=t.timestamp,
            entries=[
                {"id": e.id, "account_id": e.account_id, "type": e.entry_type, "amount": e.amount}
                for e in t.entries
            ],
        )
        for t in transactions
    ]
