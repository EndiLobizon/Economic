import copy

from data import generate_simple_report, save_to_database
from keyboards.inline.edit_receipt import render_editable_receipt, render_items_keyboard, render_categories_keyboard
from utilits import generate_text


async def handle_single_receipt(query, context):
    context.user_data["state"] = "send_single_photo"
    await query.edit_message_text("Пожалуйста, отправьте фото чека 📷")


async def handle_multi_receipt(query, context):
    context.user_data["state"] = "send_multi_photo"
    context.user_data["photos"] = []
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Готово", callback_data="done_receipt_photos")],
        [InlineKeyboardButton("↩️ Назад", callback_data="back_to_menu")]
    ])

    await query.edit_message_text(
        "Пожалуйста, отправьте 2–5 фото длинного чека.\n"
        "⚠️ Важно: отправляйте фотографии строго по порядку, начиная с верхушки чека и далее вниз."
        " Старайтесь не фотографировать один и тот же товар дважды.\n"
        "Когда закончите — нажмите кнопку  ✅ Готово.",
        reply_markup=keyboard
    )


async def handle_single_report(query, context, update):
    report_text = generate_simple_report(update, context)
    await query.edit_message_text(
        report_text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("↩️ Назад", callback_data="back_to_menu")]
        ])
    )


async def handle_save_receipt(query, context, update):
    receipt_data = context.user_data.get("pending_receipt_data")
    if receipt_data:
        await save_to_database(receipt_data, update)
        context.user_data["pending_receipt_data"] = None
        await query.edit_message_reply_markup(reply_markup=None)
    else:
        await query.edit_message_text("❌ Нет данных для сохранения.")


async def handle_edit_receipt(query, context):
    receipt_data = context.user_data.get("pending_receipt_data")
    context.user_data["edit_receipt_data"] = copy.deepcopy(receipt_data)

    logging.info("🔧 Начато редактирование чека")
    logging.info(f"Исходные данные для редактирования: {context.user_data['edit_receipt_data']}")

    # Рендерим текст и клавиатуру редактирования
    text, keyboard = render_editable_receipt(context.user_data["edit_receipt_data"])

    await query.edit_message_text(
        text=text,
        reply_markup=keyboard
    )


async def handle_edit_field_store_name(query, context):
    context.user_data["edit_field"] = "store_name"
    await query.edit_message_text("✏️ Введите новое название магазина:")


async def handle_edit_field_store_address(query, context):
    context.user_data["edit_field"] = "store_address"
    await query.edit_message_text("✏️ Введите новый адрес магазина:")


async def handle_edit_field_purchase_date(query, context):
    context.user_data["edit_field"] = "purchase_date"
    await query.edit_message_text("✏️ Введите новую дату покупки:")


async def handle_edit_field_items(query, context):
    receipt_data = context.user_data.get("edit_receipt_data", {})
    items = receipt_data.get("items", [])

    if not items:
        await query.edit_message_text("❌ В чеке нет товаров.")
        return

    # Получаем полный текст чека
    text, _ = render_editable_receipt(receipt_data)
    # Получаем клавиатуру с товарами
    keyboard = render_items_keyboard(items)

    await query.edit_message_text(
        text=text + "\n\n🛒 Товары в чеке. Нажмите на название или цену для редактирования:",
        reply_markup=keyboard
    )


async def handle_edit_field_categories(query, context):
    receipt_data = context.user_data.get("edit_receipt_data", {})
    categories = receipt_data.get("categories_summary", [])

    if not categories:
        await query.edit_message_text("❌ В чеке нет категорий.")
        return

    # Получаем полный текст чека
    text, _ = render_editable_receipt(receipt_data)
    # Получаем клавиатуру с категориями
    keyboard = render_categories_keyboard(categories)

    await query.edit_message_text(
        text=text + "\n\n🛒 Категории в чеке. Нажмите на название категории или количество для редактирования:",
        reply_markup=keyboard
    )


async def handle_edit_field_total_amount(query, context):
    context.user_data["edit_field"] = "total_amount"
    await query.edit_message_text("✏️ Введите новую итоговую сумму:")


from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import logging

async def handle_edit_done(query, context):
    """
    Завершение редактирования чека:
    - Берёт актуальные данные из edit_receipt_data
    - Сохраняет их в pending_receipt_data
    - Показывает итоговый текст с кнопками
    """
    # Берём актуальные данные после редактирования
    receipt_data = context.user_data.get("edit_receipt_data")
    if not receipt_data:
        await query.answer("❌ Нет данных для завершения редактирования.")
        logging.warning("handle_edit_done: отсутствуют данные для редактирования")
        return

    # Генерируем текст
    text = generate_text(receipt_data, type_text=2)

    # Сохраняем актуальные данные в pending_receipt_data
    context.user_data["pending_receipt_data"] = receipt_data
    context.user_data["edit_receipt_data"] = None  # сброс состояния редактирования

    # Отправляем пользователю итоговый вариант
    await query.edit_message_text(
        text=text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✏️ Редактировать", callback_data="edit_receipt")],
            [InlineKeyboardButton("💾 Сохранить", callback_data="save_receipt")]
        ])
    )

    await query.answer()
    logging.info("✅ Редактирование завершено. Итоговые данные: %s", receipt_data)



async def handle_edit_item_name(query, context):
    index = int(query.data.replace("edit_item_name_", ""))
    context.user_data["edit_item_index"] = index
    context.user_data["edit_item_field"] = "name"
    await query.edit_message_text(f"✏️ Введите новое название для товара #{index + 1}:")


async def handle_edit_item_price(query, context):
    index = int(query.data.replace("edit_item_price_", ""))
    context.user_data["edit_item_index"] = index
    context.user_data["edit_item_field"] = "price"
    await query.edit_message_text(f"✏️ Введите новую цену для товара #{index + 1}:")


async def handle_edit_category_name(query, context):
    index = int(query.data.replace("edit_category_name_", ""))
    context.user_data["edit_category_index"] = index
    context.user_data["edit_category_field"] = "category"
    await query.edit_message_text(f"✏️ Введите новое название для категории #{index + 1}:")


async def handle_edit_category_count(query, context):
    index = int(query.data.replace("edit_category_count_", ""))
    context.user_data["edit_category_index"] = index
    context.user_data["edit_category_field"] = "count"
    await query.edit_message_text(f"✏️ Введите новое кол-во для категории #{index + 1}:")


async def handle_back_to_menu(query, context):
    context.user_data["state"] = None
    await query.edit_message_text("Выберите действие из меню.")