"""
Скрипт для импорта скинов из skins.json в базу данных
"""
import asyncio
import json
from database import db


async def import_skins():
    """Импорт скинов из skins.json"""
    await db.init_db()
    
    print("Чтение файла skins.json...")
    try:
        with open('skins.json', 'r', encoding='utf-8-sig') as f:
            data = json.load(f)
            # Проверяем структуру файла
            if isinstance(data, dict) and 'array' in data:
                skins = data['array']
            elif isinstance(data, list):
                skins = data
            else:
                print(f"Неожиданная структура JSON файла")
                return
    except FileNotFoundError:
        print("Ошибка: файл skins.json не найден!")
        return
    except json.JSONDecodeError as e:
        print(f"Ошибка при парсинге JSON: {e}")
        return
    
    print(f"Найдено скинов: {len(skins)}")
    
    # Поля для импорта (только те, что прокомментированы)
    fields_to_import = [
        'internalId', 'modelId', 'name', 'description', 'rarity', 'tradeMaxPrice'
    ]
    
    imported = 0
    skipped = 0
    errors = 0
    
    for skin in skins:
        try:
            # Фильтруем только нужные поля
            skin_data = {field: skin.get(field) for field in fields_to_import}
            
            # Проверяем наличие обязательных полей
            if not skin_data.get('internalId') or not skin_data.get('name'):
                skipped += 1
                continue
            
            success = await db.add_skin(skin_data)
            if success:
                imported += 1
                if imported % 100 == 0:
                    print(f"Импортировано: {imported} скинов...")
            else:
                errors += 1
        except Exception as e:
            errors += 1
            skin_id = 'unknown'
            if isinstance(skin, dict):
                skin_id = skin.get('internalId', 'unknown')
            print(f"Ошибка при импорте скина {skin_id}: {e}")
    
    print("\n" + "=" * 50)
    print(f"Импорт завершен!")
    print(f"Успешно импортировано: {imported}")
    print(f"Пропущено: {skipped}")
    print(f"Ошибок: {errors}")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(import_skins())

