"""
Скрипт для импорта новых автомобилей и скинов из папки new_jsons_images
"""
import asyncio
import json
import os
import shutil
import zipfile
from pathlib import Path
from database import db


async def process_vehicle_images(vehicle_id: int, new_images_dir: Path, target_dir: Path, vehicles_zip_path: Path = None):
    """Обработать изображения автомобиля из новой папки"""
    image_name = None
    
    # Сначала проверяем прямую папку с изображениями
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
            if source_path.exists():
                if name.endswith('.zip'):
                    target_path = target_dir / name
                    shutil.copy2(source_path, target_path)
                    image_name = name.replace('.zip', '.png')
                    print(f"  Скопирован архив изображения: {name}")
                    return image_name
                elif name.endswith(('.png', '.jpg', '.jpeg')):
                    archive_name = name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
                    target_path = target_dir / archive_name
                    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        zipf.write(source_path, name)
                    image_name = name
                    print(f"  Создан архив изображения: {archive_name}")
                    return image_name
    
    # Если не нашли, проверяем архивы vehicles.zip
    if vehicles_zip_path and vehicles_zip_path.exists():
        try:
            with zipfile.ZipFile(vehicles_zip_path, 'r') as zip_ref:
                # Ищем архив с изображением внутри vehicles.zip
                possible_names = [
                    f"vehicles/{vehicle_id}.zip",
                    f"vehicles/img_{vehicle_id}.zip",
                ]
                
                for zip_entry in possible_names:
                    if zip_entry in zip_ref.namelist():
                        # Извлекаем во временную папку
                        temp_dir = Path("temp_extract")
                        temp_dir.mkdir(exist_ok=True)
                        extracted_path = temp_dir / Path(zip_entry).name
                        zip_ref.extract(zip_entry, temp_dir)
                        
                        # Перемещаем извлеченный архив в целевую папку
                        final_name = f"img_{vehicle_id}.zip"
                        target_path = target_dir / final_name
                        if extracted_path.exists():
                            shutil.move(str(extracted_path), str(target_path))
                            image_name = final_name.replace('.zip', '.png')
                            print(f"  Извлечен архив изображения из vehicles.zip: {final_name}")
                            # Удаляем временную папку
                            shutil.rmtree(temp_dir, ignore_errors=True)
                            return image_name
        except Exception as e:
            print(f"  Ошибка при обработке vehicles.zip: {e}")
    
    return image_name


async def process_vehicle_images_by_name(image_base_name: str, new_images_dir: Path, target_dir: Path, vehicles_zip_path: Path = None):
    """Обработать изображения автомобиля по базовому имени изображения"""
    image_name = None
    
    # Сначала проверяем прямую папку с изображениями
    if new_images_dir.exists():
        possible_names = [
            f"{image_base_name}.zip",
            f"{image_base_name}.png",
            f"{image_base_name}.jpg",
            f"{image_base_name}.jpeg",
        ]
        
        for name in possible_names:
            source_path = new_images_dir / "vehicles" / name
            if source_path.exists():
                if name.endswith('.zip'):
                    target_path = target_dir / name
                    shutil.copy2(source_path, target_path)
                    image_name = name.replace('.zip', '.png')
                    print(f"  Скопирован архив изображения: {name}")
                    return image_name
                elif name.endswith(('.png', '.jpg', '.jpeg')):
                    archive_name = name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
                    target_path = target_dir / archive_name
                    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        zipf.write(source_path, name)
                    image_name = name
                    print(f"  Создан архив изображения: {archive_name}")
                    return image_name
    
    # Если не нашли, проверяем архивы vehicles.zip
    if vehicles_zip_path and vehicles_zip_path.exists():
        try:
            with zipfile.ZipFile(vehicles_zip_path, 'r') as zip_ref:
                # Ищем архив с изображением внутри vehicles.zip
                zip_entry = f"vehicles/{image_base_name}.zip"
                
                if zip_entry in zip_ref.namelist():
                    # Извлекаем во временную папку
                    temp_dir = Path("temp_extract")
                    temp_dir.mkdir(exist_ok=True)
                    extracted_path = temp_dir / Path(zip_entry).name
                    zip_ref.extract(zip_entry, temp_dir)
                    
                    # Перемещаем извлеченный архив в целевую папку
                    final_name = f"{image_base_name}.zip"
                    target_path = target_dir / final_name
                    if extracted_path.exists():
                        shutil.move(str(extracted_path), str(target_path))
                        image_name = final_name.replace('.zip', '.png')
                        print(f"  Извлечен архив изображения из vehicles.zip: {final_name}")
                        # Удаляем временную папку
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        return image_name
        except Exception as e:
            print(f"  Ошибка при обработке vehicles.zip: {e}")
    
    return image_name


