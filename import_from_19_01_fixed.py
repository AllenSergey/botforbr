"""
Скрипт для импорта новых тачек и скинов из папки 19.01.26
Сравнивает с данными из 18.12, чтобы найти действительно новые записи
Обрабатывает изображения и помечает как новые только новые записи
"""
import asyncio
import json
import aiosqlite
import shutil
import zipfile
from pathlib import Path
from database import db


async def get_ids_from_json(file_path: Path) -> set:
    """Получить множество ID из JSON файла"""
    if not file_path.exists():
        return set()
    
    try:
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            data = json.load(f)
            
        if isinstance(data, dict) and 'array' in data:
            items = data['array']
        elif isinstance(data, list):
            items = data
        else:
            return set()
        
        # Для vehicles используем 'id', для skins - 'internalId'
        if items and isinstance(items[0], dict):
            if 'id' in items[0]:
                return {item.get('id') for item in items if item.get('id')}
            elif 'internalId' in items[0]:
                return {item.get('internalId') for item in items if item.get('internalId')}
    except Exception as e:
        print(f"Ошибка при чтении {file_path}: {e}")
    
    return set()


async def process_vehicle_images(vehicle_id: int, new_images_dir: Path, target_dir: Path, vehicles_zip_path: Path = None):
    """Обработать изображения автомобиля"""
    image_name = None
    
    if new_images_dir.exists():
        possible_names = [
            f"img_{vehicle_id}.zip",
            f"{vehicle_id}.zip",
            f"img_{vehicle_id}.png",
            f"img_{vehicle_id}.jpg",
            f"img_{vehicle_id}.jpeg",
        ]
        
        for name in possible_names:
            source_path = new_images_dir / "vehicles" / name
            if not source_path.exists():
                source_path = new_images_dir / name
            
            if source_path.exists():
                if name.endswith('.zip'):
                    target_path = target_dir / name
                    shutil.copy2(source_path, target_path)
                    image_name = name.replace('.zip', '.png')
                    return image_name
                elif name.endswith(('.png', '.jpg', '.jpeg')):
                    archive_name = name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
                    target_path = target_dir / archive_name
                    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        zipf.write(source_path, name)
                    image_name = name
                    return image_name
    
    # Проверяем vehicles.zip
    if vehicles_zip_path and vehicles_zip_path.exists():
        try:
            with zipfile.ZipFile(vehicles_zip_path, 'r') as zipf:
                # Ищем в подпапке vehicles/ и в корне
                possible_paths = [
                    f"vehicles/img_{vehicle_id}.zip",
                    f"vehicles/{vehicle_id}.zip",
                    f"vehicles/img_{vehicle_id}.png",
                    f"vehicles/img_{vehicle_id}.jpg",
                    f"img_{vehicle_id}.zip",
                    f"{vehicle_id}.zip",
                    f"img_{vehicle_id}.png",
                    f"{vehicle_id}.png",
                    f"img_{vehicle_id}.jpg",
                    f"{vehicle_id}.jpg",
                ]
                for path_in_zip in possible_paths:
                    if path_in_zip in zipf.namelist():
                        # Извлекаем файл
                        if path_in_zip.endswith('.zip'):
                            # Если это уже zip внутри zip, просто копируем
                            target_path = target_dir / f"img_{vehicle_id}.zip"
                            with open(target_path, 'wb') as f:
                                f.write(zipf.read(path_in_zip))
                            image_name = f"img_{vehicle_id}.png"
                            print(f"    Извлечено изображение из архива: {path_in_zip}")
                            return image_name
                        else:
                            # Если это изображение, создаем zip архив
                            target_path = target_dir / f"img_{vehicle_id}.zip"
                            with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zip_out:
                                # Сохраняем с правильным именем внутри архива
                                file_name = path_in_zip.split('/')[-1]  # Берем только имя файла
                                zip_out.writestr(file_name, zipf.read(path_in_zip))
                            image_name = file_name.replace('.jpg', '.png')
                            print(f"    Создан архив изображения из: {path_in_zip}")
                            return image_name
        except Exception as e:
            print(f"  Ошибка при обработке vehicles.zip: {e}")
    
    return image_name


