"""
Скрипт для импорта крафтов из craft.json
"""
import asyncio
import json
from database import db


async def import_crafts():
    """Импорт крафтов из craft.json"""
    await db.init_db()
    
    print("Чтение файла craft.json...")
    try:
        with open('craft.json', 'r', encoding='utf-8-sig') as f:
            data = json.load(f)
            items = data.get('items', [])
    except FileNotFoundError:
        print("Ошибка: файл craft.json не найден!")
        return
    except json.JSONDecodeError as e:
        print(f"Ошибка при парсинге JSON: {e}")
        return
    
    print(f"Найдено предметов: {len(items)}")
    
    # Создаем словарь для быстрого поиска названий по internal_id
    items_dict = {}
    for item in items:
        internal_id = item.get('internal_id')
        if internal_id is not None:
            items_dict[internal_id] = {
                'name': item.get('item_name', 'Неизвестно'),
                'description': item.get('item_description', '')
            }
    
    print(f"Создан словарь из {len(items_dict)} предметов")
    
    imported = 0
    skipped = 0
    errors = 0
    
    for item in items:
        try:
            internal_id = item.get('internal_id')
            if not internal_id:
                skipped += 1
                continue
            
            # Пропускаем предметы с visibility = 0
            if item.get('visibility', 1) == 0:
                skipped += 1
                continue
            
            # Обрабатываем компоненты - заменяем component_id на названия
            components = []
            crafting_components = item.get('crafting_components', [])
            
            for component in crafting_components:
                component_id = component.get('component_id')
                quantity = component.get('required_quantity', 0)
                
                if component_id is not None:
                    # Ищем название компонента в словаре
                    component_info = items_dict.get(component_id)
                    if component_info:
                        components.append({
                            'name': component_info['name'],
                            'quantity': quantity
                        })
                    else:
                        # Если не нашли, используем ID как название
                        components.append({
                            'name': f"Предмет #{component_id}",
                            'quantity': quantity
                        })
            
            # Формируем данные для добавления
            craft_data = {
                'internal_id': internal_id,
                'item_name': item.get('item_name', 'Без названия'),
                'item_description': item.get('item_description', ''),
                'crafting_cost': item.get('crafting_cost', 0),
                'crafting_exp': item.get('crafting_exp', 0),
                'crafting_time_sec': item.get('crafting_time_sec', 0),
                'crafting_chance_percent': item.get('crafting_chance_percent', 0),
                'components': components,
                'item_category': item.get('item_category', 0),
                'item_class_id': item.get('item_class_id', 0),
                'visibility': item.get('visibility', 1)
            }
            
            success = await db.add_craft(craft_data)
            if success:
                imported += 1
                if imported % 50 == 0:
                    print(f"Импортировано: {imported} крафтов...")
            else:
                errors += 1
        except Exception as e:
            errors += 1
            item_id = item.get('internal_id', 'unknown')
            print(f"Ошибка при импорте крафта {item_id}: {e}")
    
    print("\n" + "=" * 50)
    print(f"Импорт завершен!")
    print(f"Успешно импортировано: {imported}")
    print(f"Пропущено: {skipped}")
    print(f"Ошибок: {errors}")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(import_crafts())

