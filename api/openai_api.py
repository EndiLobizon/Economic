import json
import logging
import aiohttp
import traceback
from config_data import context
from typing import Optional, Dict, Any
from promts import RECEIPT_EXTRACTION_PROMPT_TEMPLATE
from utilits.validatator import validate_receipt_json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def extract_receipt_data_from_base64(base64_image: str, api_key: str) -> Optional[Dict[str, Any]]:
    store_list_str = context.STORE_LIST_FOR_PROMPT  # где context — твой объект с данными
    prompt_text = RECEIPT_EXTRACTION_PROMPT_TEMPLATE.format(store_list=store_list_str)

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "gpt-4.1-mini-2025-04-14",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt_text
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
        "max_tokens": 1000
    }

    async with aiohttp.ClientSession() as session:
        try: # оборачиваем всё в try/except для ловли любой ошибки сети или таймаута, функция не упадёт
            async with session.post(url, headers=headers, json=payload) as response:
                if response.status != 200:
                    logging.error(f"❌ Ошибка OpenAI API: {response.status}")
                    logging.info(await response.text())
                    return None

                result = await response.json()
                if not result.get("choices"):
                    logging.error("❌ OpenAI API вернул пустой список choices")
                    return None
                try:
                    message_content = result["choices"][0]["message"]["content"].strip()

                    # Удаляем обёртки типа ```json
                    if message_content.startswith("```json"):
                        message_content = message_content[7:-3].strip()

                    # Парсим JSON
                    data = json.loads(message_content)

                    # Вариант с pydantic
                    validated_data = validate_receipt_json(data)
                    if validated_data is None:
                        logging.error("Валидация данных чека не прошла")
                        return None

                    # Возвращаем словарь из объекта pydantic
                    return validated_data.model_dump()

                except Exception as e:
                    logging.error(f"❌ Ошибка при разборе JSON: {e}")
                    logging.error(traceback.format_exc())
                    logging.error(f"Сырой ответ API: {result}")
                    return None

        except Exception as e:
            logging.error(f"❌ Ошибка при запросе к API: {e}")
            return None
