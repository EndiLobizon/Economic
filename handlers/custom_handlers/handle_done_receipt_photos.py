import base64
import logging
from typing import Dict, Any, List

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from api import extract_receipt_data_from_base64
from config_data import OPENAI_API_KEY
from collections import defaultdict
from utilits import with_typing_animation_for_callback
from handlers.custom_handlers.multi_receipt_handler import (
    bytes_to_base64_str,
    safe_list,
    normalize_text,
    detect_address,
    extract_date_from_text,
    safe_get_items,
    safe_get_categories,
    dedupe_items,
    aggregate_categories_from_items,
    compute_sums,
    try_match_total_amount,
    format_receipt_text,
)

# @with_typing_animation_for_callback("🔍 Обрабатываю мульти-чек")
# async def handle_done_receipt_photos(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     logging.info("📷 Обработчик фото запущен")
#
#     user_id = update.effective_user.id
#     query = update.callback_query
#     await query.answer()
#
#     # 🧼 Защита от дублей — сбрасываем state, чтобы второй клик не вызвал повторную обработку
#     context.user_data["state"] = None
#
#     photos = context.user_data.get("photos", [])
#     if not photos:
#         await query.edit_message_text("Вы ещё не отправили ни одного фото.")
#         return
#
#     context.user_data["photos"] = photos[:5]
#
#     # Пробуем вытащить данные только из первого и последнего фото
#     first_last_indices = {0, len(photos) - 1}
#
#     store_info = {}
#     combined_items = []
#     combined_categories = []
#     total_amounts = []
#     valid_address_starts = ["г. ", "г ", "г.", "ул. ", "ул ", "ул.", "просп. ", "просп.", "просп ",
#                             "д. ", "д ", "д."]
#
#     for idx, photo in enumerate(photos):
#         base64_image = base64.b64encode(photo).decode("utf-8")
#         data = await extract_receipt_data_from_base64(base64_image, OPENAI_API_KEY)
#         if not data:
#             continue
#
#         if idx == 0:
#             if not store_info.get("store_name"):
#                 store_info["store_name"] = data.get("store_name", "—")
#             if not store_info.get("store_address"):
#                 store_info["store_address"] = data.get("store_address", "—")
#
#         # 1. Дату ищем только в первом и последнем фото
#         if idx in first_last_indices and not store_info.get("purchase_date"):
#             raw_date = data.get('purchase_date', '').strip()
#             if raw_date and raw_date != 'дд-мм-гггг чч:мм:сс':
#                 store_info["purchase_date"] = raw_date
#
#         # 2. Всегда добавляем товары и категории
#         combined_items.extend(data.get("items", []))
#         combined_categories.extend(data.get("categories_summary", []))
#         total_amounts.append(data.get("total_amount", 0))
#
#     # Удаляем дубликаты товаров по name + price
#     seen = set()
#     unique_items = []
#     duplicates_were_removed = False
#     for item in combined_items:
#         key = (item["name"].strip().lower(), item["price"])
#         if key not in seen:
#             seen.add(key)
#             unique_items.append(item)
#         else:
#             duplicates_were_removed = True  # Были дубликаты
#     combined_items = unique_items
#
#     # Проверка наличия даты
#     if not store_info.get("purchase_date"):
#         store_info["purchase_date"] = "Дата не определена"
#
#     # Проверка адреса
#     raw_address = store_info.get("store_address", "").strip()
#     # Нормализуем (убираем двойные пробелы, лишние символы)
#     normalized_address = raw_address.lower().replace("ё", "е")
#     store_address = "Адрес не распознан"
#     # Проверка начала адреса
#     for valid in valid_address_starts:
#         if normalized_address.startswith(valid):
#             store_address = raw_address
#             break
#
#     # Сбор категорий
#     category_counts = defaultdict(int)
#     for cat in combined_categories:
#         category_counts[cat["category"]] += cat["count"]
#     categories_summary = [{"category": k, "count": v} for k, v in category_counts.items()]
#
#     # Проверка итоговой суммы:
#     # Собираем суммы товаров с учетом скидок
#     sum_items = sum(item["price"] for item in combined_items)
#     sum_discount = sum(
#         item['discount'] for item in combined_items
#         if isinstance(item.get('discount'), (int, float))
#     )
#     sum_with_discount = sum_items - sum_discount
#
#     # Находим точное совпадение итоговой суммы
#     matched_amount = None
#     for amount in total_amounts:
#         if abs(amount - sum_with_discount) < 1:  # допускаем небольшую погрешность
#             matched_amount = amount
#             break
#
#     text = (
#         f"✅ Чек обработан:\n"
#         f"🏪 Магазин: {store_info.get('store_name', '—')}\n"
#         f"📍 Адрес: {store_address}\n"
#         f"📅 Дата покупки: {store_info.get('purchase_date', '—')}\n\n"
#         f"🛒 Товары:\n"
#     )
#
#     for item in combined_items:
#         item_text = f"- {item['name']} — {item['price']} руб"
#         if item.get('discount'):
#             item_text += f" (скидка {item['discount']} руб)"
#         text += item_text + "\n"
#
#     if matched_amount:
#         text += f"\n💰 Сумма: {matched_amount} руб (подтверждено по товарам)\n\n"
#         total_amount_for_save = matched_amount
#     else:
#         # ⬇️ Выбираем наибольшую найденную сумму в чеке (если их несколько)
#         total_from_receipt = max(total_amounts) if total_amounts else 0
#
#         unique_amounts = list(set(total_amounts))
#         text += (
#             f"💰 \nИтоговая сумма не подтверждена.\n"
#             f"📦 Сумма по товарам: {sum_with_discount:.2f} руб\n"
#             f"🧾 Найдено в чеке: {', '.join(map(str, unique_amounts))} руб\n\n"
#         )
#         total_amount_for_save = total_from_receipt
#
#     if categories_summary:
#         text += "\n📦 Категории:\n"
#         for cat in categories_summary:
#             text += f"• {cat['category']}: {cat['count']}\n"
#
#         if duplicates_were_removed:
#             text += "\n⚠️ Внимание: часть товаров могла повториться на фото — возможно дублирование категорий.\n"
#
#     text +=(
#         f"\n📸 Обработано фото: {len(photos)}"
#     )
#
#     # Подготовка данных для сохранения
#     receipt_data_for_save = {
#         "user_id": user_id,
#         "store_name": store_info.get("store_name", "—"),
#         "store_address": store_address,
#         "purchase_date": store_info.get("purchase_date", "Дата не определена"),
#         "total_amount": total_amount_for_save,
#         "items": combined_items,
#         "categories_summary": categories_summary,
#     }
#
#     context.user_data["state"] = None
#     context.user_data["photos"] = []
#
#     if query.message and hasattr(query.message, "reply_text"):
#         await query.message.reply_text(
#             text=text,
#             reply_markup=InlineKeyboardMarkup([
#                 [InlineKeyboardButton("✏️ Редактировать", callback_data="edit_receipt")],
#                 [InlineKeyboardButton("💾 Сохранить", callback_data="save_receipt")]
#             ])
#         )
#     else:
#         # Например, отправить простое уведомление в ответ на callback
#         await query.answer("Исходное сообщение недоступно.", show_alert=True)
#
#     context.user_data["pending_receipt_data"] = receipt_data_for_save
#     # Сохраняем чек временно, ждём выбора пользователя
#     return



