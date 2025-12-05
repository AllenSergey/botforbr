"""
Скрипт для миграции timestamp в таблице server_online_stats в московское время
Предполагается, что старые данные были в UTC, поэтому добавляем +3 часа
"""
import asyncio
import aiosqlite
from datetime import datetime, timedelta
from time_utils import moscow_strftime
import pytz

DATABASE_PATH = "database.db"

async def migrate_timestamps():
    """Мигрировать все timestamp в московское время"""
    print("Начинаем миграцию timestamp в московское время...")
    
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Получаем все уникальные timestamp
        cursor = await db.execute("""
            SELECT DISTINCT timestamp 
            FROM server_online_stats 
            ORDER BY timestamp
        """)
        timestamps = await cursor.fetchall()
        
        print(f"Найдено {len(timestamps)} уникальных timestamp для миграции")
        
        # Создаем словарь для маппинга старых timestamp на новые
        timestamp_map = {}
        
        for (old_timestamp,) in timestamps:
            try:
                # Парсим старый timestamp (предполагаем что это UTC)
                # Формат: 'YYYY-MM-DD HH:MM:SS'
                old_dt = datetime.strptime(old_timestamp, '%Y-%m-%d %H:%M:%S')
                
                # Предполагаем, что старые данные были в UTC
                # Конвертируем в московское время (UTC+3)
                utc_dt = pytz.utc.localize(old_dt)
                moscow_dt = utc_dt.astimezone(pytz.timezone('Europe/Moscow'))
                
                # Форматируем в строку
                new_timestamp = moscow_strftime(moscow_dt)
                
                timestamp_map[old_timestamp] = new_timestamp
                
            except Exception as e:
                print(f"Ошибка при обработке timestamp '{old_timestamp}': {e}")
                continue
        
        print(f"Подготовлено {len(timestamp_map)} маппингов для обновления")
        
        # Обновляем все записи
        updated_count = 0
        for old_ts, new_ts in timestamp_map.items():
            try:
                cursor = await db.execute("""
                    UPDATE server_online_stats 
                    SET timestamp = ? 
                    WHERE timestamp = ?
                """, (new_ts, old_ts))
                
                updated_count += cursor.rowcount
                
            except Exception as e:
                print(f"Ошибка при обновлении timestamp '{old_ts}': {e}")
                continue
        
        await db.commit()
        
        print(f"\n✅ Миграция завершена!")
        print(f"Обновлено записей: {updated_count}")
        
        # Показываем примеры до и после
        if timestamp_map:
            print("\nПримеры миграции:")
            for i, (old, new) in enumerate(list(timestamp_map.items())[:5]):
                print(f"  {old} -> {new}")
            if len(timestamp_map) > 5:
                print(f"  ... и еще {len(timestamp_map) - 5} timestamp")


async def check_timestamps():
    """Проверить текущие timestamp в базе"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute("""
            SELECT MIN(timestamp) as first, MAX(timestamp) as last, COUNT(*) as total
            FROM server_online_stats
        """)
        row = await cursor.fetchone()
        
        if row:
            print(f"Текущие данные в базе:")
            print(f"  Первая запись: {row[0]}")
            print(f"  Последняя запись: {row[1]}")
            print(f"  Всего записей: {row[2]}")


if __name__ == "__main__":
    print("=" * 60)
    print("Миграция timestamp в московское время")
    print("=" * 60)
    
    # Показываем текущее состояние
    print("\n1. Проверка текущих данных:")
    asyncio.run(check_timestamps())
    
    # Запрашиваем подтверждение
    print("\n2. Внимание!")
    print("   Этот скрипт добавит +3 часа ко всем timestamp в таблице server_online_stats")
    print("   (предполагается, что старые данные были в UTC)")
    
    response = input("\nПродолжить миграцию? (yes/no): ").strip().lower()
    
    if response == 'yes':
        print("\n3. Выполнение миграции:")
        asyncio.run(migrate_timestamps())
        
        print("\n4. Проверка после миграции:")
        asyncio.run(check_timestamps())
    else:
        print("Миграция отменена.")

