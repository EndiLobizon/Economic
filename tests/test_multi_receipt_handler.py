import pytest

from handlers.custom_handlers.multi_receipt_handler import (
    safe_get_items, dedupe_items, compute_sums, try_match_total_amount, normalize_text
)

@pytest.mark.asyncio
async def test_safe_get_items_basic():
    data = {
        "items": [
            {"name": "Молоко", "price": "59.9", "quantity": "2", "discount": "0"},
            {"title": "Хлеб", "amount": 30}
        ]
    }
    items = safe_get_items(data)
    assert any(it["name"].lower().startswith("молоко") for it in items)
    assert any("хлеб" in it["name"].lower() for it in items)

def test_dedupe_items():
    items = [
        {"name": "Молоко", "price": 60, "quantity": 1, "discount": 0},
        {"name": "молоко ", "price": 60.0, "quantity": 2, "discount": 0},
        {"name": "Хлеб", "price": 30, "quantity": 1, "discount": 0}
    ]
    unique, dup = dedupe_items(items)
    assert dup is True
    # молоко должно стать одной позицией с quantity 3
    mol = next(i for i in unique if i["name"].lower().startswith("молоко"))
    assert int(mol["quantity"]) == 3

def test_compute_sums():
    items = [
        {"name": "A", "price": 10.0, "quantity": 2, "discount": 1.0},
        {"name": "B", "price": 5.5, "quantity": 1, "discount": 0.0}
    ]
    sums = compute_sums(items)
    assert sums["sum_items"] == 25.5
    assert sums["sum_discount"] == 1.0
    assert sums["sum_with_discount"] == 24.5

def test_try_match_total_amount():
    total_amounts = [0, 24.5, 100]
    matched = try_match_total_amount(total_amounts, 24.5, abs_tol=0.1)
    assert matched == 24.5

def test_normalize_text():
    assert normalize_text("  ПриВеТ  мир \n") == "Привет мир"