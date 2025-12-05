"""
Скрипт для подсчета количества команд в базе данных
"""
import asyncio
import aiosqlite
from database import db


async def count_commands():
    """Подсчитать количество команд в базе данных"""
    await db.init_db()
    
    async with aiosqlite.connect(db.db_path) as conn:
        # Общее количество команд
        cursor = await conn.execute("SELECT COUNT(*) FROM commands")
        total_count = (await cursor.fetchone())[0]
        
        # Количество команд по категориям
        cursor = await conn.execute("""
            SELECT category, COUNT(*) as count 
            FROM commands 
            GROUP BY category 
            ORDER BY count DESC
        """)
        categories = await cursor.fetchall()
        
        print(f"{'='*60}")
        print(f"ОБЩЕЕ КОЛИЧЕСТВО КОМАНД: {total_count}")
        print(f"{'='*60}")
        print(f"\nКоличество команд по категориям:\n")
        
        for category, count in categories:
            print(f"  {category:.<40} {count:>4}")
        
        print(f"\n{'='*60}")


if __name__ == "__main__":
    asyncio.run(count_commands())

