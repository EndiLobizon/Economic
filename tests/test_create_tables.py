import unittest
from unittest.mock import patch, MagicMock
from data.create_tables import create_tables_db


class TestCreateTables(unittest.TestCase):

    @patch('data.create_tables.get_connection_rw') # патчить нужно именно в модуле create_tables, где вызывается функция
    # если брать из модуля db_connector тест упадёт
    def test_create_tables_calls_execute(self, mock_get_conn):
        # Создаем мок объекта соединения и курсора
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_get_conn.return_value = mock_conn

        # Вызываем функцию
        create_tables_db()

        # Проверяем, что get_connection_rw был вызван
        mock_get_conn.assert_called_once()

        # Проверяем, что execute был вызван для каждой SQL команды
        # У нас 4 команды (3 CREATE TABLE + 1 CREATE INDEX)
        self.assertEqual(mock_cursor.execute.call_count, 4)

        # Проверяем, что commit был вызван
        mock_conn.commit.assert_called_once()

        # Проверяем, что соединение закрыто
        mock_conn.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()