@with_typing_animation_for_callback("🔍 Обрабатываю мульти-чек")
async def handle_done_receipt_photos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.info("📷 Обработчик фото запущен")
    user_id = update.effective_user.id
    query = update.callback_query
    if not query:
        logging.warning("Нет callback_query в update")
        return

    await query.answer()
    # Сброс state (защита от повторного клика)
    context.user_data["state"] = None

    photos = context.user_data.get("photos", [])
    if not photos:
        await query.edit_message_text("Вы ещё не отправили ни одного фото.")
        return

    # Максимум 5 фото
    photos = photos[:5]
    context.user_data["photos"] = photos

    store_info: Dict[str, Any] = {}
    collected_items: List[Dict] = []
    collected_categories: List[Dict] = []
    total_amounts: List[float] = []

    # Обрабатываем каждое фото — ожидаем структуру photo: {"id": ..., "data": bytes/bytearray}
    for idx, photo in enumerate(photos):
        # Безопасный доступ к бинарным данным
        binary = None
        if isinstance(photo, dict) and isinstance(photo.get("data"), (bytes, bytearray)):
            binary = bytes(photo["data"])
        elif isinstance(photo, (bytes, bytearray)):
            binary = bytes(photo)
        else:
            logging.warning("Неподдерживаемый формат фото в context.user_data['photos']")
            continue

        b64 = bytes_to_base64_str(binary)
        try:
            data = await extract_receipt_data_from_base64(b64, OPENAI_API_KEY)
        except Exception as e:
            logging.exception("Ошибка вызова extract_receipt_data_from_base64: %s", e)
            data = None

        if not data:
            continue

        # Сохраняем основную информацию (приоритет — первый непустой)
        if idx == 0:
            store_info["store_name"] = normalize_text(data.get("store_name") or data.get("vendor") or "")
            raw_address = data.get("store_address") or data.get("address") or ""
            detected = detect_address(raw_address)
            if detected:
                store_info["store_address"] = detected
            else:
                # если первый не дал — попробуем взять "как есть"
                store_info["store_address"] = normalize_text(raw_address) or ""

        # # Дату пытаемся взять из первого и последнего фото (или любого, если повезёт)
        # if "purchase_date" not in store_info:
        #     raw_date = normalize_text(data.get("purchase_date") or data.get("date") or "")
        #     if raw_date and raw_date.lower() not in ("дд-мм-гггг чч:мм:сс", "—"):
        #         store_info["purchase_date"] = raw_date

        # внутри цикла обработки photos, сразу после data = ...
        # Попробовать найти дату в полях, а если нет — в полном OCR-тексте
        raw_date = normalize_text(data.get("purchase_date") or data.get("date") or "")
        if not raw_date or raw_date.lower() in ("дд-мм-гггг чч:мм:сс", "—"):
            # проверить в тексте (если есть)
            full_text = data.get("raw_text") or data.get("full_text") or data.get("ocr_text") or ""
            found_date = extract_date_from_text(full_text)
            if found_date:
                store_info["purchase_date"] = found_date
        else:
            store_info["purchase_date"] = raw_date

        # Собираем товары и категории
        items = safe_get_items(data)
        cats = safe_get_categories(data)

        collected_items.extend(items)
        collected_categories.extend(cats)

        # Суммы, если есть
        amt = data.get("total_amount") or data.get("total") or data.get("sum")
        try:
            if amt is not None:
                total_amounts.append(float(amt))
        except Exception:
            pass

    # Если дата всё ещё не найдена — пометим
    if not store_info.get("purchase_date"):
        store_info["purchase_date"] = "Дата не определена"

    # Дедупликация товаров (и суммирование количества)
    unique_items, duplicates_removed = dedupe_items(collected_items)

    # Если категории есть из API — агрегируем их, иначе пробуем по товарам
    categories_summary = []
    if collected_categories:
        # агрегируем categories_summary, суммируя counts
        cat_counts = defaultdict(int)
        for c in collected_categories:
            cat_counts[c["category"]] += int(c.get("count", 0))
        categories_summary = [{"category": k, "count": v} for k, v in cat_counts.items()]
    else:
        categories_summary = aggregate_categories_from_items(unique_items)

    # Вычисление сумм
    sums = compute_sums(unique_items)
    logging.debug("Item details for sums: %s", sums.get("item_details"))
    logging.debug("Recognized total amounts from photos: %s", total_amounts)
    matched_amount = try_match_total_amount(total_amounts, sums["sum_with_discount"])
    logging.info("Computed sum_with_discount=%s matched_amount=%s", sums["sum_with_discount"], matched_amount)

    # Попытка найти совпадающую сумму в распознанных total_amounts
    matched_amount = try_match_total_amount(total_amounts, sums["sum_with_discount"])

    # Если matched_amount не найден — берем максимальную найденную (или 0)
    final_total_for_save = matched_amount if matched_amount is not None else (max([a for a in total_amounts if a > 0], default=0.0))

    # Подготовка текста для пользователя
    text = format_receipt_text(
        store_name=store_info.get("store_name", "—"),
        store_address=store_info.get("store_address", "") or "Адрес не распознан",
        purchase_date=store_info.get("purchase_date", "Дата не определена"),
        items=unique_items,
        categories=categories_summary,
        matched_amount=matched_amount,
        computed_sums=sums,
        processed_photos_count=len(photos),
        duplicates_removed=duplicates_removed
    )

    # Данные для временного сохранения (pending)
    receipt_data_for_save = {
        "user_id": user_id,
        "store_name": store_info.get("store_name", "—"),
        "store_address": store_info.get("store_address", "Адрес не распознан"),
        "purchase_date": store_info.get("purchase_date", "Дата не определена"),
        "total_amount": final_total_for_save,
        "items": unique_items,
        "categories_summary": categories_summary,
    }

    # Сброс фотографий и установка pending
    context.user_data["state"] = None
    context.user_data["photos"] = []
    context.user_data["pending_receipt_data"] = receipt_data_for_save

    # Ответ пользователю с кнопками
    try:
        if query.message and hasattr(query.message, "reply_text"):
            await query.message.reply_text(
                text=text,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("✏️ Редактировать", callback_data="edit_receipt")],
                    [InlineKeyboardButton("💾 Сохранить", callback_data="save_receipt")]
                ])
            )
        else:
            await query.answer("Исходное сообщение недоступно.", show_alert=True)
    except Exception as e:
        logging.exception("Ошибка при отправке сообщения пользователю: %s", e)
