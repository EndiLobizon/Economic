import base64
import re
import logging

from datetime import datetime
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

# Замените на реальный импорт вашей функции
# from api import extract_receipt_data_from_base64
# Для тестов мы будем мокать extract_receipt_data_from_base64
from config_data import OPENAI_API_KEY
from utilits import with_typing_animation_for_callback


# ---------- Конфигурация и константы ----------
ADDRESS_PATTERN = re.compile(
    r"\b(г|город|ул|улица|просп|проспект|д|дом|пер|переулок|шоссе|ст)\b\.?\s*[:\s,]?",
    flags=re.IGNORECASE,
)

AMOUNT_TOLERANCE = 0.99  # допустимая разница между суммой по товарам и заявленной суммой

# Поддерживаем несколько форматов даты/времени
DATE_TIME_PATTERNS = [
    # 13-05-2025 18:20:24 or 13.05.2025 18:20 or 13/05/2025 18:20
    (re.compile(r'(\d{1,2}[-./]\d{1,2}[-./]\d{2,4})\s+(\d{1,2}:\d{2}(?::\d{2})?)'), ["%d-%m-%Y %H:%M:%S", "%d.%m.%Y %H:%M:%S"]),
    (re.compile(r'(\d{1,2}[-./]\d{1,2}[-./]\d{2,4})\s+(\d{1,2}:\d{2})'), ["%d-%m-%Y %H:%M", "%d.%m.%Y %H:%M", "%d/%m/%Y %H:%M"]),
    # ISO-like 2025-05-13 18:20:24
    (re.compile(r'(\d{4}[-/]\d{1,2}[-/]\d{1,2})\s+(\d{1,2}:\d{2}(?::\d{2})?)'), ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]),
    # Хитрый вариант: только дата (без времени)
    (re.compile(r'(\d{1,2}[-./]\d{1,2}[-./]\d{2,4})'), ["%d-%m-%Y", "%d.%m.%Y", "%d/%m/%Y"]),
]

# ---------- Вспомогательные функции ----------

def bytes_to_base64_str(b: bytes) -> str:
    """Преобразует байты в base64 строку (без mime типа)."""
    return base64.b64encode(b).decode("utf-8")


def safe_list(value: Any) -> List:
    """Возвращает список, если value — list, иначе пустой список."""
    return value if isinstance(value, list) else []


def normalize_text(s: Optional[str]) -> str:
    if not s:
        return ""
    s = " ".join(s.strip().replace("ё", "е").split())
    # Делаем первый символ заглавным, остальные строчными
    return s.capitalize()


def detect_address(raw_address: str) -> Optional[str]:
    """Пытаемся определить, похож ли распознанный адрес на адрес магазина."""
    if not raw_address:
        return None
    norm = raw_address.lower()
    if ADDRESS_PATTERN.search(norm):
        return raw_address.strip()
    # Вдобавок: если строка содержит слово "адрес" или "город" — тоже ок
    if "адрес" in norm or "город" in norm:
        return raw_address.strip()
    return None

def extract_date_from_text(text: str) -> Optional[str]:
    """Ищет дату и время в произвольном тексте (OCR) и возвращает строку 'DD-MM-YYYY HH:MM:SS' или только дату."""
    if not text:
        return None
    text = text.replace('\xa0', ' ')  # неразрывные пробелы
    # проверяем сначала самые точные паттерны (дата + время)
    for pattern, fmts in DATE_TIME_PATTERNS:
        m = pattern.search(text)
        if m:
            groups = m.groups()
            # собираем потенциальную строку (дата + время) или только дату
            candidate = " ".join(g for g in groups if g)
            # пробуем распарсить под все варианты форматов
            for fmt in fmts:
                try:
                    dt = datetime.strptime(candidate, fmt)
                    # форматируем в один стандарт
                    return dt.strftime("%d-%m-%Y %H:%M:%S") if "%H" in fmt else dt.strftime("%d-%m-%Y")
                except Exception:
                    continue
    return None


