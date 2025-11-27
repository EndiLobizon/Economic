import os
import psycopg2
from dotenv import load_dotenv

# Загрузка переменных окружения из .env
load_dotenv()

# Получение переменных окружения
DB_HOST_RW = os.getenv("DB_HOST_RW")
DB_HOST_RO = os.getenv("DB_HOST_RO")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_PORT = os.getenv("DB_PORT", 5432)  # По умолчанию 5432


def get_connection_rw():
    """Создаёт и возвращает новое подключение к базе данных."""
    return psycopg2.connect(
        host=DB_HOST_RW,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )


def get_connection_ro():
    return psycopg2.connect(
        host=DB_HOST_RO,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )
