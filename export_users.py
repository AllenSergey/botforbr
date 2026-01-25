"""
Скрипт для выгрузки ID пользователей из базы данных в текстовый файл
"""
import asyncio
import aiosqlite
import os
from dotenv import load_dotenv

load_dotenv()
DATABASE_PATH = os.getenv("DATABASE_PATH", "database.db")


async def export_user_ids(output_file: str = "users_ids.txt"):
    """Выгрузка ID пользователей из БД в файл"""
    print(f"Подключение к базе данных: {DATABASE_PATH}")
    
    try:
        async with aiosqlite.connect(DATABASE_PATH) as db:
            # Получаем все user_id из таблицы users_stats
            cursor = await db.execute("""
                SELECT DISTINCT user_id 
                FROM users_stats 
                ORDER BY user_id
            """)
            
            rows = await cursor.fetchall()
            user_ids = [row[0] for row in rows]
            
            if not user_ids:
                print("В базе данных не найдено пользователей!")
                return
            
            print(f"Найдено пользователей: {len(user_ids)}")
            
            # Записываем в файл
            print(f"Запись в файл {output_file}...")
            with open(output_file, 'w', encoding='utf-8') as f:
                for user_id in user_ids:
                    f.write(f"{user_id}\n")
            
            print(f"✅ Успешно выгружено {len(user_ids)} ID пользователей в файл {output_file}")
            print(f"Первый ID: {user_ids[0]}")
            print(f"Последний ID: {user_ids[-1]}")
            
    except FileNotFoundError:
        print(f"❌ Ошибка: файл базы данных {DATABASE_PATH} не найден!")
    except Exception as e:
        print(f"❌ Ошибка при выгрузке: {e}")


async def main():
    """Основная функция"""
    print("="*60)
    print("ВЫГРУЗКА ID ПОЛЬЗОВАТЕЛЕЙ ИЗ БАЗЫ ДАННЫХ")
    print("="*60)
    await export_user_ids()


if __name__ == "__main__":
    asyncio.run(main())
