from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import ContextTypes


MAIN_MENU_KEYBOARD = [
    ['📸 Отправить чек'],
    ['📊 Отчёты'],
    ['🎯 Цели'],
    ['⚙️ Настройки']
]


async def send_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply_markup = ReplyKeyboardMarkup(MAIN_MENU_KEYBOARD, resize_keyboard=True)

    if update.message:
        await update.message.reply_text('Вот главное меню. Выберите действие ⬇️', reply_markup=reply_markup)
    else:
        pass

