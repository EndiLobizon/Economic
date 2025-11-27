import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from data.add_to_database import save_to_database, send_text


class FakeUpdate:
    class Message:
        def __init__(self):
            self.text = None

        async def reply_text(self, text):
            self.text = text
    message = Message()


class TestSaveToDatabase(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.fake_receipt = {
        "store_name": "Магазин А",
        "store_address": "ул. Пример, 1",
        "purchase_date": "2025-10-28",
        "total_amount": 1000,
        "items": [{"name": "Товар 1", "price": 200, "discount": 12}],
        "categories_summary": [{"category": "Категория 1", "count": 2}]
    }

    @patch("data.add_to_database.get_connection_rw")
    @patch("data.add_to_database.send_text", new_callable=AsyncMock)
    @patch("data.add_to_database.generate_receipt_id", return_value="receipt123")
    async def test_save_success(self, mock_gen_id, mock_send_text, mock_get_conn):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_get_conn.return_value = mock_conn

        # cursor.fetchone() возвращает None → чек новый
        mock_cursor.fetchone.return_value = None

        update = FakeUpdate()
        # Вызываем функцию
        await save_to_database(self.fake_receipt, update=update)

        # Проверяем вставки
        self.assertTrue(mock_cursor.execute.called)

        # Проверяем количество execute (receipts + items + categories)
        self.assertEqual(mock_cursor.execute.call_count,
                         1 + 1 + len(self.fake_receipt["items"]) + len(self.fake_receipt["categories_summary"]))

        # commit вызван
        mock_conn.commit.assert_called_once()

        # send_text вызван с успехом
        mock_send_text.assert_called_with(update, 'Ваш чек успешно сохранён в базе ✅ ')

        # соединение и курсор закрыты
        mock_cursor.close.assert_called_once()
        mock_conn.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()