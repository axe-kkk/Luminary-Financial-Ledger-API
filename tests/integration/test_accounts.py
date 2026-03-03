from decimal import Decimal

import pytest
from fastapi.testclient import TestClient


class TestCreateAccount:
    def test_creates_account_returns_201(self, client: TestClient) -> None:
        resp = client.post("/api/accounts", json={"name": "Cash", "type": "ASSET"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Cash"
        assert data["type"] == "ASSET"
        assert data["balance"] == "0"
        assert "id" in data

    def test_all_account_types_accepted(self, client: TestClient) -> None:
        for account_type in ("ASSET", "LIABILITY", "REVENUE", "EXPENSE"):
            resp = client.post(
                "/api/accounts", json={"name": account_type, "type": account_type}
            )
            assert resp.status_code == 201, resp.text

    def test_duplicate_name_returns_409(self, client: TestClient) -> None:
        client.post("/api/accounts", json={"name": "Duplicate", "type": "ASSET"})
        resp = client.post("/api/accounts", json={"name": "Duplicate", "type": "EXPENSE"})
        assert resp.status_code == 409
        assert "already exists" in resp.json()["detail"]

    def test_empty_name_returns_422(self, client: TestClient) -> None:
        resp = client.post("/api/accounts", json={"name": "", "type": "ASSET"})
        assert resp.status_code == 422

    def test_whitespace_only_name_returns_400(self, client: TestClient) -> None:
        resp = client.post("/api/accounts", json={"name": "   ", "type": "ASSET"})
        assert resp.status_code == 400

    def test_invalid_type_returns_422(self, client: TestClient) -> None:
        resp = client.post("/api/accounts", json={"name": "X", "type": "INVALID"})
        assert resp.status_code == 422


class TestListAccounts:
    def test_returns_empty_list(self, client: TestClient) -> None:
        resp = client.get("/api/accounts")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_returns_created_accounts(self, client: TestClient) -> None:
        client.post("/api/accounts", json={"name": "Revenue", "type": "REVENUE"})
        client.post("/api/accounts", json={"name": "Expenses", "type": "EXPENSE"})
        resp = client.get("/api/accounts")
        assert resp.status_code == 200
        names = {a["name"] for a in resp.json()}
        assert {"Revenue", "Expenses"} == names

    def test_each_account_has_balance_field(self, client: TestClient) -> None:
        client.post("/api/accounts", json={"name": "Assets", "type": "ASSET"})
        resp = client.get("/api/accounts")
        assert all("balance" in a for a in resp.json())


class TestGetAccount:
    def test_get_existing_account(self, client: TestClient) -> None:
        create = client.post("/api/accounts", json={"name": "Savings", "type": "ASSET"})
        account_id = create.json()["id"]
        resp = client.get(f"/api/accounts/{account_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == account_id

    def test_get_nonexistent_account_returns_404(self, client: TestClient) -> None:
        resp = client.get("/api/accounts/00000000-0000-0000-0000-000000000000")
        assert resp.status_code == 404

    def test_balance_is_zero_on_new_account(self, client: TestClient) -> None:
        create = client.post("/api/accounts", json={"name": "Petty Cash", "type": "ASSET"})
        account_id = create.json()["id"]
        resp = client.get(f"/api/accounts/{account_id}")
        assert Decimal(resp.json()["balance"]) == Decimal("0")


class TestGetAccountTransactions:
    def test_returns_empty_list_for_new_account(self, client: TestClient) -> None:
        create = client.post("/api/accounts", json={"name": "Empty", "type": "ASSET"})
        account_id = create.json()["id"]
        resp = client.get(f"/api/accounts/{account_id}/transactions")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_returns_404_for_nonexistent_account(self, client: TestClient) -> None:
        resp = client.get("/api/accounts/00000000-0000-0000-0000-000000000001/transactions")
        assert resp.status_code == 404

    def test_returns_transactions_for_account(self, client: TestClient) -> None:
        cash = client.post("/api/accounts", json={"name": "Cash2", "type": "ASSET"}).json()
        rev = client.post("/api/accounts", json={"name": "Revenue2", "type": "REVENUE"}).json()

        client.post(
            "/api/transactions",
            json={
                "description": "Sale",
                "entries": [
                    {"accountId": cash["id"], "type": "DEBIT", "amount": "500"},
                    {"accountId": rev["id"], "type": "CREDIT", "amount": "500"},
                ],
            },
        )

        resp = client.get(f"/api/accounts/{cash['id']}/transactions")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["description"] == "Sale"