def safe_get_items(data: Dict) -> List[Dict]:
    """Возвращает корректный список позиций из `data` (защищаясь от странных форматов)."""
    items = data.get("items") if data else None
    if isinstance(items, list):
        cleaned = []
        for it in items:
            if not isinstance(it, dict):
                # Попытка разобрать строку вида "Название — 123.45"
                if isinstance(it, str) and "—" in it:
                    parts = it.split("—", 1)
                    name = parts[0].strip()
                    try:
                        price = float(parts[1].strip().split()[0].replace(",", "."))
                    except Exception:
                        price = 0.0
                    cleaned.append({"name": name, "price": price})
                continue
            # Нормализация полей
            name = normalize_text(it.get("name", "") or it.get("title", ""))
            price = it.get("price") or it.get("amount") or 0
            try:
                price = float(price)
            except Exception:
                price = 0.0
            qty = it.get("quantity") or it.get("qty") or 1
            try:
                qty = float(qty)
            except Exception:
                qty = 1
            discount = it.get("discount", 0) or 0
            try:
                discount = float(discount)
            except Exception:
                discount = 0.0
            cleaned.append({
                "name": name or "—",
                "price": price,
                "quantity": qty,
                "discount": discount,
                # дополнительные поля можно сохранить
                **{k: v for k, v in it.items() if k not in ("name", "price", "quantity", "qty", "discount")}
            })
        return cleaned
    return []


def safe_get_categories(data: Dict) -> List[Dict]:
    cats = data.get("categories_summary") if data else None
    if isinstance(cats, list):
        cleaned = []
        for c in cats:
            if not isinstance(c, dict):
                continue
            cat_name = normalize_text(c.get("category") or c.get("name") or "")
            cnt = c.get("count") or c.get("qty") or 0
            try:
                cnt = int(cnt)
            except Exception:
                cnt = 0
            if cat_name:
                cleaned.append({"category": cat_name, "count": cnt})
        return cleaned
    return []


def dedupe_items(items: List[Dict]) -> Tuple[List[Dict], bool]:
    """
    Убирает дубликаты, сохраняя суммарное количество для одинаковых позиций.
    Ключ: (name_lower, price_rounded).
    Возвращает (unique_items, were_duplicates_removed).
    """
    seen = {}
    duplicates = False
    for it in items:
        name = (it.get("name") or "").strip().lower()
        price = round(float(it.get("price", 0.0)), 2)
        qty = float(it.get("quantity", 1) or 1)
        discount = float(it.get("discount", 0) or 0)
        key = (name, price)
        if key in seen:
            duplicates = True
            seen[key]["quantity"] += qty
            seen[key]["discount"] += discount
        else:
            seen[key] = {
                "name": it.get("name", "—"),
                "price": price,
                "quantity": qty,
                "discount": discount
            }
    unique = []
    for v in seen.values():
        unique.append(v)
    return unique, duplicates


def aggregate_categories_from_items(items: List[Dict]) -> List[Dict]:
    """
    Если категории приходят неконсистентно, пытаемся агрегировать их по unique items.
    (Если у items есть поле category, используем его.)
    """
    cat_counts = defaultdict(int)
    for it in items:
        cat = it.get("category")
        if cat:
            cat_counts[normalize_text(cat)] += int(it.get("quantity", 1))
    # Вернуть в формате [{"category": name, "count": cnt}, ...]
    return [{"category": k, "count": v} for k, v in cat_counts.items()]