async def process_skin_images_by_name(image_base_name: str, new_images_dir: Path, target_dir: Path, skins_zip_path: Path = None):
    """Обработать изображения скина по базовому имени изображения"""
    image_name = None
    
    # Сначала проверяем прямую папку с изображениями
    if new_images_dir.exists():
        possible_names = [
            f"{image_base_name}.zip",
            f"{image_base_name}.png",
            f"{image_base_name}.jpg",
            f"{image_base_name}.jpeg",
        ]
        
        for name in possible_names:
            source_path = new_images_dir / "skins" / name
            if source_path.exists():
                if name.endswith('.zip'):
                    target_path = target_dir / name
                    shutil.copy2(source_path, target_path)
                    image_name = name.replace('.zip', '.png')
                    print(f"  Скопирован архив изображения: {name}")
                    return image_name
                elif name.endswith(('.png', '.jpg', '.jpeg')):
                    archive_name = name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
                    target_path = target_dir / archive_name
                    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        zipf.write(source_path, name)
                    image_name = name
                    print(f"  Создан архив изображения: {archive_name}")
                    return image_name
    
    # Если не нашли, проверяем архивы skins.zip
    if skins_zip_path and skins_zip_path.exists():
        try:
            with zipfile.ZipFile(skins_zip_path, 'r') as zip_ref:
                # Ищем архив с изображением внутри skins.zip
                zip_entry = f"skins/{image_base_name}.zip"
                
                if zip_entry in zip_ref.namelist():
                    # Извлекаем во временную папку
                    temp_dir = Path("temp_extract")
                    temp_dir.mkdir(exist_ok=True)
                    extracted_path = temp_dir / Path(zip_entry).name
                    zip_ref.extract(zip_entry, temp_dir)
                    
                    # Перемещаем извлеченный архив в целевую папку
                    final_name = f"{image_base_name}.zip"
                    target_path = target_dir / final_name
                    if extracted_path.exists():
                        shutil.move(str(extracted_path), str(target_path))
                        image_name = final_name.replace('.zip', '.png')
                        print(f"  Извлечен архив изображения из skins.zip: {final_name}")
                        # Удаляем временную папку
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        return image_name
        except Exception as e:
            print(f"  Ошибка при обработке skins.zip: {e}")
    
    return image_name


