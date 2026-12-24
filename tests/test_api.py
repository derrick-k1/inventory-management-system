"""Unit tests for the Flask inventory REST API."""

from unittest.mock import patch

import pytest

import app as api_module
from data import get_initial_inventory
from openfoodfacts import OpenFoodFactsAPIError, ProductNotFoundError


@pytest.fixture
def client():
    """Reset the in-memory inventory before each test and yield a test client."""
    api_module.inventory[:] = get_initial_inventory()
    api_module.app.config["TESTING"] = True
    with api_module.app.test_client() as test_client:
        yield test_client


def test_list_inventory(client):
    resp = client.get("/inventory")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] == 3
    assert data["items"][0]["product_name"] == "Organic Almond Milk"


def test_get_single_item_found(client):
    resp = client.get("/inventory/2")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["id"] == 2
    assert data["brands"] == "General Mills"


def test_get_single_item_not_found(client):
    resp = client.get("/inventory/999")
    assert resp.status_code == 404
    assert "error" in resp.get_json()


def test_create_item_manual(client):
    resp = client.post(
        "/inventory",
        json={"product_name": "Oat Milk", "brands": "Oatly", "price": 5.25, "stock": 12},
    )
    assert resp.status_code == 201
    item = resp.get_json()["item"]
    assert item["id"] == 4
    assert item["source"] == "manual"
    assert item["price"] == 5.25
    assert item["stock"] == 12


@patch("app.fetch_product_by_barcode")
def test_create_item_enriched_from_api(mock_fetch, client):
    mock_fetch.return_value = {
        "barcode": "0012345678905",
        "product_name": "Greek Yogurt",
        "brands": "Chobani",
        "ingredients_text": "Cultured nonfat milk.",
        "categories": "Dairy, Yogurt",
    }
    resp = client.post(
        "/inventory",
        json={"barcode": "0012345678905", "price": 3.99, "stock": 20, "enrich": True},
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["item"]["product_name"] == "Greek Yogurt"
    assert body["item"]["brands"] == "Chobani"
    assert body["item"]["source"] == "openfoodfacts"
    mock_fetch.assert_called_once_with("0012345678905")


@patch("app.fetch_product_by_barcode", side_effect=OpenFoodFactsAPIError("timeout"))
def test_create_item_enrich_failure_falls_back_with_warning(mock_fetch, client):
    resp = client.post(
        "/inventory",
        json={
            "barcode": "9999999999999",
            "product_name": "Local Honey",
            "price": 8.0,
            "stock": 5,
            "enrich": True,
        },
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["item"]["source"] == "manual"
    assert "warning" in body


def test_create_item_validation_errors(client):
    assert client.post("/inventory", json=[]).status_code == 400
    assert client.post("/inventory", json={"price": 2.0, "stock": 1}).status_code == 400
    assert client.post("/inventory", json={"product_name": "Milk", "price": -1, "stock": 1}).status_code == 400
    assert client.post("/inventory", json={"product_name": "Milk", "price": 2.0, "stock": "ten"}).status_code == 400
    assert client.post("/inventory", json={"product_name": "Milk", "price": 2.0, "stock": -3}).status_code == 400


def test_update_item_success(client):
    resp = client.patch("/inventory/1", json={"price": 5.5, "stock": 30})
    assert resp.status_code == 200
    item = resp.get_json()
    assert item["price"] == 5.5
    assert item["stock"] == 30


def test_update_item_errors(client):
    assert client.patch("/inventory/999", json={"stock": 10}).status_code == 404
    assert client.patch("/inventory/1", json={}).status_code == 400
    assert client.patch("/inventory/1", json={"unknown": "x"}).status_code == 400
    assert client.patch("/inventory/1", json={"price": -2}).status_code == 400
    assert client.patch("/inventory/1", json={"product_name": "   "}).status_code == 400


def test_delete_item_success_and_missing(client):
    resp = client.delete("/inventory/2")
    assert resp.status_code == 200
    assert resp.get_json()["item"]["id"] == 2
    assert client.get("/inventory/2").status_code == 404
    assert client.delete("/inventory/2").status_code == 404


def test_lookup_requires_query_param(client):
    resp = client.get("/inventory/lookup")
    assert resp.status_code == 400


@patch("app.fetch_product_by_barcode")
def test_lookup_by_barcode(mock_fetch, client):
    mock_fetch.return_value = {"barcode": "3017620422003", "product_name": "Nutella", "brands": "Ferrero"}
    resp = client.get("/inventory/lookup?barcode=3017620422003")
    assert resp.status_code == 200
    assert resp.get_json()["product"]["product_name"] == "Nutella"


@patch("app.search_products_by_name")
def test_lookup_by_name(mock_search, client):
    mock_search.return_value = [{"barcode": "111", "product_name": "Almond Butter", "brands": "Justin's"}]
    resp = client.get("/inventory/lookup?name=almond+butter")
    assert resp.status_code == 200
    assert resp.get_json()["count"] == 1


@patch("app.fetch_product_by_barcode", side_effect=ProductNotFoundError("not found"))
def test_lookup_not_found(mock_fetch, client):
    resp = client.get("/inventory/lookup?barcode=0000")
    assert resp.status_code == 404


@patch("app.fetch_product_by_barcode", side_effect=OpenFoodFactsAPIError("down"))
def test_lookup_api_failure(mock_fetch, client):
    resp = client.get("/inventory/lookup?barcode=3017620422003")
    assert resp.status_code == 502


def test_method_not_allowed_returns_json(client):
    resp = client.delete("/inventory")
    assert resp.status_code == 405
    assert "error" in resp.get_json()
