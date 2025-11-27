from functools import wraps
import asyncio
import logging

def with_typing_animation_for_message(text_to_show, *, allowed_states=None):
    """
    allowed_states — список состояний, при которых показывать анимацию.
    Если None — всегда показывать.
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(update, context, *args, **kwargs):
            state = context.user_data.get("state")
            if not (hasattr(update, "message") and update.message):
                return await func(update, context, *args, **kwargs)

            if allowed_states is not None and state not in allowed_states:
                # Если состояние не разрешено — сразу вызов функции без анимации
                return await func(update, context, *args, **kwargs)

            typing_message = await update.message.reply_text(text_to_show)

            async def animate():
                i = 0
                while True:
                    dots = '.' * (i % 4)
                    try:
                        logging.debug(f"Попытка редактирования: '{text_to_show + dots}'")
                        await typing_message.edit_text(text_to_show + dots)
                    except Exception as e:
                        logging.debug(f"Ошибка редактирования анимации: {e}")
                    await asyncio.sleep(0.5)
                    i += 1

            task = asyncio.create_task(animate())

            try:
                result = await func(update, context, *args, **kwargs)
                return result
            finally:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                try:
                    await typing_message.delete()
                except Exception as e:
                    logging.debug(f"Ошибка удаления сообщения с анимацией: {e}")

        return wrapper
    return decorator


def with_typing_animation_for_callback(text_to_show):
    def decorator(func):
        @wraps(func)
        async def wrapper(update, context, *args, **kwargs):
            if not (hasattr(update, "callback_query") and update.callback_query):
                # Если нет callback_query — просто вызываем функцию
                return await func(update, context, *args, **kwargs)

            message_obj = update.callback_query.message

            typing_message = await message_obj.reply_text(text_to_show)

            async def animate():
                i = 0
                while True:
                    dots = '.' * (i % 4)
                    try:
                        await typing_message.edit_text(text_to_show + dots)
                    except Exception as e:
                        logging.debug(f"Ошибка редактирования анимации: {e}")
                    await asyncio.sleep(0.5)
                    i += 1

            task = asyncio.create_task(animate())

            try:
                result = await func(update, context, *args, **kwargs)
                return result
            finally:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                try:
                    await typing_message.delete()
                except Exception as e:
                    logging.debug(f"Ошибка удаления сообщения с анимацией: {e}")

        return wrapper
    return decorator