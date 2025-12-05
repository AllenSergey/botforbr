"""
Скрипт для импорта данных BLACK PASS из black-pass.json в базу данных
"""
import asyncio
import json
from database import db


async def import_black_pass():
    """Импорт данных BLACK PASS из black-pass.json"""
    await db.init_db()
    
    print("Чтение файла black-pass.json...")
    try:
        with open('black-pass.json', 'r', encoding='utf-8-sig') as f:
            data = json.load(f)
    except FileNotFoundError:
        print("Ошибка: файл black-pass.json не найден!")
        return
    except json.JSONDecodeError as e:
        print(f"Ошибка при парсинге JSON: {e}")
        return
    
    # Импорт сезона
    properties = data.get('Properties', [])
    if not properties:
        print("Ошибка: не найдены данные о сезоне!")
        return
    
    season_data = properties[0]
    season_number = season_data.get('seasonNumber')
    
    if not season_number:
        print("Ошибка: не найден номер сезона!")
        return
    
    print(f"Импорт сезона #{season_number}: {season_data.get('season_name', 'N/A')}")
    
    # Добавляем сезон
    success = await db.add_black_pass_season(season_data)
    if not success:
        print("Ошибка при добавлении сезона!")
        return
    
    print("[OK] Сезон добавлен")
    
    # Импорт делюкс наград
    deluxe_rewards = data.get('DeluxeRewards', [])
    print(f"\nИмпорт делюкс наград: {len(deluxe_rewards)}")
    imported_deluxe = 0
    for reward in deluxe_rewards:
        success = await db.add_black_pass_deluxe_reward(reward, season_number)
        if success:
            imported_deluxe += 1
    print(f"[OK] Импортировано делюкс наград: {imported_deluxe}/{len(deluxe_rewards)}")
    
    # Импорт премиум уровней
    premium_levels = data.get('PremiumLevel', [])
    print(f"\nИмпорт премиум уровней: {len(premium_levels)}")
    imported_premium = 0
    for level in premium_levels:
        success = await db.add_black_pass_premium_level(level, season_number)
        if success:
            imported_premium += 1
        if imported_premium % 10 == 0:
            print(f"  Импортировано премиум уровней: {imported_premium}/{len(premium_levels)}")
    print(f"[OK] Импортировано премиум уровней: {imported_premium}/{len(premium_levels)}")
    
    # Импорт стандартных уровней
    standard_levels = data.get('StandartLevel', [])
    print(f"\nИмпорт стандартных уровней: {len(standard_levels)}")
    imported_standard = 0
    for level in standard_levels:
        success = await db.add_black_pass_standard_level(level, season_number)
        if success:
            imported_standard += 1
        if imported_standard % 10 == 0:
            print(f"  Импортировано стандартных уровней: {imported_standard}/{len(standard_levels)}")
    print(f"[OK] Импортировано стандартных уровней: {imported_standard}/{len(standard_levels)}")
    
    # Импорт задач
    tasks = data.get('Tasks', [])
    print(f"\nИмпорт задач: {len(tasks)}")
    imported_tasks = 0
    daily_tasks = 0
    weekly_tasks = 0
    
    for task in tasks:
        success = await db.add_black_pass_task(task, season_number)
        if success:
            imported_tasks += 1
            task_type = task.get('typeId', 0)
            if task_type in [4, 5, 6, 7, 8, 9, 10, 11, 12, 13]:
                daily_tasks += 1
            elif task_type == 3:
                weekly_tasks += 1
    
    print(f"[OK] Импортировано задач: {imported_tasks}/{len(tasks)}")
    print(f"  - Ежедневных: {daily_tasks}")
    print(f"  - Еженедельных: {weekly_tasks}")
    
    print("\n" + "=" * 50)
    print("Импорт BLACK PASS завершен!")
    print(f"Сезон: #{season_number} - {season_data.get('season_name', 'N/A')}")
    print(f"Делюкс наград: {imported_deluxe}")
    print(f"Премиум уровней: {imported_premium}")
    print(f"Стандартных уровней: {imported_standard}")
    print(f"Задач: {imported_tasks}")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(import_black_pass())