async def process_vehicle_images_by_name(image_base_name: str, new_images_dir: Path, target_dir: Path, vehicles_zip_path: Path = None):
    """Обработать изображения автомобиля по базовому имени изображения"""
    image_name = None
    
    if new_images_dir.exists():
        possible_names = [
            f"{image_base_name}.zip",
            f"{image_base_name}.png",
            f"{image_base_name}.jpg",
            f"{image_base_name}.jpeg",
        ]
        
        for name in possible_names:
            source_path = new_images_dir / "vehicles" / name
            if not source_path.exists():
                source_path = new_images_dir / name
            
            if source_path.exists():
                if name.endswith('.zip'):
                    target_path = target_dir / name
                    shutil.copy2(source_path, target_path)
                    image_name = name.replace('.zip', '.png')
                    return image_name
                elif name.endswith(('.png', '.jpg', '.jpeg')):
                    archive_name = name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
                    target_path = target_dir / archive_name
                    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        zipf.write(source_path, name)
                    image_name = name
                    return image_name
    
    # Проверяем vehicles.zip
    if vehicles_zip_path and vehicles_zip_path.exists():
        try:
            with zipfile.ZipFile(vehicles_zip_path, 'r') as zipf:
                possible_paths = [
                    f"vehicles/{image_base_name}.zip",
                    f"vehicles/{image_base_name}.png",
                    f"vehicles/{image_base_name}.jpg",
                    f"{image_base_name}.zip",
                    f"{image_base_name}.png",
                    f"{image_base_name}.jpg",
                ]
                for path_in_zip in possible_paths:
                    if path_in_zip in zipf.namelist():
                        if path_in_zip.endswith('.zip'):
                            target_path = target_dir / f"{image_base_name}.zip"
                            with open(target_path, 'wb') as f:
                                f.write(zipf.read(path_in_zip))
                            image_name = f"{image_base_name}.png"
                            print(f"    Извлечено изображение из архива: {path_in_zip}")
                            return image_name
                        else:
                            target_path = target_dir / f"{image_base_name}.zip"
                            with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zip_out:
                                file_name = path_in_zip.split('/')[-1]
                                zip_out.writestr(file_name, zipf.read(path_in_zip))
                            image_name = file_name.replace('.jpg', '.png')
                            print(f"    Создан архив изображения из: {path_in_zip}")
                            return image_name
        except Exception as e:
            print(f"  Ошибка при обработке vehicles.zip: {e}")
    
    return image_name


