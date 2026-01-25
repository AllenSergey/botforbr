import asyncio
import aiosqlite
from database import db

async def update():
    await db.init_db()
    
    # Обновляем image_name для машин 504 и 510
    updates = [
        (504, "img_28710.png"),
        (510, "img_28716.png")
    ]
    
    async with aiosqlite.connect(db.db_path) as conn:
        for vehicle_id, image_name in updates:
            await conn.execute("""
                UPDATE vehicles 
                SET image_name = ? 
                WHERE id = ?
            """, (image_name, vehicle_id))
            print(f"Обновлен image_name для машины {vehicle_id}: {image_name}")
        await conn.commit()
        print("Готово!")

asyncio.run(update())
