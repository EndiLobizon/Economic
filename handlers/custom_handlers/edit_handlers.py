import logging
from typing import Any, Callable, Dict, List, Optional

from telegram import Update, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from keyboards.inline.edit_receipt import (
    render_editable_receipt,
    render_items_keyboard,
    render_categories_keyboard,
)

# ---- Константы ключей состояния ----
# вместо разбросанных строк "edit_field" и т.п. — используем константы
# (убрал/переименовал ключ — меняешь одну переменную)
KEY_EDIT_RECEIPT = "edit_receipt_data"
KEY_EDIT_FIELD = "edit_field"  # main fields (store_name, store_address, purchase_date, total_amount)
KEY_EDIT_ITEM_FIELD = "edit_item_field"
KEY_EDIT_ITEM_INDEX = "edit_item_index"
KEY_EDIT_CATEGORY_FIELD = "edit_category_field"
KEY_EDIT_CATEGORY_INDEX = "edit_category_index"


# ---- Парсеры / валидаторы ----
# ничего не меняет, но оставляет возможность добавить очистку
def parse_identity(value: str) -> str:
    return value


def parse_float(value: str) -> float:
    # Заменяет запятую на точку и пытается привести к float. В случае ошибки бросает ValueError с понятным сообщением
    try:
        sanitized = value.replace(",", ".")
        return float(sanitized)
    except ValueError as exc:
        raise ValueError(f"Невозможно распарсить число: {value}") from exc


def parse_int(value: str) -> int:
    # Пытается привести к целым числам аналогично с parse_float
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"Невозможно распарсить целое: {value}") from exc


# ---- Конфигурация полей для простых edit (main fields) ----
# упрощает добавление нового поля: просто добавь ключ => парсер
MAIN_FIELD_PARSERS: Dict[str, Callable[[str], Any]] = {
    "store_name": parse_identity,
    "store_address": parse_identity,
    "purchase_date": parse_identity,  # здесь можно добавить парсер дат если нужно
    "total_amount": parse_float,
}


# ---- Вспомогательные функции ----
# безопасно берёт user.id (на случай, если effective_user почему-то отсутствует)
def _get_user_id(update: Update) -> Optional[int]:
    try:
        return update.effective_user.id
    except Exception:
        return None


def _ensure_edit_receipt_data(context: ContextTypes.DEFAULT_TYPE) -> None:
    # гарантирует, что context.user_data[KEY_EDIT_RECEIPT] существует и является словарём
    if KEY_EDIT_RECEIPT not in context.user_data:
        context.user_data[KEY_EDIT_RECEIPT] = {}


# ---- Отправка текста и клавиатуры пользователю ----
async def _render_and_reply(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    text: str = None,
    keyboard: InlineKeyboardMarkup = None
) -> None:
    """
    Перерисовать чек и отправить сообщение.
    Если text не передан — рендерим весь чек.
    Если keyboard не передан — используем клавиатуру render_editable_receipt.
    """
    if text is None or keyboard is None:
        try:
            text, default_keyboard = render_editable_receipt(context.user_data[KEY_EDIT_RECEIPT])
            if keyboard is None:
                keyboard = default_keyboard
        except Exception:
            logging.exception("Ошибка при рендере чека")
            await update.message.reply_text("Произошла ошибка при обновлении чека.")
            return

    try:
        await update.message.reply_text(text=text, reply_markup=keyboard)
    except Exception:
        logging.exception("Ошибка при отправке сообщения пользователю")


