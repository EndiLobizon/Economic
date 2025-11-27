def generate_text(receipt_data, type_text):
    if type_text == 1:
        start_text = '✅ Чек обработан:'
    else:
        start_text = '✅ Редактирование завершено. Вот новый вариант чека:'

    # Дата и время
    purchase_date = receipt_data.get('purchase_date', '—')
    # Проверяем, что дата не пустая и не шаблон-заглушка
    if not isinstance(purchase_date,
                      str) or purchase_date.strip() == '' or purchase_date == 'дд-мм-гггг чч:мм:сс':
        purchase_date = 'Дата не определена'

    # Адрес
    valid_address_starts = ["г. ", "г ", "г.", "ул. ", "ул ", "ул.", "просп. ", "просп.", "просп ",
                            "д. ", "д ", "д."]
    raw_address = receipt_data.get("store_address", "").strip()
    # Нормализуем (убираем двойные пробелы, лишние символы)
    normalized_address = raw_address.lower().replace("ё", "е")
    store_address = "Адрес не распознан"
    # Проверка начала адреса
    for valid in valid_address_starts:
        if normalized_address.startswith(valid):
            store_address = raw_address
            break

    # Итоговая сумма
    combined_items = []
    total_amount = receipt_data.get('total_amount')
    items = receipt_data.get("items", [])
    if not isinstance(items, list):
        items = []
    combined_items.extend(items)

    # Начало текста пользователю
    text = (
        f"{start_text}\n"
        f"🏪 Магазин: {receipt_data['store_name']}\n"
        f"📍 Адрес: {store_address}\n"
        f"📅 Дата покупки: {purchase_date}\n\n"
        f"🛒 Товары:\n"
    )

    # Товары
    for item in receipt_data['items']:
        item_text = f"- {item['name']} — {item['price']} руб"
        if item.get('discount'):
            item_text += f" (скидка {item['discount']} руб)"
        text += item_text + "\n"

    # Проверка итоговой суммы и суммы цен товаров
    sum_items = sum(item["price"] for item in combined_items)
    sum_discount = sum(
        item['discount'] for item in combined_items
        if isinstance(item.get('discount'), (int, float))
    )
    sum_with_discount = sum_items - sum_discount

    # Находим точное совпадение
    matched_amount = None
    if total_amount is not None and abs(total_amount - sum_with_discount) < 1:  # допускаем небольшую погрешность
        matched_amount = total_amount

    if matched_amount:
        text += f"\n\n💰 Сумма: {matched_amount} руб (подтверждено по товарам)\n\n"
    else:
        text += (
            f"💰 \nИтоговая сумма не подтверждена.\n"
            f"📦 Сумма по товарам: {sum_with_discount:.2f} руб\n"
            f"🧾 Найдено в чеке: {total_amount} руб\n\n"
        )

    if receipt_data.get('categories_summary'):
        text += "\n📦 Категории:\n"
        categories = receipt_data.get("categories_summary", [])
        if isinstance(categories, list):
            for cat in categories:
                category = cat.get("category", "Неизвестно")
                count = cat.get("count", 0)
                text += f"• {category}: {count}\n"

    return text
