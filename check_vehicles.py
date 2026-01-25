import asyncio
from database import db

async def check():
    await db.init_db()
    
    # Проверяем машины
    vehicles_to_check = [504, 510]
    
    for vehicle_id in vehicles_to_check:
        vehicle = await db.get_vehicle_by_id(vehicle_id)
        if vehicle:
            print(f"\nМашина ID {vehicle_id}: {vehicle.get('name')}")
            print(f"  image_name в БД: {vehicle.get('image_name')}")
        else:
            print(f"\nМашина ID {vehicle_id}: не найдена в БД")

asyncio.run(check())