# ---- Универсальная логика редактирования простого поля ----
async def handle_text_edit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Универсальная обработка редактирования основного поля чека (магазин, адрес, дата, сумма).
    Использует MAIN_FIELD_PARSERS для проверки/преобразования значения.
    """
    user_id = _get_user_id(update) # безопасно берем user_id
    edit_field = context.user_data.get(KEY_EDIT_FIELD)
    new_value_raw = update.message.text.strip() if update.message and update.message.text else ""

    logging.info("✍️ handle_text_edit user=%s field=%s raw=%s", user_id, edit_field, new_value_raw)

    if not edit_field:
        # если нет edit_field кидаем ошибку пользователю и в логи, дальше return
        logging.warning("handle_text_edit: отсутствует поле для редактирования")
        await update.message.reply_text("❌ Не задано поле для редактирования.")
        return

    parser = MAIN_FIELD_PARSERS.get(edit_field)
    if parser is None:
        # если нет парсера — пользователь пытается редактировать неизвестное поле → сообщение + сброс состояния
        logging.warning("Неизвестное поле редактирования: %s", edit_field)
        await update.message.reply_text("❌ Неизвестное поле редактирования.")
        context.user_data[KEY_EDIT_FIELD] = None
        return

    _ensure_edit_receipt_data(context) # проверяем нашей функцией,
    # что context.user_data[KEY_EDIT_RECEIPT] существует и является словарём

    try:
        parsed_value = parser(new_value_raw)
    except Exception as e:
        # если парсер бросает ValueError, ловим и возвращаем пользователю объяснение
        logging.warning("Ошибка парсинга для поля %s: %s", edit_field, e)
        await update.message.reply_text(f"❌ Неверный формат значения: {e}")
        return

    # обновляем
    context.user_data[KEY_EDIT_RECEIPT][edit_field] = parsed_value
    context.user_data[KEY_EDIT_FIELD] = None  # сброс состояния

    logging.info("🆕 Обновлённые данные чека (user=%s): %s", user_id, context.user_data[KEY_EDIT_RECEIPT])

    # перерисовка / ответ
    await _render_and_reply(update, context)


# ---- Универсальная логика редактирования элемента списка (items / categories) ----
async def _handle_list_element_edit(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    section_key: str,
    index_key: str,
    field_state_key: str,
    field_parsers: Dict[str, Callable[[str], Any]],
    keyboard_renderer: Callable[[List[Dict[str, Any]]], InlineKeyboardMarkup],
    return_to_section: bool = False
) -> None:
    """
    Generic handler for editing an element in a list inside edit_receipt_data.
    - section_key: ключ в edit_receipt_data, например "items" или "categories_summary"
    - index_key: ключ состояния с индексом, например KEY_EDIT_ITEM_INDEX
    - field_state_key: ключ состояния с именем поля, например KEY_EDIT_ITEM_FIELD
    - field_parsers: mapping field_name -> parser
    - keyboard_renderer: функция, принимающая список элементов и возвращающая inline keyboard
    """
    # берем user_id, field_name, index, new_value_raw
    user_id = _get_user_id(update)
    new_value_raw = update.message.text.strip() if update.message and update.message.text else ""
    field_name = context.user_data.get(field_state_key)
    index = context.user_data.get(index_key)

    logging.info(
        "✍️ _handle_list_element_edit user=%s section=%s field=%s index=%s raw=%s",
        user_id, section_key, field_name, index, new_value_raw
    )

    if field_name is None or index is None:
        # Проверяет, что field_name и index присутствуют — если нет — возвращает ошибку
        await update.message.reply_text("❌ Ошибка: элемент или поле не указаны.")
        logging.error("Недопустимое состояние редактирования: field=%s index=%s", field_name, index)
        return

    _ensure_edit_receipt_data(context) # Гарантирует наличие edit_receipt_data
    section: List[Dict[str, Any]] = context.user_data[KEY_EDIT_RECEIPT].get(section_key, []) # Берёт section

    if not isinstance(section, list) or index < 0 or index >= len(section):
        # если section не список или индекс вне диапазона → ошибка
        await update.message.reply_text("❌ Ошибка: элемент не найден.")
        logging.error("Элемент не найден: section=%s index=%s", section_key, index)
        return

    parser = field_parsers.get(field_name) # Находит парсер
    if parser is None:
        # если нет → ошибка
        logging.warning("Неизвестное поле для редактирования в секции %s: %s", section_key, field_name)
        await update.message.reply_text("❌ Неизвестное поле для редактирования.")
        return

    try:
        # Пытается распарсить
        parsed_value = parser(new_value_raw)
    except Exception as e:
        # при ошибке возвращает пользователю сообщение
        logging.warning("Ошибка парсинга для поля %s: %s", field_name, e)
        await update.message.reply_text(f"❌ Неверный формат значения: {e}")
        return

    # Обновляем запись
    section[index][field_name] = parsed_value
    context.user_data.pop(field_state_key, None)
    context.user_data.pop(index_key, None)
    context.user_data[KEY_EDIT_RECEIPT][section_key] = section

    # Рендерим текст и клавиатуру с актуальными данными
    try:
        text, _ = render_editable_receipt(context.user_data[KEY_EDIT_RECEIPT])
        keyboard = keyboard_renderer(section)
    except Exception:
        logging.exception("Ошибка при рендере секции")
        await update.message.reply_text("Произошла ошибка при обновлении секции.")
        return

    await _render_and_reply(update, context, text=text, keyboard=keyboard)

# ---- Конкретные обёртки для items и categories ----
ITEM_FIELD_PARSERS = {
    "name": parse_identity,
    "price": parse_float,
    # в будущем можно добавить "quantity" -> parse_int и т.д.
}

CATEGORY_FIELD_PARSERS = {
    "category": parse_identity,
    "count": parse_int,
}


async def handle_item_edit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _handle_list_element_edit(
        update=update,
        context=context,
        section_key="items",
        index_key=KEY_EDIT_ITEM_INDEX,
        field_state_key=KEY_EDIT_ITEM_FIELD,
        field_parsers=ITEM_FIELD_PARSERS,
        keyboard_renderer=render_items_keyboard,
        return_to_section=True
    )


async def handle_category_edit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _handle_list_element_edit(
        update=update,
        context=context,
        section_key="categories_summary",
        index_key=KEY_EDIT_CATEGORY_INDEX,
        field_state_key=KEY_EDIT_CATEGORY_FIELD,
        field_parsers=CATEGORY_FIELD_PARSERS,
        keyboard_renderer=render_categories_keyboard,
        return_to_section=True
    )
