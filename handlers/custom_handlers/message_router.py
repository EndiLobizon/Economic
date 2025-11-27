from telegram import InlineKeyboardMarkup, InlineKeyboardButton


async def show_receipt_menu(update, context):
    context.user_data['state'] = 'choose_receipt_type'
    await update.message.reply_text(
        "Выберите тип чека:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🧾 Короткий чек", callback_data="single_receipt")],
            [InlineKeyboardButton("📜 Длинный чек", callback_data="multi_receipt")],
            [InlineKeyboardButton("↩️ Назад", callback_data="back_to_menu")]
        ])
    )


async def show_report_menu(update, context):
    context.user_data['state'] = 'my_report'
    await update.message.reply_text(
        "Выберите тип отчёта:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🧾 Простой отчёт", callback_data="single_report")],
            [InlineKeyboardButton("🧠 Умный отчёт от ИИ", callback_data="ai_report")],
            [InlineKeyboardButton("↩️ Назад", callback_data="back_to_menu")]
        ])
    )