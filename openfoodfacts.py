"""Client helpers for fetching product metadata from the OpenFoodFacts API."""

import requests

PRODUCT_BY_BARCODE_URL = "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
SEARCH_BY_NAME_URL = "https://world.openfoodfacts.org/cgi/search.pl"
DEFAULT_TIMEOUT = 5
USER_AGENT = "RetailInventoryManagementSystem/1.0 (student-project)"


class OpenFoodFactsAPIError(Exception):
    """Raised when the OpenFoodFacts API cannot be reached or returns invalid data."""


class ProductNotFoundError(Exception):
    """Raised when no matching product exists in OpenFoodFacts."""


def _normalize_product(raw_product, fallback_barcode=""):
    """Extract a consistent subset of fields from a raw OpenFoodFacts product object."""
    return {
        "barcode": str(raw_product.get("code") or fallback_barcode).strip(),
        "product_name": (raw_product.get("product_name") or "").strip(),
        "brands": (raw_product.get("brands") or "").strip(),
        "ingredients_text": (raw_product.get("ingredients_text") or "").strip(),
        "categories": (raw_product.get("categories") or "").strip(),
        "image_url": (raw_product.get("image_url") or "").strip(),
    }


def _request_json(url, params=None, timeout=DEFAULT_TIMEOUT):
    """Execute a GET request to OpenFoodFacts and return parsed JSON."""
    try:
        response = requests.get(
            url,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
        )
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        raise OpenFoodFactsAPIError(f"OpenFoodFacts API request failed: {exc}") from exc


def fetch_product_by_barcode(barcode, timeout=DEFAULT_TIMEOUT):
    """Fetch a single product's details from OpenFoodFacts using its barcode."""
    clean_barcode = str(barcode).strip()
    if not clean_barcode:
        raise ValueError("Barcode must be a non-empty string.")

    url = PRODUCT_BY_BARCODE_URL.format(barcode=clean_barcode)
    payload = _request_json(url, timeout=timeout)

    if not isinstance(payload, dict) or payload.get("status") != 1 or not isinstance(payload.get("product"), dict):
        raise ProductNotFoundError(f"No OpenFoodFacts product found for barcode '{clean_barcode}'.")

    return _normalize_product(payload["product"], fallback_barcode=clean_barcode)


def search_products_by_name(name, page_size=5, timeout=DEFAULT_TIMEOUT):
    """Search OpenFoodFacts for products matching the given name."""
    clean_name = str(name).strip()
    if not clean_name:
        raise ValueError("Product name must be a non-empty string.")

    params = {
        "search_terms": clean_name,
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": page_size,
    }
    payload = _request_json(SEARCH_BY_NAME_URL, params=params, timeout=timeout)

    raw_products = payload.get("products") if isinstance(payload, dict) else None
    if not raw_products:
        raise ProductNotFoundError(f"No OpenFoodFacts products found matching '{clean_name}'.")

    return [_normalize_product(item) for item in raw_products if isinstance(item, dict)]
