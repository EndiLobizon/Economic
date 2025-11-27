from telegram import InlineKeyboardMarkup, InlineKeyboardButton

from api.ai_advisor import generate_insights_from_summary
from data.db_utils import get_user_receipts_summary
from utilits import with_typing_animation_for_callback


@with_typing_animation_for_callback("🤖 Анализируем ваши траты")
async def handle_ai_report(update, context):
    # TODO: Пересмотреть и перенести в callbacks.py
    user_id = str(update.effective_user.id)
    summary_json = get_user_receipts_summary(user_id)

    if summary_json == "[]":
        await update.callback_query.edit_message_text("У вас пока нет сохранённых чеков 📭")
        return

    insights = await generate_insights_from_summary(summary_json)

    await update.callback_query.edit_message_text(
        insights,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("↩️ Назад", callback_data="back_to_menu")]
        ])
    )
