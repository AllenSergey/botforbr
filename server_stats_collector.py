"""
Модуль для периодического сбора статистики онлайна серверов
"""
import asyncio
import logging
from database import db
from black_russia_server import BlackRussiaServer

logger = logging.getLogger(__name__)


async def collect_server_stats():
    """Собрать статистику онлайна серверов"""
    try:
        server_api = BlackRussiaServer()
        servers = await server_api.get_all_servers_online()
        
        if not servers:
            logger.warning("Не удалось получить данные серверов для статистики")
            return
        
        total_online = sum(s.get('online', 0) for s in servers)
        await db.save_server_online_stats(servers, total_online)
        
        logger.info(f"Статистика онлайна сохранена: {total_online:,} игроков на {len(servers)} серверах")
    except Exception as e:
        logger.error(f"Ошибка при сборе статистики онлайна: {e}", exc_info=True)


async def stats_collector_loop(interval_minutes: int = 5):
    """Цикл сбора статистики с заданным интервалом"""
    logger.info(f"Запущен сборщик статистики онлайна (интервал: {interval_minutes} минут)")
    
    while True:
        try:
            await collect_server_stats()
            await asyncio.sleep(interval_minutes * 60)
        except Exception as e:
            logger.error(f"Ошибка в цикле сбора статистики: {e}", exc_info=True)
            await asyncio.sleep(60)  # При ошибке ждем минуту перед повтором


if __name__ == "__main__":
    # Для тестирования
    async def test():
        await db.init_db()
        await collect_server_stats()
        stats = await db.get_total_online_history(24)
        print(f"Собрано записей: {len(stats)}")
    
    asyncio.run(test())


