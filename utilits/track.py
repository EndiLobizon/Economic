import logging
from telegram import Update
from telegram.ext import ContextTypes


async def track_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if 'users' not in context.bot_data:
        context.bot_data['users'] = set()

    if user_id not in context.bot_data['users']:
        context.bot_data['users'].add(user_id)
        logging.info(f"Пользователь {user_id} добавлен в список активных пользователей.")
    else:
        logging.info(f"Пользователь {user_id} уже в списке активных.")

    logging.info(f"Текущий список пользователей: {context.bot_data['users']}")
