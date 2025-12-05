"""
Скрипт для отката миграции - убираем лишние 3 часа
Данные уже были в московском времени, нужно вернуть их обратно
"""
import asyncio
import aiosqlite
from datetime import datetime, timedelta
import pytz

DATABASE_PATH = "database.db"

async def fix_timestamps_back():
    """Убрать лишние 3 часа из timestamp (откатить миграцию)"""
    print("Откатываем миграцию - убираем лишние 3 часа...")
    
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Получаем все уникальные timestamp
        cursor = await db.execute("""
            SELECT DISTINCT timestamp 
            FROM server_online_stats 
            ORDER BY timestamp
        """)
        timestamps = await cursor.fetchall()
        
        print(f"Найдено {len(timestamps)} уникальных timestamp для исправления")
        
        # Создаем словарь для маппинга
        timestamp_map = {}
        
        for (old_timestamp,) in timestamps:
            try:
                # Парсим timestamp
                old_dt = datetime.strptime(old_timestamp, '%Y-%m-%d %H:%M:%S')
                
                # Вычитаем 3 часа (откатываем миграцию)
                new_dt = old_dt - timedelta(hours=3)
                
                # Форматируем обратно
                new_timestamp = new_dt.strftime('%Y-%m-%d %H:%M:%S')
                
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
        
        print(f"\n✅ Исправление завершено!")
        print(f"Обновлено записей: {updated_count}")
        
        # Показываем примеры
        if timestamp_map:
            print("\nПримеры исправления:")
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
    print("Откат миграции - убираем лишние 3 часа")
    print("=" * 60)
    
    # Показываем текущее состояние
    print("\n1. Проверка текущих данных:")
    asyncio.run(check_timestamps())
    
    # Запрашиваем подтверждение
    print("\n2. Внимание!")
    print("   Этот скрипт уберет 3 часа из всех timestamp")
    print("   (откатит предыдущую миграцию)")
    
    response = input("\nПродолжить исправление? (yes/no): ").strip().lower()
    
    if response == 'yes':
        print("\n3. Выполнение исправления:")
        asyncio.run(fix_timestamps_back())
        
        print("\n4. Проверка после исправления:")
        asyncio.run(check_timestamps())
    else:
        print("Исправление отменено.")

