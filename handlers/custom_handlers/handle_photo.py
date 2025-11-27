import base64
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from api import extract_receipt_data_from_base64
from config_data import OPENAI_API_KEY
from utilits import with_typing_animation_for_message, generate_text



async def get_telegram_image(update, context):
    if update.message.photo:
        return await context.bot.get_file(update.message.photo[-1].file_id)
    if update.message.document and update.message.document.mime_type.startswith("image/"):
        return await context.bot.get_file(update.message.document.file_id)
    return None


@with_typing_animation_for_message("🔍 Обрабатываю чек", allowed_states=["send_single_photo"])
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.info(f"handle_photo вызван, state = {context.user_data.get('state')}")
    logging.info("📷 Обработчик фото запущен")
    user_id = update.effective_user.id

    if context.user_data.get("state") == "send_single_photo":
        telegram_file = await get_telegram_image(update, context)
        if not telegram_file:
            await update.message.reply_text("❌ Пожалуйста, отправьте изображение чека.")
            return

        byte_stream = await telegram_file.download_as_bytearray()
        base64_image = base64.b64encode(byte_stream).decode("utf-8")

        receipt_data = await extract_receipt_data_from_base64(base64_image, OPENAI_API_KEY)
        if receipt_data is None:
            logging.error("❌ Получен пустой ответ от OpenAI.")
            await update.message.reply_text("❌ Не удалось распознать данные из чека. Попробуйте ещё раз.")
            return

        if not isinstance(receipt_data, dict):
            logging.error("❌ Получен невалидный JSON от OpenAI.")
            await update.message.reply_text("❌ Не удалось распознать данные из чека. Попробуйте ещё раз.")
            return

        # Добавляем user_id из контекста
        receipt_data["user_id"] = user_id

        # Проверяем данные
        if receipt_data:
            logging.info(
                f"✅ Чек успешно обработан для user_id={user_id}, найдено {len(receipt_data.get('items', []))} товаров."
            )

            text = generate_text(receipt_data, 1)

            await update.message.reply_text(
                text=text,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✏️ Редактировать", callback_data="edit_receipt")],
                    [InlineKeyboardButton("💾 Сохранить", callback_data="save_receipt")]
                ])
            )
        else:
            await update.message.reply_text("❌ Не удалось распознать чек. Попробуйте снова.")

        context.user_data["pending_receipt_data"] = receipt_data
        return


    elif context.user_data.get("state") == "send_multi_photo":
        # Ваша функция для множественных фото
        telegram_file = await get_telegram_image(update, context)
        if not telegram_file:
            await update.message.reply_text("❌ Пожалуйста, отправьте изображение чека.")
            return

        photos = context.user_data.setdefault("photos", [])

        # ⛔️ Проверка, не достигли ли лимита
        if len(photos) >= 5:
            await update.message.reply_text(
                "⛔️ Вы уже загрузили 5 фото. Нажмите ✅ Готово для начала обработки или ↩️ Назад")
            return


        byte_stream = await telegram_file.download_as_bytearray()
        photos.append(byte_stream)

        if len(photos) == 5:
            # Как только достигли 5, подскажем пользователю, что всё
            await update.message.reply_text(
                f"📸 Фото 5 из 5 получено. Дальнейшая загрузка невозможна.\nНачать обработку?",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ Да", callback_data="done_receipt_photos")],
                    [InlineKeyboardButton("↩️ Назад", callback_data="back_to_menu")]
                ])
            )
        elif len(photos) < 5:
            await update.message.reply_text(
                f"📸 Фото {len(photos)} из 5 получено. Отправьте ещё или нажмите ✅ Готово.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✅ Готово", callback_data="done_receipt_photos")],
                    [InlineKeyboardButton("↩️ Назад", callback_data="back_to_menu")]
                ])
            )
    else:
        await update.message.reply_text("Пожалуйста, сначала выберите действие через меню.")