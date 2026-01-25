import asyncio
from database import db

async def check():
    await db.init_db()
    v517 = await db.get_vehicle_by_id(517)
    v518 = await db.get_vehicle_by_id(518)
    v519 = await db.get_vehicle_by_id(519)
    s687 = await db.get_skin_by_id(687)
    s688 = await db.get_skin_by_id(688)
    s689 = await db.get_skin_by_id(689)
    s703 = await db.get_skin_by_id(703)
    
    # Проверяем существующие записи
    v1 = await db.get_vehicle_by_id(1)
    v100 = await db.get_vehicle_by_id(100)
    s1 = await db.get_skin_by_id(1)
    s100 = await db.get_skin_by_id(100)
    
    print("Новые тачки:")
    print(f"  517: image_name={v517.get('image_name') if v517 else None}, is_new={v517.get('is_new') if v517 else None}")
    print(f"  518: image_name={v518.get('image_name') if v518 else None}, is_new={v518.get('is_new') if v518 else None}")
    print(f"  519: image_name={v519.get('image_name') if v519 else None}, is_new={v519.get('is_new') if v519 else None}")
    
    print("\nНовые скины:")
    print(f"  687: image_name={s687.get('image_name') if s687 else None}, is_new={s687.get('is_new') if s687 else None}")
    print(f"  688: image_name={s688.get('image_name') if s688 else None}, is_new={s688.get('is_new') if s688 else None}")
    print(f"  689: image_name={s689.get('image_name') if s689 else None}, is_new={s689.get('is_new') if s689 else None}")
    print(f"  703: image_name={s703.get('image_name') if s703 else None}, is_new={s703.get('is_new') if s703 else None}")
    
    print("\nСуществующие записи (проверка сохранения изображений):")
    print(f"  Vehicle 1: image={v1.get('image_name') if v1 else None}, is_new={v1.get('is_new') if v1 else None}")
    print(f"  Vehicle 100: image={v100.get('image_name') if v100 else None}, is_new={v100.get('is_new') if v100 else None}")
    print(f"  Skin 1: image={s1.get('image_name') if s1 else None}, is_new={s1.get('is_new') if s1 else None}")
    print(f"  Skin 100: image={s100.get('image_name') if s100 else None}, is_new={s100.get('is_new') if s100 else None}")

asyncio.run(check())