async def process_skin_images(internal_id: int, new_images_dir: Path, target_dir: Path, skins_zip_path: Path = None):
    """Обработать изображения скина из новой папки"""
    image_name = None
    
    # Сначала проверяем прямую папку с изображениями
    if new_images_dir.exists():
        possible_names = [
            f"img_{internal_id}.zip",
            f"img_{internal_id}.png",
            f"img_{internal_id}.jpg",
            f"img_{internal_id}.jpeg",
        ]
        
        for name in possible_names:
            source_path = new_images_dir / "skins" / name
            if source_path.exists():
                if name.endswith('.zip'):
                    target_path = target_dir / name
                    shutil.copy2(source_path, target_path)
                    image_name = name.replace('.zip', '.png')
                    print(f"  Скопирован архив изображения: {name}")
                    return image_name
                elif name.endswith(('.png', '.jpg', '.jpeg')):
                    archive_name = name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
                    target_path = target_dir / archive_name
                    with zipfile.ZipFile(target_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        zipf.write(source_path, name)
                    image_name = name
                    print(f"  Создан архив изображения: {archive_name}")
                    return image_name
    
    # Если не нашли, проверяем архивы skins.zip
    if skins_zip_path and skins_zip_path.exists():
        try:
            with zipfile.ZipFile(skins_zip_path, 'r') as zip_ref:
                # Ищем архив с изображением внутри skins.zip
                zip_entry = f"skins/img_{internal_id}.zip"
                
                if zip_entry in zip_ref.namelist():
                    # Извлекаем во временную папку
                    temp_dir = Path("temp_extract")
                    temp_dir.mkdir(exist_ok=True)
                    extracted_path = temp_dir / Path(zip_entry).name
                    zip_ref.extract(zip_entry, temp_dir)
                    
                    # Перемещаем извлеченный архив в целевую папку
                    final_name = f"img_{internal_id}.zip"
                    target_path = target_dir / final_name
                    if extracted_path.exists():
                        shutil.move(str(extracted_path), str(target_path))
                        image_name = final_name.replace('.zip', '.png')
                        print(f"  Извлечен архив изображения из skins.zip: {final_name}")
                        # Удаляем временную папку
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        return image_name
        except Exception as e:
            print(f"  Ошибка при обработке skins.zip: {e}")
    
    return image_name


async def import_new_vehicles(new_jsons_dir: Path):
    """Импорт новых автомобилей из vehicles.json"""
    # Ищем vehicles.json в корне или в подпапках
    vehicles_file = None
    for path in new_jsons_dir.rglob("vehicles.json"):
        vehicles_file = path
        break
    
    if not vehicles_file or not vehicles_file.exists():
        print(f"Файл vehicles.json не найден в {new_jsons_dir}, пропускаем импорт автомобилей")
        return
    
    print(f"\nЧтение файла {vehicles_file}...")
    try:
        with open(vehicles_file, 'r', encoding='utf-8-sig') as f:
            vehicles = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Ошибка при парсинге JSON: {e}")
        return
    
    print(f"Найдено автомобилей в новом файле: {len(vehicles)}")
    
    # Получаем список существующих ID автомобилей
    existing_vehicles = await db.get_all_vehicles_ids()
    existing_ids = {v['id'] for v in existing_vehicles}
    
    # Поля для импорта
    fields_to_import = [
        'id', 'modelid', 'name', 'market_name', 'cost', 'speed', 
        'acceleration', 'weight', 'epp', 'handlingStock', 
        'handlingComfort', 'handlingSport', 'handlingDrift', 
        'handlingSportPlus'
    ]
    
    imported = 0
    skipped = 0
    errors = 0
    
    # Пути для изображений - ищем в той же папке где находится vehicles.json или в images
    vehicles_dir = vehicles_file.parent
    new_images_dir = vehicles_dir / "images"
    if not new_images_dir.exists():
        # Пробуем найти images в корне new_jsons_dir
        new_images_dir = new_jsons_dir / "images"
    
    # Если папки images нет, проверяем папку vehicles напрямую в корне new_jsons_dir
    if not new_images_dir.exists() and (new_jsons_dir / "vehicles").exists():
        new_images_dir = new_jsons_dir
    
    # Ищем vehicles.zip в той же папке
    vehicles_zip_path = vehicles_dir / "vehicles.zip"
    if not vehicles_zip_path.exists():
        vehicles_zip_path = new_jsons_dir / "vehicles.zip"
    
    target_images_dir = Path("images") / "vehicles"
    target_images_dir.mkdir(parents=True, exist_ok=True)
    
    for vehicle in vehicles:
        try:
            vehicle_id = vehicle.get('id')
            if not vehicle_id:
                skipped += 1
                continue
            
            # Проверяем, новый ли это автомобиль
            if vehicle_id in existing_ids:
                skipped += 1
                continue
            
            # Фильтруем только нужные поля
            vehicle_data = {field: vehicle.get(field) for field in fields_to_import}
            
            # Получаем имя изображения из JSON или используем vehicle_id
            image_name_from_json = vehicle.get('imageName')
            if image_name_from_json:
                # Убираем расширение, если есть
                image_base = image_name_from_json.replace('.png', '').replace('.jpg', '').replace('.jpeg', '')
                # Обрабатываем изображения по imageName из JSON
                image_name = await process_vehicle_images_by_name(image_base, new_images_dir, target_images_dir, vehicles_zip_path)
                # Если не нашли по imageName, пробуем по ID
                if not image_name:
                    image_name = await process_vehicle_images(vehicle_id, new_images_dir, target_images_dir, vehicles_zip_path)
            else:
                # Обрабатываем изображения по ID
                image_name = await process_vehicle_images(vehicle_id, new_images_dir, target_images_dir, vehicles_zip_path)
            
            # Добавляем автомобиль с флагом is_new = True
            success = await db.add_vehicle(vehicle_data, is_new=True, image_name=image_name)
            if success:
                imported += 1
                print(f"  Импортирован новый автомобиль: {vehicle_data.get('name')} (ID: {vehicle_id})")
                if imported % 10 == 0:
                    print(f"  Импортировано: {imported} новых автомобилей...")
            else:
                errors += 1
        except Exception as e:
            errors += 1
            print(f"Ошибка при импорте автомобиля {vehicle.get('id', 'unknown')}: {e}")
    
    print(f"\nИмпорт новых автомобилей завершен!")
    print(f"  Успешно импортировано: {imported}")
    print(f"  Пропущено (уже существуют): {skipped}")
    print(f"  Ошибок: {errors}")


async def import_new_skins(new_jsons_dir: Path):
    """Импорт новых скинов из skins.json"""
    # Ищем skins.json в корне или в подпапках
    skins_file = None
    for path in new_jsons_dir.rglob("skins.json"):
        skins_file = path
        break
    
    if not skins_file or not skins_file.exists():
        print(f"Файл skins.json не найден в {new_jsons_dir}, пропускаем импорт скинов")
        return
    
    print(f"\nЧтение файла {skins_file}...")
    try:
        with open(skins_file, 'r', encoding='utf-8-sig') as f:
            data = json.load(f)
            # Проверяем структуру файла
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
    
    print(f"Найдено скинов в новом файле: {len(skins)}")
    
    # Получаем список существующих ID скинов
    existing_skins = await db.get_all_skins_ids()
    existing_ids = {s['internal_id'] for s in existing_skins}
    
    # Поля для импорта
    fields_to_import = [
        'internalId', 'modelId', 'name', 'description', 'rarity', 'tradeMaxPrice', 'imageName'
    ]
    
    imported = 0
    skipped = 0
    errors = 0
    
    # Пути для изображений - ищем в той же папке где находится skins.json или в images
    skins_dir = skins_file.parent
    new_images_dir = skins_dir / "images"
    if not new_images_dir.exists():
        # Пробуем найти images в корне new_jsons_dir
        new_images_dir = new_jsons_dir / "images"
    
    # Если папки images нет, проверяем папку skins напрямую в корне new_jsons_dir
    if not new_images_dir.exists() and (new_jsons_dir / "skins").exists():
        new_images_dir = new_jsons_dir
    
    # Ищем skins.zip в той же папке
    skins_zip_path = skins_dir / "skins.zip"
    if not skins_zip_path.exists():
        skins_zip_path = new_jsons_dir / "skins.zip"
    
    target_images_dir = Path("images") / "skins"
    target_images_dir.mkdir(parents=True, exist_ok=True)
    
    for skin in skins:
        try:
            internal_id = skin.get('internalId')
            if not internal_id:
                skipped += 1
                continue
            
            # Проверяем, новый ли это скин
            if internal_id in existing_ids:
                skipped += 1
                continue
            
            # Фильтруем только нужные поля
            skin_data = {field: skin.get(field) for field in fields_to_import}
            
            # Получаем имя изображения из JSON или используем internal_id
            image_name_from_json = skin_data.get('imageName')
            if image_name_from_json:
                # Убираем расширение, если есть
                image_base = image_name_from_json.replace('.png', '').replace('.jpg', '').replace('.jpeg', '')
            else:
                image_base = f"img_{internal_id}"
            
            # Обрабатываем изображения (используем imageName из JSON)
            image_name = await process_skin_images_by_name(image_base, new_images_dir, target_images_dir, skins_zip_path)
            
            # Удаляем imageName из skin_data перед сохранением (оно не нужно в БД)
            if 'imageName' in skin_data:
                del skin_data['imageName']
            
            # Добавляем скин с флагом is_new = True
            success = await db.add_skin(skin_data, is_new=True, image_name=image_name)
            if success:
                imported += 1
                print(f"  Импортирован новый скин: {skin_data.get('name')} (ID: {internal_id})")
                if imported % 10 == 0:
                    print(f"  Импортировано: {imported} новых скинов...")
            else:
                errors += 1
        except Exception as e:
            errors += 1
            skin_id = 'unknown'
            if isinstance(skin, dict):
                skin_id = skin.get('internalId', 'unknown')
            print(f"Ошибка при импорте скина {skin_id}: {e}")
    
    print(f"\nИмпорт новых скинов завершен!")
    print(f"  Успешно импортировано: {imported}")
    print(f"  Пропущено (уже существуют): {skipped}")
    print(f"  Ошибок: {errors}")




async def main():
    """Основная функция импорта"""
    print("=" * 60)
    print("Импорт новых элементов из папки new_jsons_images")
    print("=" * 60)
    
    await db.init_db()
    
    # Путь к папке с новыми JSON файлами
    # Проверяем наличие подпапки с датой (например, 18.12)
    import os
    base_dir = Path("new_jsons_images")
    new_jsons_dir = None
    
    if base_dir.exists():
        # Ищем подпапки с датами
        subdirs = [d for d in base_dir.iterdir() if d.is_dir()]
        if subdirs:
            # Берем последнюю по дате модификации или самую новую
            new_jsons_dir = max(subdirs, key=lambda x: x.stat().st_mtime)
            print(f"Найдена папка: {new_jsons_dir}")
        else:
            new_jsons_dir = base_dir
    
    if not new_jsons_dir or not new_jsons_dir.exists():
        print(f"\nОшибка: папка new_jsons_images не найдена или пуста!")
        print("Создайте папку new_jsons_images и поместите туда:")
        print("  - vehicles.json (опционально)")
        print("  - skins.json (опционально)")
        print("  - vehicles/ (папка с архивами изображений автомобилей)")
        print("  - skins/ (папка с архивами изображений скинов)")
        return
    
    # Импортируем новые автомобили
    await import_new_vehicles(new_jsons_dir)
    
    # Импортируем новые скины
    await import_new_skins(new_jsons_dir)
    
    print("\n" + "=" * 60)
    print("Импорт завершен!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())

