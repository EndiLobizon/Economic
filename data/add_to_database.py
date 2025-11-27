import logging
from datetime import datetime
from dateutil.parser import ParserError
from dateutil import parser
import json
from utilits import generate_receipt_id
from .db_connector import get_connection_rw


async def send_text(update, text):
    if update.message:
        await update.message.reply_text(text)
    else:
        await update.effective_chat.send_message(text)

async def save_to_database(receipt_data, update):
    connection = None
    cursor = None

    try:
        logging.info("🔄 Подключаемся к базе для сохранения чека...")
        connection = get_connection_rw()
        cursor = connection.cursor()

        receipt_id = generate_receipt_id(receipt_data)
        user_id = receipt_data.get("user_id", "default_user")  # Поддержка мультипользовательской системы

        store_name = receipt_data.get("store_name") or "Неизвестный магазин"
        store_address = receipt_data.get("store_address") or None

        # Дата покупки
        try:
            purchase_date = parser.parse(receipt_data["purchase_date"])
        except ParserError:
            logging.warning("⚠️ Не удалось распарсить дату, устанавливаем текущую.")
            purchase_date = datetime.now()

        # Общая сумма
        try:
            total_amount = float(receipt_data.get("total_amount", 0))
        except (TypeError, ValueError):
            logging.warning("⚠️ Некорректная сумма. Устанавливаем 0.0")
            total_amount = 0.0

        # Товары и категории
        items = receipt_data.get("items") or []
        categories_summary = receipt_data.get("categories_summary") or []

        # Проверка на дубликат
        cursor.execute("SELECT id FROM receipts WHERE receipt_id = %s", (receipt_id,))
        if cursor.fetchone():
            await send_text(update, 'Чек уже существует в базе ❌')
            logging.info(f"Чек с receipt_id={receipt_id} уже в базе")
            return

        # Вставка в receipts
        insert_receipt = """
        INSERT INTO receipts (
            user_id, receipt_id, store_name, store_address,
            total_amount, date, items_json, categories_json
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
        """
        cursor.execute(insert_receipt, (
            user_id, receipt_id, store_name, store_address,
            total_amount, purchase_date,
            json.dumps(items, ensure_ascii=False),
            json.dumps(categories_summary, ensure_ascii=False)
        ))

        # Вставка в receipt_items
        insert_item = """
        INSERT INTO receipt_items (receipt_id, item_name, price, discount)
        VALUES (%s, %s, %s, %s);
        """
        for item in items:
            cursor.execute(insert_item, (
                receipt_id,
                item['name'],
                item['price'],
                item.get('discount')
            ))

        # Вставка в receipt_categories
        insert_category = """
        INSERT INTO receipt_categories (receipt_id, category_name, item_count)
        VALUES (%s, %s, %s);
        """
        for category in categories_summary:
            cursor.execute(insert_category, (
                receipt_id,
                category['category'],
                category['count']
            ))

        connection.commit()
        logging.info(f"✅ Чек с receipt_id={receipt_id} сохранён в базе.")
        await send_text(update, 'Ваш чек успешно сохранён в базе ✅ ')

    except Exception as error:
        logging.error(f"❌ Ошибка при работе с базой данных: {error}")
        await send_text(update, "⚠️ Произошла ошибка при сохранении чека. Попробуйте позже.")

    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as e:
                logging.warning(f"⚠️ Ошибка при закрытии курсора: {e}")
        if connection:
            try:
                connection.close()
            except Exception as e:
                logging.warning(f"⚠️ Ошибка при закрытии соединения с БД: {e}")

