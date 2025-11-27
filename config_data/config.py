import os
import json
from dotenv import load_dotenv, find_dotenv


if not find_dotenv():
    exit("Переменные окружения не загружены т.к отсутствует файл .env")
else:
    load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

DEFAULT_COMMANDS = (
    ("start", "Запускает бота"),
    ("help", "Выводит справку")
)

async def set_default_commands(app):
    await app.bot.set_my_commands(DEFAULT_COMMANDS)


def load_known_stores(path="known_stores.json"):
    with open(path, "r", encoding="utf-8") as f:
        known_stores = json.load(f)
    store_list = ", ".join(f'"{store}"' for store in known_stores)
    return known_stores, store_list