import logging
from collections import defaultdict
from telegram import Update
from telegram.ext import ContextTypes
from data.db_connector import get_connection_rw


def generate_simple_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = None
    cursor = None
    user_id = str(update.effective_user.id)
    username = update.effective_user.username or "NoUsername"

    logging.info(f"Формирование отчёта для пользователя {user_id} (username: {username})")

    try:
        logging.info("🔄 Попытка подключения к БД (только чтение)...")
        conn = get_connection_rw()
        cursor = conn.cursor()
        logging.info("✅ Подключение к БД (ro) установлено.")

        cursor.execute("""
            SELECT store_name, total_amount, created_at, categories_json
            FROM receipts
            WHERE user_id = %s
            AND created_at >= current_date - INTERVAL '30 days'
            ORDER BY created_at DESC;
        """, (user_id,))
        rows = cursor.fetchall()

        if not rows:
            logging.info(f"Нет данных за последние 30 дней для пользователя {user_id}")
            return "Данных за последние 30 дней не найдено ❌"

        total_spent = 0.0
        store_totals = defaultdict(float)
        category_totals = defaultdict(int)

        for store_name, amount, created_at, categories_json in rows:
            total_spent += float(amount)  # конвертация в float
            store_totals[store_name] += float(amount)  # тоже конвертация
            for cat in categories_json:
                category_totals[cat['category']] += cat['count']

        avg_check = total_spent / len(rows)
        top_stores = sorted(store_totals.items(), key=lambda x: x[1], reverse=True)[:3]
        top_cats = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)

        report = f"📊 <b>Отчёт за последние 30 дней:</b>\n"
        report += f"🧾 Чеков: {len(rows)}\n"
        report += f"💸 Потрачено: {total_spent:.2f} руб\n"
        report += f"📉 Средний чек: {avg_check:.2f} руб\n\n"

        report += "🏪 <b>Топ магазинов:</b>\n"
        for name, amt in top_stores:
            report += f"• {name}: {amt:.2f} руб\n"

        if top_cats:
            report += "\n📦 <b>Категории:</b>\n"
            for cat, count in top_cats:
                report += f"• {cat}: {count} товаров\n"

        logging.info(f"✅ Отчёт успешно сформирован для пользователя {user_id}")
        return report

    except Exception as e:
        logging.error(f"❌ Ошибка при формировании отчёта для пользователя {user_id}: {e}")
        return "⚠️ Ошибка при формировании отчёта. Мы разберёмся."


    finally:
        if cursor:
            try:
                cursor.close()
            except Exception as e:
                logging.warning(f"⚠️ Ошибка при закрытии курсора: {e}")
        if conn:
            try:
                conn.close()
                logging.info("🔌 Соединение с БД закрыто.")
            except Exception as e:
                logging.warning(f"⚠️ Ошибка при закрытии соединения: {e}")
