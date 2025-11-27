import logging
from telegram.ext import ContextTypes
from datetime import datetime

async def send_reminder(context: ContextTypes.DEFAULT_TYPE):
    now = datetime.now()
    current_hour = now.hour

    # Не отправлять с 23:00 до 08:00
    if 23 <= current_hour or current_hour < 8:
        logging.info("Ночное время — уведомление не отправлено.")
        return

    users = context.bot_data.get('users', set())
    logging.info(f"Список пользователей для отправки напоминания: {users}")

    for user_id in users:
        try:
            logging.info(f"Отправка напоминания пользователю {user_id}")
            await context.bot.send_message(chat_id=user_id, text="🧾 Когда будете в магазине, не"
                                                                 " забудьте взять чек и отправить его мне!")
        except Exception as e:
            logging.warning(f"Ошибка при отправке напоминания пользователю {user_id}: {e}")
