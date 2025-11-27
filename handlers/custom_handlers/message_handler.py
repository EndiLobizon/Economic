import logging

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from keyboards.inline.edit_receipt import render_editable_receipt, render_items_keyboard, render_categories_keyboard
from .message_router import show_report_menu, show_receipt_menu
from handlers.custom_handlers.edit_handlers import (
    handle_text_edit,
    handle_item_edit,
    handle_category_edit,
)


COMMANDS = {
    '📸 Отправить чек': show_receipt_menu,
    '📊 Отчёты': show_report_menu,
    '🎯 Цели': lambda u, c: u.message.reply_text("Функция в разработке."),
    '⚙️ Настройки': lambda u, c: u.message.reply_text("Функция в разработке.")
}


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text
    user_id = update.effective_user.id

    # редактирование
    if context.user_data.get("edit_field"):
        return await handle_text_edit(update, context)
    if context.user_data.get("edit_item_field") is not None:
        return await handle_item_edit(update, context)
    if context.user_data.get("edit_category_field") is not None:
        return await handle_category_edit(update, context)

    logging.info(f'Получено сообщение от пользователя {user_id}: {text}')

    # команды
    if text in COMMANDS:
        logging.info(f"Команда от {user_id}: {text}")
        return await COMMANDS[text](update, context)

    logging.warning(f"Неизвестная команда: {text}")
    await update.message.reply_text("Пожалуйста, используйте кнопки меню.")
    return None

# async def handle_text_edit(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     edit_field = context.user_data.get("edit_field")
#     new_value = update.message.text.strip()
#
#     logging.info(f"✍️ handle_text_edit: поле для редактирования: {edit_field}")
#     logging.info(f"💾 Новое значение: {new_value}")
#
#     if "edit_receipt_data" not in context.user_data:
#         context.user_data["edit_receipt_data"] = {}
#
#     # 🔧 Редактирование основного поля (магазин, адрес, дата, сумма)
#     if edit_field:
#         if edit_field == "store_name":
#             context.user_data["edit_receipt_data"]["store_name"] = new_value
#         elif edit_field == "store_address":
#             context.user_data["edit_receipt_data"]["store_address"] = new_value
#         elif edit_field == "purchase_date":
#             context.user_data["edit_receipt_data"]["purchase_date"] = new_value
#         elif edit_field == "total_amount":
#             context.user_data["edit_receipt_data"]["total_amount"] = new_value
#         else:
#             logging.warning(f"❓ Неизвестное поле редактирования: {edit_field}")
#
#         context.user_data["edit_field"] = None
#
#         logging.info(f"🆕 Обновлённые данные чека: {context.user_data['edit_receipt_data']}")
#
#         try:
#             text, keyboard = render_editable_receipt(context.user_data["edit_receipt_data"])
#             await update.message.reply_text(text=text, reply_markup=keyboard)
#         except Exception as e:
#             logging.error(f"❌ Ошибка при перерисовке чека: {e}")
#             await update.message.reply_text("Произошла ошибка при обновлении чека.")
#
#
# async def handle_item_edit(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     new_value = update.message.text.strip()
#     item_field = context.user_data.get("edit_item_field")
#     index = context.user_data.get("edit_item_index")
#     items = context.user_data.get("edit_receipt_data", {}).get("items", [])
#
#     # 🛡 Проверки
#     if item_field is None or index is None or index >= len(items):
#         await update.message.reply_text("❌ Ошибка: товар не найден.")
#         logging.error(f"❌ Недопустимое редактирование товара. Поле: {item_field}, Индекс: {index}")
#         return
#
#     try:
#         if item_field == "name":
#             items[index]["name"] = new_value
#         elif item_field == "price":
#             items[index]["price"] = float(new_value)
#         else:
#             logging.warning(f"❓ Неизвестное поле товара: {item_field}")
#             await update.message.reply_text("❌ Неизвестное поле для редактирования.")
#             return
#
#         logging.info(f"✅ Обновлён товар #{index}: {items[index]}")
#
#         # Сброс состояния
#         context.user_data.pop("edit_item_field", None)
#         context.user_data.pop("edit_item_index", None)
#
#         # Обновлённый интерфейс
#         text, _ = render_editable_receipt(context.user_data["edit_receipt_data"])
#         keyboard = render_items_keyboard(items)
#         await update.message.reply_text(text=text, reply_markup=keyboard)
#
#     except Exception as e:
#         logging.error(f"❌ Ошибка при редактировании товара #{index}: {e}")
#         await update.message.reply_text("❌ Произошла ошибка при обновлении товара.")
#
#
# async def handle_category_edit(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     new_value = update.message.text.strip()
#     category_field = context.user_data.get("edit_category_field")
#     index = context.user_data.get("edit_category_index")
#     categories = context.user_data.get("edit_receipt_data", {}).get("categories_summary", [])
#
#     # 🛡 Проверки
#     if category_field is None or index is None or index >= len(categories):
#         await update.message.reply_text("❌ Ошибка: категория не найдена.")
#         logging.error(f"❌ Недопустимое редактирование категории. Поле: {category_field}, Индекс: {index}")
#         return
#
#     try:
#         if category_field == "category":
#             categories[index]["category"] = new_value
#         elif category_field == "count":
#             categories[index]["count"] = int(new_value)
#         else:
#             logging.warning(f"❓ Неизвестное поле категории: {category_field}")
#             await update.message.reply_text("❌ Неизвестное поле для редактирования.")
#             return
#
#         logging.info(f"✅ Обновлён товар #{index}: {categories[index]}")
#
#         # Сброс состояния
#         context.user_data.pop("edit_category_field", None)
#         context.user_data.pop("edit_category_index", None)
#
#         # Обновлённый интерфейс
#         text, _ = render_editable_receipt(context.user_data["edit_receipt_data"])
#         keyboard = render_categories_keyboard(categories)
#         await update.message.reply_text(text=text, reply_markup=keyboard)
#
#     except Exception as e:
#         logging.error(f"❌ Ошибка при редактировании категории #{index}: {e}")
#         await update.message.reply_text("❌ Произошла ошибка при обновлении категории.")