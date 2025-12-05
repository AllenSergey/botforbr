import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from handlers import router
from database import db
from server_stats_collector import stats_collector_loop

# Настройка логирования
# Используем только FileHandler, так как при запуске через nohup stdout уже перенаправлен в bot.log
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8')
        # StreamHandler убран, чтобы избежать дублирования при запуске через nohup >> bot.log
    ]
)
logger = logging.getLogger(__name__)

# Глобальный экземпляр бота для использования в других модулях
bot_instance = None


async def main():
    """Основная функция запуска бота"""
    logger.info("=" * 50)
    logger.info("Запуск бота BRHelper")
    logger.info("=" * 50)
    
    # Проверка токена
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не установлен! Создайте файл .env с BOT_TOKEN=ваш_токен")
        return
    
    logger.info("Токен бота найден")
    
    # Инициализация базы данных
    try:
        await db.init_db()
        logger.info("База данных инициализирована")
    except Exception as e:
        logger.error(f"Ошибка при инициализации базы данных: {e}", exc_info=True)
        return
    
    # Инициализация бота и диспетчера
    try:
        global bot_instance
        bot_instance = Bot(token=BOT_TOKEN)
        bot = bot_instance
        dp = Dispatcher(storage=MemoryStorage())
        
        # Регистрация роутера
        dp.include_router(router)
        
        logger.info("Бот инициализирован, роутеры зарегистрированы")
        logger.info("Бот запущен и готов к работе")
        logger.info("=" * 50)
        
        # Запускаем сборщик статистики в фоне
        stats_task = asyncio.create_task(stats_collector_loop(interval_minutes=5))
        logger.info("Сборщик статистики онлайна запущен")
        
        # Запуск polling
        await dp.start_polling(bot, skip_updates=True)
    except Exception as e:
        logger.error(f"Критическая ошибка при работе бота: {e}", exc_info=True)
    finally:
        try:
            # Отменяем задачу сбора статистики
            if 'stats_task' in locals():
                stats_task.cancel()
            await bot.session.close()
            logger.info("Сессия бота закрыта")
        except:
            pass


if __name__ == "__main__":
    asyncio.run(main())

