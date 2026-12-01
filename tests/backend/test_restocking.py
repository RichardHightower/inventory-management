"""
Tests for restocking API endpoints.
"""
from datetime import date, timedelta

import pytest

from mock_data import restock_orders


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Reset the in-memory order list, because module-level lists leak between tests."""
    restock_orders.clear()
    yield
    restock_orders.clear()


class TestRestockingEndpoints:
    """Test suite for restock recommendation and restock order endpoints."""

    def test_demand_forecasts_include_cost_and_lead_time(self, client):
        """Test that demand forecasts carry unit cost and lead time."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for item in response.json():
            assert isinstance(item["unit_cost"], (int, float))
            assert isinstance(item["lead_time_days"], int)
            assert item["unit_cost"] > 0
            assert item["lead_time_days"] > 0

    @pytest.mark.parametrize("budget", [0, 50, 500, 1000, 2500, 5000, 9000, 100000])
    def test_recommendation_total_within_budget(self, client, budget):
        """Test that the recommended total never exceeds the budget."""
        response = client.get(f"/api/restock/recommendations?budget={budget}")
        assert response.status_code == 200

        data = response.json()
        line_sum = sum(item["line_total"] for item in data["items"])
        assert data["total_cost"] <= budget
        assert abs(data["total_cost"] - line_sum) < 0.01
        assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_recommendation_line_totals_calculation(self, client):
        """Test that each line total is quantity times unit cost."""
        data = client.get("/api/restock/recommendations?budget=100000").json()

        for item in data["items"]:
            assert item["quantity"] > 0
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_max_budget_selects_every_restockable_item(self, client):
        """Test that a budget of max_budget selects every item with a demand gap."""
        max_budget = client.get("/api/restock/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restock/recommendations?budget={max_budget}").json()

        demand = client.get("/api/demand").json()
        restockable = {d["item_sku"] for d in demand if d["forecasted_demand"] > d["current_demand"]}
        assert {item["item_sku"] for item in data["items"]} == restockable
        assert abs(data["total_cost"] - max_budget) < 0.01

    def test_increasing_trend_items_come_first(self, client):
        """Test that items with an increasing trend come before other items."""
        data = client.get("/api/restock/recommendations?budget=100000").json()
        trends = [item["trend"] for item in data["items"]]

        assert trends[0] == "increasing"
        first_other = next(i for i, t in enumerate(trends) if t != "increasing")
        assert all(t != "increasing" for t in trends[first_other:])

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget is a validation error."""
        response = client.get("/api/restock/recommendations?budget=-1")
        assert response.status_code == 422

    def test_infinite_budget_rejected(self, client):
        """Test that an infinite budget is a validation error, not a server error."""
        # ponytail: a raw `{"budget": Infinity}` POST body still returns 500, because
        # FastAPI's default 422 handler cannot serialize the echoed inf. Browsers send
        # Infinity as null, so only hand-written requests hit it. Add a custom
        # RequestValidationError handler if that matters.
        assert client.get("/api/restock/recommendations?budget=inf").status_code == 422

    def test_create_order_zero_budget_rejected(self, client):
        """Test that a zero budget order is a validation error."""
        response = client.post("/api/restock-orders", json={"budget": 0})
        assert response.status_code == 422

    def test_create_order_budget_too_small(self, client):
        """Test that a budget too small for any item returns 400."""
        response = client.post("/api/restock-orders", json={"budget": 10})
        assert response.status_code == 400
        assert "detail" in response.json()
        assert restock_orders == []

    def test_create_order(self, client):
        """Test that a submitted order has the right totals and lead time."""
        response = client.post("/api/restock-orders", json={"budget": 5000})
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["budget"] == 5000
        assert order["total_cost"] <= 5000
        assert len(order["items"]) > 0
        assert order["lead_time_days"] == max(item["lead_time_days"] for item in order["items"])
        expected = (date.today() + timedelta(days=order["lead_time_days"])).isoformat()
        assert order["expected_delivery"] == expected

    def test_get_restock_orders_newest_first(self, client):
        """Test that submitted orders are listed, newest first."""
        assert client.get("/api/restock-orders").json() == []

        first = client.post("/api/restock-orders", json={"budget": 1000}).json()
        second = client.post("/api/restock-orders", json={"budget": 2000}).json()

        data = client.get("/api/restock-orders").json()
        assert [o["id"] for o in data] == [second["id"], first["id"]]
