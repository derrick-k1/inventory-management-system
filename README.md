# Retail Inventory Management System

A Flask REST API, OpenFoodFacts integration, and CLI tool for managing retail inventory items stored in a simulated in-memory array.

## Features

- Full RESTful CRUD API for inventory items (`/inventory`).
- Live product lookups and optional data enrichment via the [OpenFoodFacts API](https://openfoodfacts.github.io/openfoodfacts-server/api/).
- Command-line interface (`cli.py`) supporting both direct subcommands and an interactive menu.
- Unit tests using `pytest` and `unittest.mock` for the API, external API client, and CLI.

## Project Structure

```text
inventory-management-system/
├── app.py                # Flask REST API routes and error handlers
├── cli.py                # CLI tool (subcommands + interactive menu)
├── data.py               # Seeded in-memory inventory modeled after OpenFoodFacts
├── openfoodfacts.py      # OpenFoodFacts API client (barcode & name lookup)
├── requirements.txt      # Python dependencies
└── tests/
    ├── test_api.py
    ├── test_cli.py
    └── test_openfoodfacts.py
```

## Setup & Installation

```bash
# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

Start the Flask server (debug mode enabled on `http://localhost:5000`):

```bash
python3 app.py
```

## Route Plan & API Endpoints

| Method | Endpoint | Inputs | Output / Changes | Status Codes | CLI Trigger |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/inventory` | None | Returns `count` and all items in the inventory array | `200` | `cli.py list` |
| `GET` | `/inventory/<id>` | Path `id` | Returns a single item object | `200`, `404` | `cli.py view <id>` |
| `POST` | `/inventory` | JSON (`product_name`, `price`, `stock`, optional `barcode`, `brands`, `ingredients_text`, `enrich`) | Appends a new item (optionally enriched from OpenFoodFacts) | `201`, `400` | `cli.py add ...` |
| `PATCH` | `/inventory/<id>` | Path `id`, JSON with one or more updatable fields | Updates matching item in place | `200`, `400`, `404` | `cli.py update <id> ...` |
| `DELETE` | `/inventory/<id>` | Path `id` | Removes item from the array and confirms deletion | `200`, `404` | `cli.py delete <id>` |
| `GET` | `/inventory/lookup` | Query `?barcode=...` or `?name=...` | Fetches live product details from OpenFoodFacts (read-only) | `200`, `400`, `404`, `502` | `cli.py lookup ...` |

### Example API Requests

```bash
# List all inventory items
curl http://localhost:5000/inventory

# Add a new item and enrich missing details from OpenFoodFacts
curl -X POST http://localhost:5000/inventory \
  -H "Content-Type: application/json" \
  -d '{"barcode": "3017620422003", "price": 6.29, "stock": 15, "enrich": true}'

# Update price and stock for item 1
curl -X PATCH http://localhost:5000/inventory/1 \
  -H "Content-Type: application/json" \
  -d '{"price": 5.49, "stock": 30}'

# Delete item 2
curl -X DELETE http://localhost:5000/inventory/2

# Search OpenFoodFacts directly
curl "http://localhost:5000/inventory/lookup?barcode=0025293002500"
curl "http://localhost:5000/inventory/lookup?name=almond+milk"
```

## CLI Usage

Run with subcommands:

```bash
python3 cli.py list
python3 cli.py view 1
python3 cli.py add --name "Oat Milk" --brand "Oatly" --price 5.25 --stock 12
python3 cli.py add --barcode 3017620422003 --price 6.29 --stock 10 --enrich
python3 cli.py update 1 --price 5.49 --stock 30
python3 cli.py delete 2
python3 cli.py lookup --barcode 0025293002500
python3 cli.py lookup --name "almond milk"
```

Or launch the interactive menu:

```bash
python3 cli.py
```

## Running Tests

```bash
pytest -v
```

All external HTTP calls to OpenFoodFacts and the local Flask API are mocked with `unittest.mock`, so the test suite runs offline and deterministically.
