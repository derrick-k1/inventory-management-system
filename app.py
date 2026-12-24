"""Flask REST API for the retail inventory management system."""

from flask import Flask, jsonify, request

from data import get_initial_inventory
from openfoodfacts import (
    OpenFoodFactsAPIError,
    ProductNotFoundError,
    fetch_product_by_barcode,
    search_products_by_name,
)

app = Flask(__name__)

# Simulated in-memory database array
inventory = get_initial_inventory()


def find_item(item_id):
    """Return the inventory dictionary with matching id, or None."""
    return next((item for item in inventory if item["id"] == item_id), None)


def _validate_price(value):
    """Validate and coerce a price to a non-negative float rounded to 2 decimals."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None, "Field 'price' must be a number."
    if value < 0:
        return None, "Field 'price' cannot be negative."
    return round(float(value), 2), None


def _validate_stock(value):
    """Validate that stock is a non-negative integer."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None, "Field 'stock' must be an integer."
    if value < 0:
        return None, "Field 'stock' cannot be negative."
    return value, None


def _enrich_from_api(barcode="", product_name=""):
    """Fetch supplemental OpenFoodFacts details; returns (details_dict, warning_message)."""
    try:
        if barcode:
            return fetch_product_by_barcode(barcode), None
        if product_name:
            matches = search_products_by_name(product_name, page_size=1)
            return matches[0], None
    except (ProductNotFoundError, OpenFoodFactsAPIError, ValueError) as exc:
        return None, str(exc)
    return None, None


# GET /inventory - Fetch all inventory items
@app.route("/inventory", methods=["GET"])
def list_inventory():
    return jsonify({"count": len(inventory), "items": inventory}), 200


# GET /inventory/lookup - Query OpenFoodFacts API by barcode or product name
@app.route("/inventory/lookup", methods=["GET"])
def lookup_external_product():
    barcode = (request.args.get("barcode") or "").strip()
    name = (request.args.get("name") or "").strip()

    if not barcode and not name:
        return jsonify({"error": "Provide either 'barcode' or 'name' as a query parameter."}), 400

    try:
        if barcode:
            product = fetch_product_by_barcode(barcode)
            return jsonify({"status": 1, "product": product}), 200
        products = search_products_by_name(name)
        return jsonify({"status": 1, "count": len(products), "products": products}), 200
    except ProductNotFoundError as exc:
        return jsonify({"status": 0, "error": str(exc)}), 404
    except OpenFoodFactsAPIError as exc:
        return jsonify({"status": 0, "error": str(exc)}), 502


# GET /inventory/<id> - Fetch a single inventory item
@app.route("/inventory/<int:item_id>", methods=["GET"])
def get_item(item_id):
    item = find_item(item_id)
    if item is None:
        return jsonify({"error": f"Inventory item with id {item_id} not found."}), 404
    return jsonify(item), 200


# POST /inventory - Add a new inventory item (optionally enriched via OpenFoodFacts)
@app.route("/inventory", methods=["POST"])
def create_item():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object."}), 400

    barcode = str(data.get("barcode") or "").strip()
    product_name = str(data.get("product_name") or "").strip()
    brands = str(data.get("brands") or "").strip()
    ingredients_text = str(data.get("ingredients_text") or "").strip()
    categories = str(data.get("categories") or "").strip()
    enrich = bool(data.get("enrich", False))

    warning = None
    source = "manual"
    if enrich:
        api_product, warning = _enrich_from_api(barcode=barcode, product_name=product_name)
        if api_product:
            source = "openfoodfacts"
            barcode = barcode or api_product.get("barcode", "")
            product_name = product_name or api_product.get("product_name", "")
            brands = brands or api_product.get("brands", "")
            ingredients_text = ingredients_text or api_product.get("ingredients_text", "")
            categories = categories or api_product.get("categories", "")

    if not product_name:
        return jsonify({"error": "Field 'product_name' is required (or provide a valid barcode with enrich=true)."}), 400

    if "price" not in data:
        return jsonify({"error": "Field 'price' is required."}), 400
    price, err = _validate_price(data["price"])
    if err:
        return jsonify({"error": err}), 400

    if "stock" not in data:
        return jsonify({"error": "Field 'stock' is required."}), 400
    stock, err = _validate_stock(data["stock"])
    if err:
        return jsonify({"error": err}), 400

    # Derive ID from current max so deleting items never causes duplicate IDs
    next_id = max((item["id"] for item in inventory), default=0) + 1
    new_item = {
        "id": next_id,
        "barcode": barcode,
        "product_name": product_name,
        "brands": brands,
        "ingredients_text": ingredients_text,
        "categories": categories,
        "price": price,
        "stock": stock,
        "source": source,
    }
    inventory.append(new_item)

    response_body = {"item": new_item}
    if warning:
        response_body["warning"] = warning
    return jsonify(response_body), 201


# PATCH /inventory/<id> - Update fields on an existing inventory item
@app.route("/inventory/<int:item_id>", methods=["PATCH"])
def update_item(item_id):
    item = find_item(item_id)
    if item is None:
        return jsonify({"error": f"Inventory item with id {item_id} not found."}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Request body must be a non-empty JSON object."}), 400

    updates = {}
    if "price" in data:
        price, err = _validate_price(data["price"])
        if err:
            return jsonify({"error": err}), 400
        updates["price"] = price

    if "stock" in data:
        stock, err = _validate_stock(data["stock"])
        if err:
            return jsonify({"error": err}), 400
        updates["stock"] = stock

    for field in ("product_name", "brands", "ingredients_text", "categories", "barcode"):
        if field in data:
            if not isinstance(data[field], str):
                return jsonify({"error": f"Field '{field}' must be a string."}), 400
            cleaned = data[field].strip()
            if field == "product_name" and not cleaned:
                return jsonify({"error": "Field 'product_name' cannot be empty."}), 400
            updates[field] = cleaned

    if not updates:
        return jsonify({"error": "No valid updatable fields provided."}), 400

    item.update(updates)
    return jsonify(item), 200


# DELETE /inventory/<id> - Remove an inventory item
@app.route("/inventory/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    item = find_item(item_id)
    if item is None:
        return jsonify({"error": f"Inventory item with id {item_id} not found."}), 404

    inventory.remove(item)
    return jsonify({"message": f"Inventory item {item_id} deleted successfully.", "item": item}), 200


@app.errorhandler(404)
def handle_not_found(_error):
    return jsonify({"error": "Resource not found."}), 404


@app.errorhandler(405)
def handle_method_not_allowed(_error):
    return jsonify({"error": "Method not allowed for this route."}), 405


if __name__ == "__main__":
    app.run(debug=True)
