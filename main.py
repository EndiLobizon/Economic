import logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from config_data import BOT_TOKEN, set_default_commands, load_known_stores
from config_data import context
from handlers.default_handlers import bot_start, bot_help
from handlers.custom_handlers import handle_message, handle_photo, handle_done_receipt_photos, handle_text_edit
from keyboards.inline import button_callback
from utilits import track_user, send_reminder
from data import create_tables_db


logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# Обрабатывает как сжатые, так и несжатые фото
photo_or_file_filter = (
    filters.PHOTO | (filters.Document.IMAGE & ~filters.COMMAND)
)


def main() -> None:
    known, store_list = load_known_stores()
    context.KNOWN_STORES = known
    context.STORE_LIST_FOR_PROMPT = store_list

    application = Application.builder().token(BOT_TOKEN).concurrent_updates(True).build()
    application.post_init = set_default_commands
    application.add_handler(MessageHandler(filters.ALL, track_user), group=1)
    application.add_handler(CommandHandler("start", bot_start))
    application.add_handler(CommandHandler("help", bot_help))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_edit))
    application.add_handler(MessageHandler(photo_or_file_filter, handle_photo))
    # Обработка инлайн-кнопок (все типы действий — редактировать, сохранить и т.д.)
    application.add_handler(CallbackQueryHandler(
        button_callback,
        pattern=r"^(single_receipt|multi_receipt|single_report|save_receipt|edit_receipt|"
                r"edit_field_store_name|edit_field_store_address|edit_field_purchase_date|"
                r"edit_field_total_amount|edit_field_categories|edit_field_items|"
                r"edit_done|back_to_menu|edit_item_name_\d+|edit_item_price_\d+|"
                r"edit_category_name_\d+|edit_category_count_\d+)$|ai_report"
    ))
    application.add_handler(CallbackQueryHandler(handle_done_receipt_photos, pattern="done_receipt_photos"))

    job_queue = application.job_queue
    job_queue.run_repeating(send_reminder, interval=60 * 480, first=60 * 5)

    application.run_polling()


if __name__ == '__main__':
    logging.info('Запуск бота...')
    create_tables_db()
    main()
