"""Unit tests for the inventory CLI tool."""

from unittest.mock import MagicMock, patch

import requests

import cli


def _mock_http(status_code, json_data):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data
    return resp


@patch("cli.requests.request")
def test_cli_list_prints_items(mock_req, capsys):
    mock_req.return_value = _mock_http(
        200,
        {
            "count": 1,
            "items": [
                {
                    "id": 1,
                    "product_name": "Organic Almond Milk",
                    "brands": "Silk",
                    "price": 4.99,
                    "stock": 25,
                    "barcode": "0025293002500",
                }
            ],
        },
    )
    code = cli.main(["list"])
    assert code == 0
    out = capsys.readouterr().out
    assert "Organic Almond Milk" in out
    assert "$4.99" in out


@patch("cli.requests.request")
def test_cli_view_not_found(mock_req, capsys):
    mock_req.return_value = _mock_http(404, {"error": "Inventory item with id 99 not found."})
    code = cli.main(["view", "99"])
    assert code == 1
    assert "not found" in capsys.readouterr().err


@patch("cli.requests.request")
def test_cli_add_with_enrich(mock_req, capsys):
    mock_req.return_value = _mock_http(
        201,
        {
            "item": {
                "id": 4,
                "product_name": "Nutella",
                "brands": "Ferrero",
                "price": 6.29,
                "stock": 10,
                "barcode": "3017620422003",
            }
        },
    )
    code = cli.main(["add", "--barcode", "3017620422003", "--price", "6.29", "--stock", "10", "--enrich"])
    assert code == 0
    assert "Added item:" in capsys.readouterr().out
    sent_json = mock_req.call_args.kwargs["json"]
    assert sent_json["enrich"] is True


def test_cli_add_rejects_negative_price(capsys):
    code = cli.main(["add", "--name", "Milk", "--price", "-1", "--stock", "5"])
    assert code == 1
    assert "non-negative" in capsys.readouterr().err


@patch("cli.requests.request")
def test_cli_update_stock(mock_req, capsys):
    mock_req.return_value = _mock_http(
        200,
        {
            "id": 1,
            "product_name": "Organic Almond Milk",
            "brands": "Silk",
            "price": 4.99,
            "stock": 50,
            "barcode": "0025293002500",
        },
    )
    code = cli.main(["update", "1", "--stock", "50"])
    assert code == 0
    assert "Stock: 50" in capsys.readouterr().out


@patch("cli.requests.request")
def test_cli_delete(mock_req, capsys):
    mock_req.return_value = _mock_http(200, {"message": "Inventory item 2 deleted successfully."})
    code = cli.main(["delete", "2"])
    assert code == 0
    assert "deleted successfully" in capsys.readouterr().out


@patch("cli.requests.request")
def test_cli_lookup_barcode(mock_req, capsys):
    mock_req.return_value = _mock_http(
        200,
        {
            "status": 1,
            "product": {
                "barcode": "3017620422003",
                "product_name": "Nutella",
                "brands": "Ferrero",
                "ingredients_text": "Sugar, palm oil, hazelnuts",
            },
        },
    )
    code = cli.main(["lookup", "--barcode", "3017620422003"])
    assert code == 0
    out = capsys.readouterr().out
    assert "Nutella" in out
    assert "Sugar, palm oil" in out


@patch("cli.requests.request", side_effect=requests.ConnectionError("connection refused"))
def test_cli_handles_api_connection_error(mock_req, capsys):
    code = cli.main(["list"])
    assert code == 1
    assert "Could not connect to API" in capsys.readouterr().err
