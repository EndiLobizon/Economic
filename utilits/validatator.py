import logging
from pydantic import BaseModel, ValidationError
from typing import List, Optional, Union

class Item(BaseModel):
    name: str
    price: float
    discount: Optional[float] = 0.0
    quantity: float = 1.0

class CategorySummary(BaseModel):
    category: str
    count: int

class ReceiptData(BaseModel):
    store_name: str
    store_address: str
    purchase_date: str
    items: List[Item]
    total_amount: Optional[float]
    categories_summary: List[CategorySummary]

def validate_receipt_json(data: dict) -> Optional[ReceiptData]:
    try:
        # ReceiptData.parse_obj(data) - тест выдал предупреждение
        receipt = ReceiptData.model_validate(data) # делай так - это правильно
        return receipt
    except ValidationError as e:
        logging.error(f"Ошибка валидации JSON: {e}")
        return None