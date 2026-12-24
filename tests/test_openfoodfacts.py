"""Unit tests for the OpenFoodFacts API client."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from openfoodfacts import (
    OpenFoodFactsAPIError,
    ProductNotFoundError,
    fetch_product_by_barcode,
    search_products_by_name,
)


def _mock_response(json_data, status_error=None):
    resp = MagicMock()
    resp.json.return_value = json_data
    if status_error:
        resp.raise_for_status.side_effect = status_error
    else:
        resp.raise_for_status.return_value = None
    return resp


@patch("openfoodfacts.requests.get")
def test_fetch_product_by_barcode_success(mock_get):
    mock_get.return_value = _mock_response(
        {
            "status": 1,
            "product": {
                "code": "0025293002500",
                "product_name": "Organic Almond Milk",
                "brands": "Silk",
                "ingredients_text": "Filtered water, almonds",
            },
        }
    )
    product = fetch_product_by_barcode("0025293002500")
    assert product["product_name"] == "Organic Almond Milk"
    assert product["brands"] == "Silk"
    assert product["barcode"] == "0025293002500"


@patch("openfoodfacts.requests.get")
def test_fetch_product_by_barcode_not_found(mock_get):
    mock_get.return_value = _mock_response({"status": 0})
    with pytest.raises(ProductNotFoundError):
        fetch_product_by_barcode("0000000000")


def test_fetch_product_by_barcode_empty():
    with pytest.raises(ValueError):
        fetch_product_by_barcode("   ")


@patch("openfoodfacts.requests.get", side_effect=requests.Timeout("timed out"))
def test_fetch_product_timeout_raises_api_error(mock_get):
    with pytest.raises(OpenFoodFactsAPIError):
        fetch_product_by_barcode("0025293002500")


@patch("openfoodfacts.requests.get")
def test_search_products_by_name_success(mock_get):
    mock_get.return_value = _mock_response(
        {
            "products": [
                {"code": "123", "product_name": "Almond Milk", "brands": "Blue Diamond"},
                {"code": "456", "product_name": "Vanilla Almond Milk", "brands": "Silk"},
            ]
        }
    )
    results = search_products_by_name("almond milk", page_size=2)
    assert len(results) == 2
    assert results[0]["brands"] == "Blue Diamond"


@patch("openfoodfacts.requests.get")
def test_search_products_by_name_empty_results(mock_get):
    mock_get.return_value = _mock_response({"products": []})
    with pytest.raises(ProductNotFoundError):
        search_products_by_name("nonexistent-snack-xyz")
