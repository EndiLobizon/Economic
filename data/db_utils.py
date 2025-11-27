import json

from data import get_connection_rw
def get_user_receipts_summary(user_id: str):
    conn = get_connection_rw()
    cursor = conn.cursor()

    try:
        # Получаем все чеки пользователя
        cursor.execute("""
            SELECT
                total_amount,
                store_name,
                date,
                categories_json
            FROM receipts
            WHERE user_id = %s
            ORDER BY date DESC
            LIMIT 100;
        """, (user_id,))
        rows = cursor.fetchall()

        summary = {
            "total_spent": 0,
            "by_category": {},
            "top_stores": {},
            "num_receipts": len(rows)
        }

        for total_amount, store_name, date, categories_json in rows:
            try:
                total = float(total_amount or 0)
            except:
                total = 0
            summary["total_spent"] += total

            if store_name:
                summary["top_stores"][store_name] = summary["top_stores"].get(store_name, 0) + 1

            try:
                categories = json.loads(categories_json)
                for category in categories:
                    cat_name = category.get("category", "Прочее")
                    count = category.get("count", 1)
                    summary["by_category"][cat_name] = summary["by_category"].get(cat_name, 0) + count
            except:
                continue

        return summary

    except Exception as e:
        print(f"❌ Ошибка при получении summary: {e}")
        return None

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