async def process_skin_images(internal_id: int, new_images_dir: Path, target_dir: Path, skins_zip_path: Path = None):
    """Обработать изображения скина"""
    image_name = None
    
    if new_images_dir.exists():
        possible_names = [
            f"img_{internal_id}.zip",
            f"{internal_id}.zip",
            f"img_{internal_id}.png",
            f"img_{internal_id}.jpg",
            f"img_{internal_id}.jpeg",
        ]
        
        for name in possible_names:
            source_path = new_images_dir / "skins" / name
            if not source_path.exists():
                source_path = new_images_dir / name
            
            if source_path.exists():
                if name.endswith('.zip'):
                    target_path = target_dir / name
                    shutil.copy2(source_path, target_path)
                    image_name = name.replace('.zip', '.png')
                    return image_name
                elif name.endswith(('.png', '.jpg', '.jpeg')):
                    archive_name = name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
                    target_path = target_dir / archive_name
                    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        zipf.write(source_path, name)
                    image_name = name
                    return image_name
    
    # Проверяем skins.zip
    if skins_zip_path and skins_zip_path.exists():
        try:
            with zipfile.ZipFile(skins_zip_path, 'r') as zipf:
                # Ищем в подпапке skins/ и в корне
                possible_paths = [
                    f"skins/img_{internal_id}.zip",
                    f"skins/{internal_id}.zip",
                    f"skins/img_{internal_id}.png",
                    f"skins/img_{internal_id}.jpg",
                    f"img_{internal_id}.zip",
                    f"{internal_id}.zip",
                    f"img_{internal_id}.png",
                    f"{internal_id}.png",
                    f"img_{internal_id}.jpg",
                    f"{internal_id}.jpg",
                ]
                for path_in_zip in possible_paths:
                    if path_in_zip in zipf.namelist():
                        # Извлекаем файл
                        if path_in_zip.endswith('.zip'):
                            # Если это уже zip внутри zip, просто копируем
                            target_path = target_dir / f"img_{internal_id}.zip"
                            with open(target_path, 'wb') as f:
                                f.write(zipf.read(path_in_zip))
                            image_name = f"img_{internal_id}.png"
                            print(f"    Извлечено изображение из архива: {path_in_zip}")
                            return image_name
                        else:
                            # Если это изображение, создаем zip архив
                            target_path = target_dir / f"img_{internal_id}.zip"
                            with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zip_out:
                                # Сохраняем с правильным именем внутри архива
                                file_name = path_in_zip.split('/')[-1]  # Берем только имя файла
                                zip_out.writestr(file_name, zipf.read(path_in_zip))
                            image_name = file_name.replace('.jpg', '.png')
                            print(f"    Создан архив изображения из: {path_in_zip}")
                            return image_name
        except Exception as e:
            print(f"  Ошибка при обработке skins.zip: {e}")
    
    return image_name


async def process_skin_images_by_name(image_base_name: str, new_images_dir: Path, target_dir: Path, skins_zip_path: Path = None):
    """Обработать изображения скина по базовому имени изображения"""
    image_name = None
    
    if new_images_dir.exists():
        possible_names = [
            f"{image_base_name}.zip",
            f"{image_base_name}.png",
            f"{image_base_name}.jpg",
            f"{image_base_name}.jpeg",
        ]
        
        for name in possible_names:
            source_path = new_images_dir / "skins" / name
            if not source_path.exists():
                source_path = new_images_dir / name
            
            if source_path.exists():
                if name.endswith('.zip'):
                    target_path = target_dir / name
                    shutil.copy2(source_path, target_path)
                    image_name = name.replace('.zip', '.png')
                    return image_name
                elif name.endswith(('.png', '.jpg', '.jpeg')):
                    archive_name = name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
                    target_path = target_dir / archive_name
                    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        zipf.write(source_path, name)
                    image_name = name
                    return image_name
    
    # Проверяем skins.zip
    if skins_zip_path and skins_zip_path.exists():
        try:
            with zipfile.ZipFile(skins_zip_path, 'r') as zipf:
                possible_paths = [
                    f"skins/{image_base_name}.zip",
                    f"skins/{image_base_name}.png",
                    f"skins/{image_base_name}.jpg",
                    f"{image_base_name}.zip",
                    f"{image_base_name}.png",
                    f"{image_base_name}.jpg",
                ]
                for path_in_zip in possible_paths:
                    if path_in_zip in zipf.namelist():
                        if path_in_zip.endswith('.zip'):
                            target_path = target_dir / f"{image_base_name}.zip"
                            with open(target_path, 'wb') as f:
                                f.write(zipf.read(path_in_zip))
                            image_name = f"{image_base_name}.png"
                            return image_name
                        else:
                            target_path = target_dir / f"{image_base_name}.zip"
                            with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zip_out:
                                file_name = path_in_zip.split('/')[-1]
                                zip_out.writestr(file_name, zipf.read(path_in_zip))
                            image_name = file_name.replace('.jpg', '.png')
                            return image_name
        except Exception as e:
            print(f"  Ошибка при обработке skins.zip: {e}")
    
    return image_name


