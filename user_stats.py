"""
Модуль для обновления статистики пользователей
"""
from database import db
from aiogram.types import Message, CallbackQuery


async def update_user_activity(user_id: int, username: str = None, 
                               first_name: str = None, last_name: str = None,
                               action_type: str = "message"):
    """Обновить активность пользователя"""
    try:
        await db.update_user_stats(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            action_type=action_type
        )
    except Exception as e:
        # Логируем ошибку, но не прерываем выполнение
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при обновлении статистики пользователя {user_id}: {e}", exc_info=True)

