import asyncio
import unittest
from unittest.mock import patch, AsyncMock

from api.openai_api import extract_receipt_data_from_base64


# Обычный unittest.TestCase не умеет работать с await
class TestExtractReceiptDataFromBase64(unittest.IsolatedAsyncioTestCase):
    fake_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAUA" # фейк имитация изображения чека
    fake_api_key = "fake_key_123" # фейк апи ключ

    @staticmethod
    async def _mock_openai_response(fake_data, status=200):
        """Вспомогательный метод для подмены ответа OpenAI API."""
        async_mock = AsyncMock() # создаём асинхронный объект-заглушку
        async_mock.__aenter__.return_value.status = status # когда async with ... выполнится, в переменной response будет объект с полем status=200
        async_mock.__aenter__.return_value.json = AsyncMock(return_value=fake_data) # а при вызове await response.json() вернётся наш фиктивный ответ
        return async_mock

    async def _run_with_mocked_openai(self, fake_response_data, status=200):
        """Запускает функцию с замоканным OpenAI API и возвращает результат."""
        with patch("api.openai_api.aiohttp.ClientSession.post") as mock_post:
            # буквально как:
            # “Когда кто-то вызовет aiohttp.ClientSession.post, не выполняй реальный HTTP-запрос — просто верни мой async_mock.”
            mock_post.return_value = await self._mock_openai_response(fake_response_data, status)
            result = await extract_receipt_data_from_base64(self.fake_base64, self.fake_api_key)
            return result

    async def test_valid_data(self):
        """
        Проверяет на корректность работы при верных входных данных
        """
        fake_response = {
            "choices": [{
                "message": {"content": """```json
                {
                    "store_name": "Магазин А",
                    "store_address": "ул. Пример, 1",
                    "purchase_date": "2025-10-28",
                    "total_amount": 100,
                    "items": [],
                    "categories_summary": []
                }```"""}
            }]
        }

        result = await self._run_with_mocked_openai(fake_response)

        self.assertIsInstance(result, dict)
        self.assertEqual(result["store_name"], "Магазин А")
        self.assertEqual(result["total_amount"], 100)
        self.assertIn("items", result)
        self.assertIn("categories_summary", result)

    async def test_invalid_json(self):
        """
        Проверяет на получение None при отсутствии нужных полей в json
        """
        fake_response = {
            "choices": [{
                "message": {"content": """```json
                {
                    "store_name": "Магазин Б",
                    "store_address": "ул. Пример, 2",
                    "purchase_date": "2025-29-10",
                    "items": []
                }```"""}
            }]
        }

        result = await  self._run_with_mocked_openai(fake_response)

        self.assertIsNone(result)

    async def test_invalid_type_of_data(self):
        """
        Проверяет на получение None при неверном типе данных одного из значений полей
        """
        fake_response = {
            "choices": [{
                "message": {"content": """```json
                {
                    "store_name": "Магазин В",
                    "store_address": "ул. Пример, 3",
                    "purchase_date": "2025-10-28",
                    "total_amount": "сто рублей",
                    "items": [],
                    "categories_summary": []
                }```"""}
            }]
        }

        result = await  self._run_with_mocked_openai(fake_response)

        self.assertIsNone(result)

    async def test_empty_api_response(self):
        """
        Проверяет, что функция не падает, а получает None при пустом запросе
        """
        fake_response = {"choices": []}
        result = await self._run_with_mocked_openai(fake_response)

        self.assertIsNone(result)


    async def test_status_500(self):
        """
        Проверяет на возврат статуса 500
        """
        fake_response = {"choices": []}  # контент не важен, важен статус

        result = await self._run_with_mocked_openai(fake_response, status=500)
        self.assertIsNone(result)

    async def test_timeout(self):
        """
        Проверяет что функция не падает после таймаута
        """
        with patch("api.openai_api.aiohttp.ClientSession.post") as mock_post:
            mock_post.side_effect = asyncio.TimeoutError("Таймаут запроса")
            result = await extract_receipt_data_from_base64(self.fake_base64, self.fake_api_key)
        self.assertIsNone(result)

    async def test_unexpected_structure(self):
        """
        Проверяет что функция вернёт None, если у нас не словарь, а другой формат запроса
        """
        fake_response = 12345  # странный формат, не словарь с choices
        result = await self._run_with_mocked_openai(fake_response)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()