def compute_sums(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Суммы по товарам с учётом количества и скидок.
    discount предполагается абсолютной суммой (на строку).
    """
    sum_items = 0.0
    sum_discount = 0.0
    item_details = []
    for it in items:
        price = float(it.get("price", 0.0))
        qty = float(it.get("quantity", 1) or 1)
        discount = float(it.get("discount", 0) or 0)
        line_total = price * qty
        sum_items += line_total
        sum_discount += discount
        item_details.append({
            "name": it.get("name"),
            "price": price,
            "quantity": qty,
            "line_total": round(line_total, 4),
            "discount": round(discount, 4),
            "net": round(line_total - discount, 4)
        })
    sum_with_discount = sum_items - sum_discount
    return {
        "sum_items": round(sum_items, 2),
        "sum_discount": round(sum_discount, 2),
        "sum_with_discount": round(sum_with_discount, 2),
        "item_details": item_details
    }


def try_match_total_amount(total_amounts: List[float], computed_sum: float, abs_tol: float = 1.0, rel_tol: float = 0.005) -> Optional[float]:
    """
    Попытка сопоставить список распознанных сумм с вычисленной суммой.
    Используем комбинированный допуск: абсолютный и относительный.
    Возвращаем первое подходящее значение (или None).
    """
    # фильтрация
    valid = [float(a) for a in total_amounts if a is not None]
    valid = [round(a, 2) for a in valid if a > 0.001]
    # если нет ни одной распознанной суммы — None
    if not valid:
        return None

    # рассчитываем адаптивный допуск
    adaptive_tol = max(abs_tol, abs(computed_sum) * rel_tol)

    for a in valid:
        if abs(a - computed_sum) <= adaptive_tol:
            return round(a, 2)

    # Если не найдено совпадение — часто верно брать *последнюю* ненулевую сумму (счёт печатается внизу)
    # либо максимум. Попробуем last_nonzero сначала:
    last_nonzero = next((a for a in reversed(valid) if a > 0), None)
    if last_nonzero is not None:
        return round(last_nonzero, 2)
    return max(valid) if valid else None


def format_receipt_text(store_name: str,
                        store_address: str,
                        purchase_date: str,
                        items: List[Dict],
                        categories: List[Dict],
                        matched_amount: Optional[float],
                        computed_sums: Dict[str, float],
                        processed_photos_count: int,
                        duplicates_removed: bool) -> str:
    text_lines = [
        "✅ Чек обработан:",
        f"🏪 Магазин: {store_name or '—'}",
        f"📍 Адрес: {store_address or 'Адрес не распознан'}",
        f"📅 Дата покупки: {purchase_date or 'Дата не определена'}",
        "",
        "🛒 Товары:"
    ]

    if not items:
        text_lines.append("— Товаров не найдено —")
    else:
        for it in items:
            qty = int(it.get("quantity")) if float(it.get("quantity", 1)).is_integer() else it.get("quantity")
            line = f"- {it.get('name')} — {it.get('price'):.2f} руб × {qty}"
            if it.get("discount"):
                line += f" (скидка {float(it.get('discount')):.2f} руб)"
            text_lines.append(line)

    if matched_amount is not None:
        text_lines.append("")
        text_lines.append(f"💰 Сумма (подтверждена по товарам): {matched_amount:.2f} руб")
    else:
        text_lines.append("")
        text_lines.append("💰 Итоговая сумма не подтверждена.")
        text_lines.append(f"📦 Сумма по товарам: {computed_sums['sum_with_discount']:.2f} руб")
        text_lines.append(
            "🧾 Найдено в чеке: "
            + ("не указано" if not categories else ", ".join(
                f"{c['category']}({c['count']})" for c in categories
            ))
        )

    if categories:
        text_lines.append("")
        text_lines.append("📦 Категории:")
        for c in categories:
            text_lines.append(f"• {c['category']}: {c['count']}")

    if duplicates_removed:
        text_lines.append("")
        text_lines.append("⚠️ Внимание: часть товаров могли повториться на фото — дубликаты удалены и количества суммированы.")

    text_lines.append("")
    text_lines.append(f"📸 Обработано фото: {processed_photos_count}")

    return "\n".join(text_lines)