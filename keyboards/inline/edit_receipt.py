from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def render_editable_receipt(receipt_data):
    # Получаем данные
    store = receipt_data.get("store_name", "—")
    address = receipt_data.get("store_address", "—")
    date = receipt_data.get("purchase_date", "—")
    total = receipt_data.get("total_amount", "—")

    items_text = ""
    for item in receipt_data.get("items", []):
        name = item.get("name", "—")
        price = item.get("price", 0)
        items_text += f"{name} — {price} руб\n"

    categories_text = ""
    for cat in receipt_data.get("categories_summary", []):
        category = cat.get("category", "—")
        count = cat.get("count", 0)
        categories_text += f"• {category} {count}\n"

    text = (
        f"🧾 Ваш чек для редактирования:\n"
        f"🏪 Магазин: {store}\n"
        f"📍 Адрес: {address}\n"
        f"📅 Дата покупки: {date}\n\n"
        f"🛒 Товары:\n{items_text}\n"
        f"💰 Сумма: {total} руб\n\n"
        f"📦 Категории:\n{categories_text}\n\n"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🏪 Магазин", callback_data="edit_field_store_name")],
        [InlineKeyboardButton("📍 Адрес", callback_data="edit_field_store_address")],
        [InlineKeyboardButton("📅 Дата покупки", callback_data="edit_field_purchase_date")],
        [InlineKeyboardButton("🛒 Товары", callback_data="edit_field_items")],
        [InlineKeyboardButton("💰 Сумма", callback_data="edit_field_total_amount")],
        [InlineKeyboardButton("📦 Категории", callback_data="edit_field_categories")],
        [InlineKeyboardButton("✅ Закончить редактирование", callback_data="edit_done")],
    ])
    return text, keyboard


def render_items_keyboard(items: list[dict]):
    """
    Создаёт клавиатуру, где каждая строка — это [название][цена]
    """
    keyboard = []

    for index, item in enumerate(items):
        name = item.get("name", "Без названия")
        price = item.get("price", "—")

        row = [
            InlineKeyboardButton(text=f"- {name}", callback_data=f"edit_item_name_{index}"),
            InlineKeyboardButton(text=f"{price} руб.", callback_data=f"edit_item_price_{index}")
        ]
        keyboard.append(row)

    # Добавим кнопку "↩️ Назад"
    keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data="edit_receipt")])

    return InlineKeyboardMarkup(keyboard)


def render_categories_keyboard(categories: list[dict]):
    """
    Создаёт клавиатуру, где каждая строка — это [название][кол-во]
    """

    keyboard = []

    for index, category in enumerate(categories):
        cat = category.get("category", "Без названия")
        count = category.get("count", "—")

        row = [
            InlineKeyboardButton(text=f"• {cat}", callback_data=f"edit_category_name_{index}"),
            InlineKeyboardButton(text=f"{count} шт.", callback_data=f"edit_category_count_{index}")
        ]
        keyboard.append(row)

    # Добавим кнопку "↩️ Назад"
    keyboard.append([InlineKeyboardButton("↩️ Назад", callback_data="edit_receipt")])

    return InlineKeyboardMarkup(keyboard)