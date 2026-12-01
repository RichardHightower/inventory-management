"""
Tests for the report endpoints (quarterly and monthly trends).
"""
from collections import Counter

from mock_data import orders


class TestQuarterlyReports:
    """Test suite for /api/reports/quarterly."""

    def test_get_quarterly_reports(self, client):
        """Test the structure of the quarterly report."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert [q["quarter"] for q in data] == ["Q1-2025", "Q2-2025", "Q3-2025", "Q4-2025"]
        for quarter in data:
            for field in ("total_orders", "total_revenue", "avg_order_value",
                          "delivered_orders", "fulfilled_orders", "fulfillment_rate"):
                assert field in quarter

    def test_quarterly_totals_match_all_orders(self, client):
        """Test that the quarters together cover every order."""
        data = client.get("/api/reports/quarterly").json()
        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_fulfillment_rate_counts_shipped_orders(self, client):
        """Test that in-transit (Shipped) orders count as fulfilled."""
        data = client.get("/api/reports/quarterly").json()

        for quarter in data:
            q_orders = client.get(f"/api/orders?month={quarter['quarter']}").json()
            statuses = Counter(o["status"] for o in q_orders)
            fulfilled = statuses["Delivered"] + statuses["Shipped"]

            assert quarter["delivered_orders"] == statuses["Delivered"]
            assert quarter["fulfilled_orders"] == fulfilled
            assert quarter["fulfillment_rate"] == round(fulfilled / len(q_orders) * 100, 1)

    def test_q3_fulfillment_rate(self, client):
        """Test the Q3 rate that the Reports page showed as 54.8% (Delivered only)."""
        data = client.get("/api/reports/quarterly").json()
        q3 = next(q for q in data if q["quarter"] == "Q3-2025")
        assert q3["fulfillment_rate"] > 54.8

    def test_quarterly_respects_filters(self, client):
        """Test that the quarterly report applies the global filters."""
        response = client.get("/api/reports/quarterly?warehouse=Tokyo&category=Sensors")
        assert response.status_code == 200

        expected = client.get("/api/orders?warehouse=Tokyo&category=Sensors").json()
        assert sum(q["total_orders"] for q in response.json()) == len(expected)

    def test_quarterly_with_period_filter(self, client):
        """Test that a quarter period filter returns only that quarter."""
        data = client.get("/api/reports/quarterly?month=Q2-2025").json()
        assert [q["quarter"] for q in data] == ["Q2-2025"]

    def test_quarterly_with_status_filter(self, client):
        """Test that a status filter limits the counted orders."""
        data = client.get("/api/reports/quarterly?status=Backordered").json()
        for quarter in data:
            assert quarter["fulfillment_rate"] == 0.0


class TestMonthlyTrends:
    """Test suite for /api/reports/monthly-trends."""

    def test_get_monthly_trends(self, client):
        """Test the structure and order of the monthly trends."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        months = [m["month"] for m in data]
        assert months == sorted(months)
        assert sum(m["order_count"] for m in data) == len(orders)
        for month in data:
            assert "revenue" in month
            assert "delivered_count" in month

    def test_monthly_trends_with_month_filter(self, client):
        """Test that a single-month filter returns one month."""
        data = client.get("/api/reports/monthly-trends?month=2025-03").json()
        assert [m["month"] for m in data] == ["2025-03"]

    def test_monthly_trends_respects_filters(self, client):
        """Test that the warehouse filter limits the monthly trends."""
        data = client.get("/api/reports/monthly-trends?warehouse=London").json()
        expected = client.get("/api/orders?warehouse=London").json()
        assert sum(m["order_count"] for m in data) == len(expected)

    def test_all_filter_value_is_ignored(self, client):
        """Test that 'all' filter values return the full data set."""
        unfiltered = client.get("/api/reports/monthly-trends").json()
        all_values = client.get(
            "/api/reports/monthly-trends?warehouse=all&category=all&status=all&month=all"
        ).json()
        assert all_values == unfiltered
