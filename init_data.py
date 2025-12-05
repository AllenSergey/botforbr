"""
Скрипт для инициализации тестовых данных в базе данных
Запускать отдельно для заполнения базы примерами бизнесов
"""
import asyncio
from database import db


async def init_test_data():
    """Инициализация тестовых данных"""
    await db.init_db()
    
    # Добавляем типы номерных бизнесов
    zakus_id = await db.add_business_type("Закусочная")
    mag24_id = await db.add_business_type("Магазин 24/7")
    apteka_id = await db.add_business_type("Аптека")
    
    print("Типы бизнесов добавлены")
    
    # Добавляем уникальные бизнесы
    await db.add_business(
        name="Автосалон",
        info="Продажа автомобилей. Расположен в центре города.",
        is_unique=True
    )
    await db.add_business(
        name="Банк",
        info="Финансовое учреждение. Хранение денег, кредиты, переводы.",
        is_unique=True
    )
    await db.add_business(
        name="Больница",
        info="Медицинское учреждение. Лечение, реанимация, наркология.",
        is_unique=True
    )
    
    print("Уникальные бизнесы добавлены")
    
    # Добавляем номерные бизнесы - Закусочные
    await db.add_business(
        name="Закусочная",
        info="Быстрое питание. Продажа еды и напитков. Финка: 5000-8000 рублей в час.",
        type_id=zakus_id,
        number=1
    )
    await db.add_business(
        name="Закусочная",
        info="Быстрое питание. Продажа еды и напитков. Финка: 5000-8000 рублей в час.",
        type_id=zakus_id,
        number=2
    )
    await db.add_business(
        name="Закусочная",
        info="Быстрое питание. Продажа еды и напитков. Финка: 5000-8000 рублей в час.",
        type_id=zakus_id,
        number=3
    )
    
    # Добавляем номерные бизнесы - Магазины 24/7
    await db.add_business(
        name="Магазин 24/7",
        info="Круглосуточный магазин. Продажа продуктов и товаров. Финка: 3000-6000 рублей в час.",
        type_id=mag24_id,
        number=1
    )
    await db.add_business(
        name="Магазин 24/7",
        info="Круглосуточный магазин. Продажа продуктов и товаров. Финка: 3000-6000 рублей в час.",
        type_id=mag24_id,
        number=2
    )
    await db.add_business(
        name="Магазин 24/7",
        info="Круглосуточный магазин. Продажа продуктов и товаров. Финка: 3000-6000 рублей в час.",
        type_id=mag24_id,
        number=3
    )
    
    # Добавляем номерные бизнесы - Аптеки
    await db.add_business(
        name="Аптека",
        info="Продажа лекарств и медицинских товаров. Финка: 4000-7000 рублей в час.",
        type_id=apteka_id,
        number=1
    )
    await db.add_business(
        name="Аптека",
        info="Продажа лекарств и медицинских товаров. Финка: 4000-7000 рублей в час.",
        type_id=apteka_id,
        number=2
    )
    
    print("Номерные бизнесы добавлены")
    print("Тестовые данные успешно инициализированы!")


if __name__ == "__main__":
    asyncio.run(init_test_data())

