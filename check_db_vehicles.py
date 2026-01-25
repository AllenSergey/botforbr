import asyncio
import json
from database import db

async def check():
    await db.init_db()
    
    vehicles_to_check = [504, 510]
    
    for vehicle_id in vehicles_to_check:
        vehicle = await db.get_vehicle_by_id(vehicle_id)
        if vehicle:
            print(f"\nМашина ID {vehicle_id}: {vehicle.get('name')}")
            print(f"  image_name в БД: {vehicle.get('image_name')}")
            print(f"  is_new: {vehicle.get('is_new')}")
        else:
            print(f"\nМашина ID {vehicle_id}: не найдена в БД")

asyncio.run(check())
