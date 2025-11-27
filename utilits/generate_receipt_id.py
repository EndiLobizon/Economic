import hashlib
import logging

def generate_receipt_id(receipt: dict) -> str | None:
    try:
        # Общая сумма
        total_amount_raw = receipt.get('total_amount', 0.0)
        try:
            total_amount_float = float(total_amount_raw)
        except (ValueError, TypeError):
            total_amount_float = 0.0
        total_amount = f"{total_amount_float:.2f}"

        # Берём до 3-х товаров, только цены
        items = receipt.get("items", [])[:3]
        prices_part = ""
        for item in items:
            price_raw = item.get('price', 0.0)
            try:
                price_float = float(price_raw)
            except (ValueError, TypeError):
                price_float = 0.0
            price = f"{price_float:.2f}"
            prices_part += price

        base_string = total_amount + prices_part

        # Хэш
        return hashlib.sha256(base_string.encode("utf-8")).hexdigest()
    except Exception as e:
        logging.error(f"Ошибка при генерации receipt_id: {e}")
        return None

