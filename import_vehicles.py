"""
Скрипт для импорта автомобилей из vehicles.json в базу данных
"""
import asyncio
import json
from database import db


async def import_vehicles():
    """Импорт автомобилей из vehicles.json"""
    await db.init_db()
    
    print("Чтение файла vehicles.json...")
    try:
        with open('vehicles.json', 'r', encoding='utf-8-sig') as f:
            vehicles = json.load(f)
    except FileNotFoundError:
        print("Ошибка: файл vehicles.json не найден!")
        return
    except json.JSONDecodeError as e:
        print(f"Ошибка при парсинге JSON: {e}")
        return
    
    print(f"Найдено автомобилей: {len(vehicles)}")
    
    # Поля для импорта (только те, что прокомментированы)
    fields_to_import = [
        'id', 'modelid', 'name', 'market_name', 'cost', 'speed', 
        'acceleration', 'weight', 'epp', 'handlingStock', 
        'handlingComfort', 'handlingSport', 'handlingDrift', 
        'handlingSportPlus'
    ]
    
    imported = 0
    skipped = 0
    errors = 0
    
    for vehicle in vehicles:
        try:
            # Фильтруем только нужные поля
            vehicle_data = {field: vehicle.get(field) for field in fields_to_import}
            
            # Проверяем наличие обязательных полей
            if not vehicle_data.get('id') or not vehicle_data.get('name'):
                skipped += 1
                continue
            
            success = await db.add_vehicle(vehicle_data)
            if success:
                imported += 1
                if imported % 100 == 0:
                    print(f"Импортировано: {imported} автомобилей...")
            else:
                errors += 1
        except Exception as e:
            errors += 1
            print(f"Ошибка при импорте автомобиля {vehicle.get('id', 'unknown')}: {e}")
    
    print("\n" + "=" * 50)
    print(f"Импорт завершен!")
    print(f"Успешно импортировано: {imported}")
    print(f"Пропущено: {skipped}")
    print(f"Ошибок: {errors}")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(import_vehicles())

