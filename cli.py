"""Command-line interface for interacting with the Inventory Management Flask API."""

import argparse
import sys

import requests

DEFAULT_BASE_URL = "http://localhost:5000"
DEFAULT_TIMEOUT = 5


def _call_api(method, base_url, path, json_body=None, params=None):
    """Send an HTTP request to the inventory API and return (status_code, payload)."""
    url = f"{base_url.rstrip('/')}{path}"
    try:
        response = requests.request(
            method,
            url,
            json=json_body,
            params=params,
            timeout=DEFAULT_TIMEOUT,
        )
        try:
            payload = response.json()
        except ValueError:
            payload = {"error": response.text or "Invalid JSON response from server."}
        return response.status_code, payload
    except requests.RequestException as exc:
        print(f"Error: Could not connect to API at {base_url}: {exc}", file=sys.stderr)
        return None, None


def _format_item(item):
    """Format an inventory item dictionary for readable terminal output."""
    return (
        f"[{item['id']}] {item['product_name']} ({item.get('brands') or 'N/A'}) | "
        f"${item['price']:.2f} | Stock: {item['stock']} | Barcode: {item.get('barcode') or 'N/A'}"
    )


def cmd_list(base_url):
    status, data = _call_api("GET", base_url, "/inventory")
    if status != 200:
        if data:
            print(f"Error ({status}): {data.get('error', data)}", file=sys.stderr)
        return 1
    items = data.get("items", [])
    if not items:
        print("Inventory is empty.")
        return 0
    for item in items:
        print(_format_item(item))
    return 0


def cmd_view(base_url, item_id):
    status, data = _call_api("GET", base_url, f"/inventory/{item_id}")
    if status != 200:
        if data:
            print(f"Error ({status}): {data.get('error', data)}", file=sys.stderr)
        return 1
    print(_format_item(data))
    print(f"Categories:  {data.get('categories') or 'N/A'}")
    print(f"Ingredients: {data.get('ingredients_text') or 'N/A'}")
    print(f"Source:      {data.get('source', 'manual')}")
    return 0


def cmd_add(base_url, product_name, price, stock, barcode="", brands="", ingredients="", enrich=False):
    if price < 0 or stock < 0:
        print("Error: Price and stock must be non-negative.", file=sys.stderr)
        return 1
    if not product_name and not (enrich and barcode):
        print("Error: Provide --name (or --barcode with --enrich).", file=sys.stderr)
        return 1

    body = {
        "product_name": product_name,
        "brands": brands,
        "barcode": barcode,
        "ingredients_text": ingredients,
        "price": price,
        "stock": stock,
        "enrich": enrich,
    }
    status, data = _call_api("POST", base_url, "/inventory", json_body=body)
    if status != 201:
        if data:
            print(f"Error ({status}): {data.get('error', data)}", file=sys.stderr)
        return 1
    print("Added item:")
    print(_format_item(data["item"]))
    if data.get("warning"):
        print(f"Warning: {data['warning']}")
    return 0


def cmd_update(base_url, item_id, price=None, stock=None, product_name=None, brands=None, ingredients=None):
    payload = {}
    if price is not None:
        if price < 0:
            print("Error: Price cannot be negative.", file=sys.stderr)
            return 1
        payload["price"] = price
    if stock is not None:
        if stock < 0:
            print("Error: Stock cannot be negative.", file=sys.stderr)
            return 1
        payload["stock"] = stock
    if product_name is not None:
        payload["product_name"] = product_name
    if brands is not None:
        payload["brands"] = brands
    if ingredients is not None:
        payload["ingredients_text"] = ingredients

    if not payload:
        print("Error: Specify at least one field to update (--price, --stock, --name, --brand, --ingredients).", file=sys.stderr)
        return 1

    status, data = _call_api("PATCH", base_url, f"/inventory/{item_id}", json_body=payload)
    if status != 200:
        if data:
            print(f"Error ({status}): {data.get('error', data)}", file=sys.stderr)
        return 1
    print("Updated item:")
    print(_format_item(data))
    return 0


def cmd_delete(base_url, item_id):
    status, data = _call_api("DELETE", base_url, f"/inventory/{item_id}")
    if status != 200:
        if data:
            print(f"Error ({status}): {data.get('error', data)}", file=sys.stderr)
        return 1
    print(data.get("message", f"Deleted item {item_id}."))
    return 0


