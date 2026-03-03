from decimal import Decimal

import pytest
from fastapi.testclient import TestClient


def create_account(client: TestClient, name: str, account_type: str) -> str:
    resp = client.post("/api/accounts", json={"name": name, "type": account_type})
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def get_balance(client: TestClient, account_id: str) -> Decimal:
    resp = client.get(f"/api/accounts/{account_id}")
    assert resp.status_code == 200
    return Decimal(resp.json()["balance"])


class TestCreateTransaction:
    def test_creates_balanced_transaction_returns_201(self, client: TestClient) -> None:
        cash = create_account(client, "Cash", "ASSET")
        supplies = create_account(client, "Supplies", "EXPENSE")

        resp = client.post(
            "/api/transactions",
            json={
                "description": "Purchase office supplies",
                "entries": [
                    {"accountId": supplies, "type": "DEBIT", "amount": "100.00"},
                    {"accountId": cash, "type": "CREDIT", "amount": "100.00"},
                ],
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["description"] == "Purchase office supplies"
        assert len(data["entries"]) == 2
        assert "id" in data
        assert "timestamp" in data

    def test_timestamp_accepted_in_request(self, client: TestClient) -> None:
        cash = create_account(client, "CashTS", "ASSET")
        rev = create_account(client, "RevenueTS", "REVENUE")

        resp = client.post(
            "/api/transactions",
            json={
                "description": "Timestamped sale",
                "timestamp": "2024-01-15T10:30:00",
                "entries": [
                    {"accountId": cash, "type": "DEBIT", "amount": "200"},
                    {"accountId": rev, "type": "CREDIT", "amount": "200"},
                ],
            },
        )
        assert resp.status_code == 201

    def test_multi_entry_balanced_transaction(self, client: TestClient) -> None:
        cash = create_account(client, "CashMulti", "ASSET")
        supplies = create_account(client, "SuppliesMulti", "EXPENSE")
        rev = create_account(client, "RevenueMulti", "REVENUE")

        resp = client.post(
            "/api/transactions",
            json={
                "description": "Multi-entry",
                "entries": [
                    {"accountId": supplies, "type": "DEBIT", "amount": "60"},
                    {"accountId": supplies, "type": "DEBIT", "amount": "40"},
                    {"accountId": cash, "type": "CREDIT", "amount": "100"},
                ],
            },
        )
        assert resp.status_code == 201

    def test_camel_case_field_names_accepted(self, client: TestClient) -> None:
        cash = create_account(client, "CashCamel", "ASSET")
        rev = create_account(client, "RevenueCamel", "REVENUE")

        resp = client.post(
            "/api/transactions",
            json={
                "description": "Camel test",
                "entries": [
                    {"accountId": cash, "type": "DEBIT", "amount": "50"},
                    {"accountId": rev, "type": "CREDIT", "amount": "50"},
                ],
            },
        )
        assert resp.status_code == 201


# Validation error scenarios

class TestTransactionValidation:
    def test_rejects_single_entry_returns_400(self, client: TestClient) -> None:
        cash = create_account(client, "CashSingle", "ASSET")
        resp = client.post(
            "/api/transactions",
            json={
                "description": "Solo",
                "entries": [{"accountId": cash, "type": "DEBIT", "amount": "100"}],
            },
        )
        assert resp.status_code == 422

    def test_rejects_unbalanced_transaction_returns_400(self, client: TestClient) -> None:
        cash = create_account(client, "CashUnbal", "ASSET")
        exp = create_account(client, "ExpUnbal", "EXPENSE")
        resp = client.post(
            "/api/transactions",
            json={
                "description": "Unbalanced",
                "entries": [
                    {"accountId": exp, "type": "DEBIT", "amount": "100"},
                    {"accountId": cash, "type": "CREDIT", "amount": "99"},
                ],
            },
        )
        assert resp.status_code == 400
        assert "equal" in resp.json()["detail"]

    def test_rejects_all_debits_returns_400(self, client: TestClient) -> None:
        cash = create_account(client, "CashDebit", "ASSET")
        exp = create_account(client, "ExpDebit", "EXPENSE")
        resp = client.post(
            "/api/transactions",
            json={
                "description": "All debit",
                "entries": [
                    {"accountId": exp, "type": "DEBIT", "amount": "50"},
                    {"accountId": cash, "type": "DEBIT", "amount": "50"},
                ],
            },
        )
        assert resp.status_code == 400

    def test_rejects_nonexistent_account_returns_404(self, client: TestClient) -> None:
        cash = create_account(client, "CashExist", "ASSET")
        resp = client.post(
            "/api/transactions",
            json={
                "description": "Missing account",
                "entries": [
                    {"accountId": "00000000-0000-0000-0000-000000000000", "type": "DEBIT", "amount": "100"},
                    {"accountId": cash, "type": "CREDIT", "amount": "100"},
                ],
            },
        )
        assert resp.status_code == 404

    def test_rejects_zero_amount_returns_422(self, client: TestClient) -> None:
        cash = create_account(client, "CashZero", "ASSET")
        exp = create_account(client, "ExpZero", "EXPENSE")
        resp = client.post(
            "/api/transactions",
            json={
                "description": "Zero",
                "entries": [
                    {"accountId": exp, "type": "DEBIT", "amount": "0"},
                    {"accountId": cash, "type": "CREDIT", "amount": "0"},
                ],
            },
        )
        assert resp.status_code == 422

    def test_empty_description_returns_422(self, client: TestClient) -> None:
        cash = create_account(client, "CashDesc", "ASSET")
        exp = create_account(client, "ExpDesc", "EXPENSE")
        resp = client.post(
            "/api/transactions",
            json={
                "description": "",
                "entries": [
                    {"accountId": exp, "type": "DEBIT", "amount": "10"},
                    {"accountId": cash, "type": "CREDIT", "amount": "10"},
                ],
            },
        )
        assert resp.status_code == 422


class TestGetTransaction:
    def test_get_existing_transaction(self, client: TestClient) -> None:
        cash = create_account(client, "CashGet", "ASSET")
        rev = create_account(client, "RevGet", "REVENUE")
        created = client.post(
            "/api/transactions",
            json={
                "description": "Sale",
                "entries": [
                    {"accountId": cash, "type": "DEBIT", "amount": "300"},
                    {"accountId": rev, "type": "CREDIT", "amount": "300"},
                ],
            },
        ).json()

        resp = client.get(f"/api/transactions/{created['id']}")
        assert resp.status_code == 200
        assert resp.json()["id"] == created["id"]

    def test_get_nonexistent_transaction_returns_404(self, client: TestClient) -> None:
        resp = client.get("/api/transactions/00000000-0000-0000-0000-000000000000")
        assert resp.status_code == 404


class TestBalanceCalculation:
    def test_asset_account_balance_after_transactions(self, client: TestClient) -> None:
        cash = create_account(client, "CashBal", "ASSET")
        rev = create_account(client, "RevBal", "REVENUE")
        exp = create_account(client, "ExpBal", "EXPENSE")

        client.post(
            "/api/transactions",
            json={
                "description": "Revenue",
                "entries": [
                    {"accountId": cash, "type": "DEBIT", "amount": "1000"},
                    {"accountId": rev, "type": "CREDIT", "amount": "1000"},
                ],
            },
        )

        client.post(
            "/api/transactions",
            json={
                "description": "Expense",
                "entries": [
                    {"accountId": exp, "type": "DEBIT", "amount": "300"},
                    {"accountId": cash, "type": "CREDIT", "amount": "300"},
                ],
            },
        )

        assert get_balance(client, cash) == Decimal("700")
        assert get_balance(client, rev) == Decimal("1000")
        assert get_balance(client, exp) == Decimal("300")

    def test_liability_account_balance(self, client: TestClient) -> None:
        cash = create_account(client, "CashLoan", "ASSET")
        loan = create_account(client, "LoanBal", "LIABILITY")

        client.post(
            "/api/transactions",
            json={
                "description": "Borrow",
                "entries": [
                    {"accountId": cash, "type": "DEBIT", "amount": "500"},
                    {"accountId": loan, "type": "CREDIT", "amount": "500"},
                ],
            },
        )

        client.post(
            "/api/transactions",
            json={
                "description": "Repay",
                "entries": [
                    {"accountId": loan, "type": "DEBIT", "amount": "200"},
                    {"accountId": cash, "type": "CREDIT", "amount": "200"},
                ],
            },
        )

        assert get_balance(client, loan) == Decimal("300")
        assert get_balance(client, cash) == Decimal("300")

    def test_double_entry_symmetry(self, client: TestClient) -> None:
        cash = create_account(client, "CashSym", "ASSET")
        rev = create_account(client, "RevSym", "REVENUE")
        exp = create_account(client, "ExpSym", "EXPENSE")

        client.post(
            "/api/transactions",
            json={
                "description": "Earn revenue",
                "entries": [
                    {"accountId": cash, "type": "DEBIT", "amount": "800"},
                    {"accountId": rev, "type": "CREDIT", "amount": "800"},
                ],
            },
        )
        client.post(
            "/api/transactions",
            json={
                "description": "Pay expenses",
                "entries": [
                    {"accountId": exp, "type": "DEBIT", "amount": "200"},
                    {"accountId": cash, "type": "CREDIT", "amount": "200"},
                ],
            },
        )

        cash_bal = get_balance(client, cash)
        rev_bal = get_balance(client, rev)
        exp_bal = get_balance(client, exp)

        assert cash_bal == Decimal("600")
        assert rev_bal == Decimal("800")
        assert exp_bal == Decimal("200")
