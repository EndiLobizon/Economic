import logging

from telegram import Update
from telegram.ext import ContextTypes
from handlers.custom_handlers.handle_ai import handle_ai_report
from handlers.custom_handlers import callbacks


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    logging.info(f"📩 Получен callback: {query.data}")
    await query.answer()

    if not query.message:
        return

    # Словарь для простых callback'ов (query + context)
    simple_callbacks = {
        "single_receipt": callbacks.handle_single_receipt,
        "multi_receipt": callbacks.handle_multi_receipt,
        "edit_receipt": callbacks.handle_edit_receipt,
        "edit_field_store_name": callbacks.handle_edit_field_store_name,
        "edit_field_store_address": callbacks.handle_edit_field_store_address,
        "edit_field_purchase_date": callbacks.handle_edit_field_purchase_date,
        "edit_field_items": callbacks.handle_edit_field_items,
        "edit_field_categories": callbacks.handle_edit_field_categories,
        "edit_field_total_amount": callbacks.handle_edit_field_total_amount,
        "edit_done": callbacks.handle_edit_done,
        "back_to_menu": callbacks.handle_back_to_menu
    }

    if query.data in simple_callbacks:
        await simple_callbacks[query.data](query, context)
    elif query.data in ["single_report"]:
        await callbacks.handle_single_report(query, context, update)
    elif query.data in ["ai_report"]:
        await handle_ai_report(update, context)
    elif query.data in ["save_receipt"]:
        await callbacks.handle_save_receipt(query, context, update)
    elif query.data.startswith("edit_item_name_"):
        await callbacks.handle_edit_item_name(query, context)
    elif query.data.startswith("edit_item_price_"):
        await callbacks.handle_edit_item_price(query, context)
    elif query.data.startswith("edit_category_name_"):
        await callbacks.handle_edit_category_name(query, context)
    elif query.data.startswith("edit_category_count_"):
        await callbacks.handle_edit_category_count(query, context)
    else:
        logging.warning(f"⚠️ Для callback '{query.data}' нет обработчика")