async def import_vehicles_from_folder(folder_path: Path, old_folder_path: Path, existing_vehicles_ids: set):
    """Импорт тачек из vehicles.json в указанной папке"""
    vehicles_file = folder_path / "vehicles.json"
    
    if not vehicles_file.exists():
        print(f"⚠ Файл vehicles.json не найден в {folder_path}")
        return
    
    # Получаем ID из старого файла 18.12
    old_vehicles_file = old_folder_path / "vehicles.json"
    old_vehicles_ids = await get_ids_from_json(old_vehicles_file)
    print(f"Найдено тачек в файле 18.12: {len(old_vehicles_ids)}")
    
    print("Чтение файла vehicles.json из 19.01.26...")
    try:
        with open(vehicles_file, 'r', encoding='utf-8-sig') as f:
            vehicles = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Ошибка при парсинге JSON: {e}")
        return
    
    print(f"Найдено автомобилей в файле 19.01.26: {len(vehicles)}")
    
    # Находим новые тачки (которых не было в 18.12)
    new_vehicles_ids = set()
    for vehicle in vehicles:
        vehicle_id = vehicle.get('id')
        if vehicle_id and vehicle_id not in old_vehicles_ids:
            new_vehicles_ids.add(vehicle_id)
    
    print(f"Найдено новых тачек (не было в 18.12): {len(new_vehicles_ids)}")
    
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
    
    # Пути для изображений
    new_images_dir = folder_path / "images"
    if not new_images_dir.exists():
        new_images_dir = folder_path
    
    vehicles_zip_path = folder_path / "vehicles.zip"
    target_images_dir = Path("images") / "vehicles"
    target_images_dir.mkdir(parents=True, exist_ok=True)
    
    for vehicle in vehicles:
        try:
            vehicle_data = {field: vehicle.get(field) for field in fields_to_import}
            
            if not vehicle_data.get('id') or not vehicle_data.get('name'):
                skipped += 1
                continue
            
            vehicle_id = vehicle_data['id']
            is_new_vehicle = vehicle_id in new_vehicles_ids
            
            # Обрабатываем изображения только для новых тачек
            image_name = None
            if is_new_vehicle:
                # Получаем imageName из JSON
                image_name_from_json = vehicle.get('imageName')
                if image_name_from_json:
                    # Убираем расширение
                    image_base = image_name_from_json.replace('.png', '').replace('.jpg', '').replace('.jpeg', '')
                    image_name = await process_vehicle_images_by_name(image_base, new_images_dir, target_images_dir, vehicles_zip_path)
                # Если не нашли по imageName, пробуем по ID
                if not image_name:
                    image_name = await process_vehicle_images(vehicle_id, new_images_dir, target_images_dir, vehicles_zip_path)
            
            if is_new_vehicle:
                # Добавляем новую тачку с флагом is_new=True
                success = await db.add_vehicle(vehicle_data, is_new=True, image_name=image_name)
                if success:
                    imported_new += 1
                    print(f"  ✓ Новый: {vehicle_data.get('name')} (ID: {vehicle_id})")
            else:
                # Обновляем существующую тачку БЕЗ флага is_new (остается 0)
                # Но сохраняем image_name если он был установлен ранее
                existing = await db.get_vehicle_by_id(vehicle_id)
                if existing:
                    image_name = existing.get('image_name')  # Сохраняем старое изображение
                success = await db.add_vehicle(vehicle_data, is_new=False, image_name=image_name)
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


