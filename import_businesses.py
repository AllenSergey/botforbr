"""
Скрипт для импорта бизнесов из bot.sql в новую базу данных
"""
import re
import asyncio
from database import db


def parse_sql_file(filename: str):
    """Парсит SQL файл и извлекает данные из таблицы all_biz"""
    businesses = []
    
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Находим INSERT INTO all_biz
    pattern = r"INSERT INTO `all_biz`[^;]+;"
    match = re.search(pattern, content, re.DOTALL)
    
    if not match:
        print("Не найдена таблица all_biz в SQL файле")
        return businesses
    
    insert_statement = match.group(0)
    
    # Извлекаем все строки данных
    # Формат: (id, 'name', number, uniq, 'url_image')
    pattern = r"\((\d+),\s*'([^']*(?:''[^']*)*)',\s*(NULL|\d+),\s*(\d+),\s*'([^']*(?:''[^']*)*)'\)"
    matches = re.findall(pattern, insert_statement)
    
    for match in matches:
        biz_id, name, number, uniq, url_image = match
        
        # Обрабатываем экранированные кавычки
        name = name.replace("''", "'")
        url_image = url_image.replace("''", "'")
        
        businesses.append({
            'id': int(biz_id),
            'name': name,
            'number': None if number == 'NULL' else int(number),
            'is_unique': bool(int(uniq)),
            'url_image': url_image if url_image and url_image != 'NULL' else None
        })
    
    return businesses


async def import_businesses():
    """Импортирует бизнесы в базу данных"""
    print("Начинаю импорт бизнесов из bot.sql...")
    
    # Инициализируем БД
    await db.init_db()
    
    # Парсим SQL файл
    businesses = parse_sql_file('bot.sql')
    
    if not businesses:
        print("Не найдено бизнесов для импорта")
        return
    
    print(f"Найдено {len(businesses)} бизнесов")
    
    # Собираем уникальные типы бизнесов (номерные)
    business_types = {}
    unique_businesses = []
    numbered_businesses = []
    
    for biz in businesses:
        if biz['is_unique']:
            unique_businesses.append(biz)
        else:
            # Номерной бизнес - добавляем тип
            type_name = biz['name']
            if type_name not in business_types:
                business_types[type_name] = []
            numbered_businesses.append(biz)
    
    print(f"\nУникальных бизнесов: {len(unique_businesses)}")
    print(f"Номерных бизнесов: {len(numbered_businesses)}")
    print(f"Типов бизнесов: {len(set(b['name'] for b in numbered_businesses))}")
    
    # Импортируем типы бизнесов
    type_id_map = {}
    for type_name in sorted(set(b['name'] for b in numbered_businesses)):
        type_id = await db.add_business_type(type_name)
        type_id_map[type_name] = type_id
        print(f"[OK] Добавлен тип: {type_name} (ID: {type_id})")
    
    # Импортируем уникальные бизнесы
    print(f"\nИмпортирую уникальные бизнесы...")
    for biz in unique_businesses:
        try:
            await db.add_business(
                name=biz['name'],
                info="",  # Информация будет пустой, можно заполнить позже
                type_id=None,
                number=None,
                is_unique=True,
                image_path=biz['url_image'] if biz['url_image'] else None
            )
            print(f"[OK] Добавлен уникальный бизнес: {biz['name']}")
        except Exception as e:
            print(f"[ERROR] Ошибка при добавлении бизнеса {biz['name']}: {e}")
    
    # Импортируем номерные бизнесы
    print(f"\nИмпортирую номерные бизнесы...")
    for biz in numbered_businesses:
        try:
            type_id = type_id_map[biz['name']]
            await db.add_business(
                name=biz['name'],
                info="",  # Информация будет пустой, можно заполнить позже
                type_id=type_id,
                number=biz['number'],
                is_unique=False,
                image_path=biz['url_image'] if biz['url_image'] else None
            )
            print(f"[OK] Добавлен бизнес: {biz['name']} #{biz['number']}")
        except Exception as e:
            print(f"[ERROR] Ошибка при добавлении бизнеса {biz['name']} #{biz['number']}: {e}")
    
    print(f"\nИмпорт завершен!")
    print(f"Всего импортировано:")
    print(f"  - Типов бизнесов: {len(type_id_map)}")
    print(f"  - Уникальных бизнесов: {len(unique_businesses)}")
    print(f"  - Номерных бизнесов: {len(numbered_businesses)}")


if __name__ == "__main__":
    asyncio.run(import_businesses())

