from telegram import Update
from telegram.ext import ContextTypes
from keyboards.reply import send_main_menu


async def bot_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_name = update.effective_user.full_name
    await update.message.reply_text(f"Привет, {user_name}! 👋\n"
                                    f"Деньги утекают — я их ловлю! 💸🕵️‍♂️\n"
                                    f"Просто скинь фото чека — и я покажу, куда уходят твои деньги 😎\n"
                                    f"Нажимай кнопки ниже, чтобы увидеть магию аналитики 📊✨\n"
                                    f"PS: Если хочешь увидеть больше подробностей о работе бота - "
                                    f"используй команду /help")
    await send_main_menu(update, context)