def cmd_lookup(base_url, barcode=None, name=None):
    if not barcode and not name:
        print("Error: Provide either --barcode or --name for lookup.", file=sys.stderr)
        return 1

    params = {"barcode": barcode} if barcode else {"name": name}
    status, data = _call_api("GET", base_url, "/inventory/lookup", params=params)
    if status != 200:
        if data:
            print(f"Error ({status}): {data.get('error', data)}", file=sys.stderr)
        return 1

    if "product" in data:
        products = [data["product"]]
    else:
        products = data.get("products", [])

    for product in products:
        print(
            f"- {product.get('product_name') or 'Unknown'} "
            f"({product.get('brands') or 'N/A'}) | Barcode: {product.get('barcode') or 'N/A'}"
        )
        if product.get("ingredients_text"):
            print(f"  Ingredients: {product['ingredients_text']}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="Retail Inventory Management CLI")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Base URL of the Flask API.")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("list", help="List all inventory items.")

    view_p = subparsers.add_parser("view", help="View details for a single inventory item.")
    view_p.add_argument("id", type=int, help="Inventory item ID.")

    add_p = subparsers.add_parser("add", help="Add a new inventory item.")
    add_p.add_argument("--name", default="", help="Product name.")
    add_p.add_argument("--brand", default="", help="Brand name.")
    add_p.add_argument("--barcode", default="", help="Product barcode.")
    add_p.add_argument("--ingredients", default="", help="Product ingredients.")
    add_p.add_argument("--price", type=float, required=True, help="Unit price.")
    add_p.add_argument("--stock", type=int, required=True, help="Stock quantity.")
    add_p.add_argument("--enrich", action="store_true", help="Fetch missing details from OpenFoodFacts.")

    upd_p = subparsers.add_parser("update", help="Update an existing inventory item.")
    upd_p.add_argument("id", type=int, help="Inventory item ID.")
    upd_p.add_argument("--price", type=float, help="New unit price.")
    upd_p.add_argument("--stock", type=int, help="New stock quantity.")
    upd_p.add_argument("--name", help="New product name.")
    upd_p.add_argument("--brand", help="New brand name.")
    upd_p.add_argument("--ingredients", help="New ingredients text.")

    del_p = subparsers.add_parser("delete", help="Delete an inventory item.")
    del_p.add_argument("id", type=int, help="Inventory item ID.")

    lkp_p = subparsers.add_parser("lookup", help="Search OpenFoodFacts for a product.")
    lkp_p.add_argument("--barcode", help="Barcode to look up.")
    lkp_p.add_argument("--name", help="Product name to search.")

    return parser


def run_interactive(base_url):
    """Simple interactive menu loop when cli.py is launched without subcommands."""
    menu = (
        "\nInventory Management CLI\n"
        "1. List inventory items\n"
        "2. View item details\n"
        "3. Add new item\n"
        "4. Update item price/stock\n"
        "5. Delete item\n"
        "6. Find item on OpenFoodFacts API\n"
        "0. Exit\n"
    )
    while True:
        print(menu)
        choice = input("Select an option: ").strip()
        try:
            if choice == "1":
                cmd_list(base_url)
            elif choice == "2":
                cmd_view(base_url, int(input("Item ID: ").strip()))
            elif choice == "3":
                name = input("Product name (optional if enriching by barcode): ").strip()
                barcode = input("Barcode (optional): ").strip()
                brand = input("Brand (optional): ").strip()
                price = float(input("Price: ").strip())
                stock = int(input("Stock: ").strip())
                enrich = input("Enrich from OpenFoodFacts? (y/n): ").strip().lower() == "y"
                cmd_add(base_url, name, price, stock, barcode=barcode, brands=brand, enrich=enrich)
            elif choice == "4":
                item_id = int(input("Item ID: ").strip())
                price_raw = input("New price (leave blank to skip): ").strip()
                stock_raw = input("New stock (leave blank to skip): ").strip()
                cmd_update(
                    base_url,
                    item_id,
                    price=float(price_raw) if price_raw else None,
                    stock=int(stock_raw) if stock_raw else None,
                )
            elif choice == "5":
                cmd_delete(base_url, int(input("Item ID: ").strip()))
            elif choice == "6":
                barcode = input("Barcode (leave blank to search by name): ").strip()
                name = "" if barcode else input("Product name: ").strip()
                cmd_lookup(base_url, barcode=barcode or None, name=name or None)
            elif choice == "0":
                print("Goodbye.")
                return 0
            else:
                print("Invalid option. Please choose 0-6.")
        except ValueError:
            print("Invalid numeric input. Please try again.")


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        return run_interactive(args.base_url)

    if args.command == "list":
        return cmd_list(args.base_url)
    if args.command == "view":
        return cmd_view(args.base_url, args.id)
    if args.command == "add":
        return cmd_add(
            args.base_url,
            product_name=args.name,
            price=args.price,
            stock=args.stock,
            barcode=args.barcode,
            brands=args.brand,
            ingredients=args.ingredients,
            enrich=args.enrich,
        )
    if args.command == "update":
        return cmd_update(
            args.base_url,
            args.id,
            price=args.price,
            stock=args.stock,
            product_name=args.name,
            brands=args.brand,
            ingredients=args.ingredients,
        )
    if args.command == "delete":
        return cmd_delete(args.base_url, args.id)
    if args.command == "lookup":
        return cmd_lookup(args.base_url, barcode=args.barcode, name=args.name)
    return 1


if __name__ == "__main__":
    sys.exit(main())
