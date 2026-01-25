"""
Скрипт для импорта новых тачек и скинов из папки 19.01.26
Сначала сбрасывает флаг is_new для всех существующих записей,
затем импортирует новые из указанной папки с флагом is_new=True
"""
import asyncio
import json
import aiosqlite
from pathlib import Path
from database import db


async def import_vehicles_from_folder(folder_path: Path, existing_vehicles_ids: set):
    """Импорт тачек из vehicles.json в указанной папке"""
    vehicles_file = folder_path / "vehicles.json"
    
    if not vehicles_file.exists():
        print(f"⚠ Файл vehicles.json не найден в {folder_path}")
        return
    
    print("Чтение файла vehicles.json...")
    try:
        with open(vehicles_file, 'r', encoding='utf-8-sig') as f:
            vehicles = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Ошибка при парсинге JSON: {e}")
        return
    
    print(f"Найдено автомобилей: {len(vehicles)}")
    
    fields_to_import = [
        'id', 'modelid', 'name', 'market_name', 'cost', 'speed', 
        'acceleration', 'weight', 'epp', 'handlingStock', 
        'handlingComfort', 'handlingSport', 'handlingDrift', 
        'handlingSportPlus'
    ]
    
    imported_new = 0
    updated_existing = 0
    skipped = 0
    errors = 0
    
    for vehicle in vehicles:
        try:
            vehicle_data = {field: vehicle.get(field) for field in fields_to_import}
            
            if not vehicle_data.get('id') or not vehicle_data.get('name'):
                skipped += 1
                continue
            
            vehicle_id = vehicle_data['id']
            is_new_vehicle = vehicle_id not in existing_vehicles_ids
            
            if is_new_vehicle:
                # Добавляем новую тачку с флагом is_new=True
                success = await db.add_vehicle(vehicle_data, is_new=True)
                if success:
                    imported_new += 1
            else:
                # Обновляем существующую тачку БЕЗ флага is_new (остается 0)
                success = await db.add_vehicle(vehicle_data, is_new=False)
                if success:
                    updated_existing += 1
            
            if (imported_new + updated_existing) % 100 == 0:
                print(f"Обработано: {imported_new + updated_existing} тачек...")
                
        except Exception as e:
            errors += 1
            print(f"Ошибка при импорте тачки {vehicle.get('id', 'unknown')}: {e}")
    
    print(f"\nИмпорт тачек завершен!")
    print(f"  Новых добавлено (помечено как новое): {imported_new}")
    print(f"  Обновлено существующих (без флага новое): {updated_existing}")
    print(f"  Пропущено: {skipped}")
    print(f"  Ошибок: {errors}")


async def import_skins_from_folder(folder_path: Path, existing_skins_ids: set):
    """Импорт скинов из skins.json в указанной папке"""
    skins_file = folder_path / "skins.json"
    
    if not skins_file.exists():
        print(f"⚠ Файл skins.json не найден в {folder_path}")
        return
    
    print("\nЧтение файла skins.json...")
    try:
        with open(skins_file, 'r', encoding='utf-8-sig') as f:
            data = json.load(f)
            if isinstance(data, dict) and 'array' in data:
                skins = data['array']
            elif isinstance(data, list):
                skins = data
            else:
                print(f"Неожиданная структура JSON файла")
                return
    except json.JSONDecodeError as e:
        print(f"Ошибка при парсинге JSON: {e}")
        return
    
    print(f"Найдено скинов: {len(skins)}")
    
    fields_to_import = [
        'internalId', 'modelId', 'name', 'description', 'rarity', 'tradeMaxPrice'
    ]
    
    imported_new = 0
    updated_existing = 0
    skipped = 0
    errors = 0
    
    for skin in skins:
        try:
            skin_data = {field: skin.get(field) for field in fields_to_import}
            
            if not skin_data.get('internalId') or not skin_data.get('name'):
                skipped += 1
                continue
            
            skin_id = skin_data['internalId']
            is_new_skin = skin_id not in existing_skins_ids
            
            if is_new_skin:
                # Добавляем новый скин с флагом is_new=True
                success = await db.add_skin(skin_data, is_new=True)
                if success:
                    imported_new += 1
            else:
                # Обновляем существующий скин БЕЗ флага is_new (остается 0)
                success = await db.add_skin(skin_data, is_new=False)
                if success:
                    updated_existing += 1
            
            if (imported_new + updated_existing) % 100 == 0:
                print(f"Обработано: {imported_new + updated_existing} скинов...")
                
        except Exception as e:
            errors += 1
            skin_id = skin.get('internalId', 'unknown') if isinstance(skin, dict) else 'unknown'
            print(f"Ошибка при импорте скина {skin_id}: {e}")
    
    print(f"\nИмпорт скинов завершен!")
    print(f"  Новых добавлено (помечено как новое): {imported_new}")
    print(f"  Обновлено существующих (без флага новое): {updated_existing}")
    print(f"  Пропущено: {skipped}")
    print(f"  Ошибок: {errors}")


async def main():
    """Основная функция"""
    print("=" * 60)
    print("Импорт тачек и скинов из папки 19.01.26")
    print("=" * 60)
    
    await db.init_db()
    
    # Сначала получаем список существующих записей ДО импорта
    print("Получение списка существующих записей в базе...")
    existing_vehicles_ids = set()
    existing_skins_ids = set()
    
    async with aiosqlite.connect(db.db_path) as conn:
        # Получаем ID всех существующих тачек
        cursor = await conn.execute("SELECT id FROM vehicles")
        rows = await cursor.fetchall()
        existing_vehicles_ids = {row[0] for row in rows}
        
        # Получаем ID всех существующих скинов
        cursor = await conn.execute("SELECT internal_id FROM skins")
        rows = await cursor.fetchall()
        existing_skins_ids = {row[0] for row in rows}
    
    print(f"Найдено существующих тачек: {len(existing_vehicles_ids)}")
    print(f"Найдено существующих скинов: {len(existing_skins_ids)}")
    
    # Сбрасываем флаги is_new для всех существующих записей
    print("\nСброс флага 'Новое' для всех записей...")
    async with aiosqlite.connect(db.db_path) as conn:
        # Сбрасываем is_new для всех vehicles
        cursor = await conn.execute("UPDATE vehicles SET is_new = 0")
        vehicles_updated = cursor.rowcount
        await conn.commit()
        
        # Сбрасываем is_new для всех skins
        cursor = await conn.execute("UPDATE skins SET is_new = 0")
        skins_updated = cursor.rowcount
        await conn.commit()
        
        print(f"✓ Сброшен флаг is_new для {vehicles_updated} тачек")
        print(f"✓ Сброшен флаг is_new для {skins_updated} скинов")
        print()
    
    # Путь к папке с новыми данными
    folder_path = Path("new_jsons_images/19.01.26")
    
    if not folder_path.exists():
        print(f"Ошибка: папка {folder_path} не найдена!")
        return
    
    # Импортируем тачки (передаем список существующих ID)
    await import_vehicles_from_folder(folder_path, existing_vehicles_ids)
    
    # Импортируем скины (передаем список существующих ID)
    await import_skins_from_folder(folder_path, existing_skins_ids)
    
    print("\n" + "=" * 60)
    print("Импорт завершен!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