async def import_skins_from_folder(folder_path: Path, old_folder_path: Path, existing_skins_ids: set):
    """Импорт скинов из skins.json в указанной папке"""
    skins_file = folder_path / "skins.json"
    
    if not skins_file.exists():
        print(f"⚠ Файл skins.json не найден в {folder_path}")
        return
    
    # Получаем ID из старого файла 18.12
    old_skins_file = old_folder_path / "skins.json"
    old_skins_ids = await get_ids_from_json(old_skins_file)
    print(f"Найдено скинов в файле 18.12: {len(old_skins_ids)}")
    
    print("\nЧтение файла skins.json из 19.01.26...")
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
    
    print(f"Найдено скинов в файле 19.01.26: {len(skins)}")
    
    # Находим новые скины (которых не было в 18.12)
    new_skins_ids = set()
    for skin in skins:
        skin_id = skin.get('internalId')
        if skin_id and skin_id not in old_skins_ids:
            new_skins_ids.add(skin_id)
    
    print(f"Найдено новых скинов (не было в 18.12): {len(new_skins_ids)}")
    
    fields_to_import = [
        'internalId', 'modelId', 'name', 'description', 'rarity', 'tradeMaxPrice'
    ]
    
    imported_new = 0
    updated_existing = 0
    skipped = 0
    errors = 0
    
    # Пути для изображений
    new_images_dir = folder_path / "images"
    if not new_images_dir.exists():
        new_images_dir = folder_path
    
    skins_zip_path = folder_path / "skins.zip"
    target_images_dir = Path("images") / "skins"
    target_images_dir.mkdir(parents=True, exist_ok=True)
    
    for skin in skins:
        try:
            skin_data = {field: skin.get(field) for field in fields_to_import}
            
            if not skin_data.get('internalId') or not skin_data.get('name'):
                skipped += 1
                continue
            
            skin_id = skin_data['internalId']
            is_new_skin = skin_id in new_skins_ids
            
            # Обрабатываем изображения только для новых скинов
            image_name = None
            if is_new_skin:
                # Получаем imageName из JSON
                image_name_from_json = skin.get('imageName')
                if image_name_from_json:
                    # Убираем расширение
                    image_base = image_name_from_json.replace('.png', '').replace('.jpg', '').replace('.jpeg', '')
                    image_name = await process_skin_images_by_name(image_base, new_images_dir, target_images_dir, skins_zip_path)
                # Если не нашли по imageName, пробуем по ID
                if not image_name:
                    image_name = await process_skin_images(skin_id, new_images_dir, target_images_dir, skins_zip_path)
            
            if is_new_skin:
                # Добавляем новый скин с флагом is_new=True
                success = await db.add_skin(skin_data, is_new=True, image_name=image_name)
                if success:
                    imported_new += 1
                    print(f"  ✓ Новый: {skin_data.get('name')} (ID: {skin_id})")
            else:
                # Обновляем существующий скин БЕЗ флага is_new (остается 0)
                # Но сохраняем image_name если он был установлен ранее
                existing = await db.get_skin_by_id(skin_id)
                if existing:
                    image_name = existing.get('image_name')  # Сохраняем старое изображение
                success = await db.add_skin(skin_data, is_new=False, image_name=image_name)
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
    print("Сравнение с данными из 18.12 для поиска новых записей")
    print("=" * 60)
    
    await db.init_db()
    
    # Сначала получаем список существующих записей ДО импорта
    print("\nПолучение списка существующих записей в базе...")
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
    
    # Пути к папкам
    old_folder_path = Path("new_jsons_images/18.12")
    new_folder_path = Path("new_jsons_images/19.01.26")
    
    if not old_folder_path.exists():
        print(f"⚠ Внимание: папка {old_folder_path} не найдена!")
        print("Будут использоваться только записи, которых нет в текущей базе")
    
    if not new_folder_path.exists():
        print(f"Ошибка: папка {new_folder_path} не найдена!")
        return
    
    # Импортируем тачки (передаем список существующих ID и путь к старой папке)
    await import_vehicles_from_folder(new_folder_path, old_folder_path, existing_vehicles_ids)
    
    # Импортируем скины (передаем список существующих ID и путь к старой папке)
    await import_skins_from_folder(new_folder_path, old_folder_path, existing_skins_ids)
    
    print("\n" + "=" * 60)
    print("Импорт завершен!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
