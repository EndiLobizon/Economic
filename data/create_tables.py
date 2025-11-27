import logging
from . import get_connection_rw


def create_tables_db():
    # SQL-команды для создания таблиц
    create_tables_sql = [
        """
        CREATE TABLE IF NOT EXISTS receipts (
            id SERIAL PRIMARY KEY,
            user_id VARCHAR(64) NOT NULL,
            receipt_id VARCHAR(64) UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            store_name VARCHAR(255),
            store_address TEXT,
            total_amount NUMERIC(10, 2),
            date TIMESTAMP,
            items_json JSONB,
            categories_json JSONB
        );
        """,

        """
        CREATE TABLE IF NOT EXISTS receipt_items (
            id SERIAL PRIMARY KEY,
            receipt_id VARCHAR(64) REFERENCES receipts(receipt_id) ON DELETE CASCADE,
            item_name VARCHAR(255),
            price NUMERIC(10, 2),
            discount NUMERIC(10, 2) NULL
        );
        """,

        """
        CREATE TABLE IF NOT EXISTS receipt_categories (
            id SERIAL PRIMARY KEY,
            receipt_id VARCHAR(64) REFERENCES receipts(receipt_id) ON DELETE CASCADE,
            category_name VARCHAR(255),
            item_count INTEGER
        );
        """,

        """
        CREATE INDEX IF NOT EXISTS idx_user_id ON receipts(user_id);
        """
    ]

    conn = None
    try:
        logging.info("🔄 Попытка подключения к базе данных...")
        conn = get_connection_rw()
        logging.info("✅ Подключение к базе данных установлено.")
        with conn.cursor() as cursor:
            for sql in create_tables_sql:
                cursor.execute(sql)
        conn.commit()
        logging.info("✅ Таблицы успешно созданы.")
    except Exception as e:
        logging.error("❌ Ошибка при создании таблиц или подключении: %s", e)
    finally:
        if conn:
            try:
                conn.close()
            except Exception as e:
                logging.warning(f"⚠️ Ошибка при закрытии подключения к БД: {e}")
