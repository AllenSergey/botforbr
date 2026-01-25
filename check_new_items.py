import asyncio
from database import db

async def check():
    await db.init_db()
    new_v = await db.get_new_vehicles()
    new_s = await db.get_new_skins()
    print(f'Новых машин: {len(new_v)}')
    print(f'Новых скинов: {len(new_s)}')
    if new_v:
        print(f'\nПримеры новых машин:')
        for v in new_v[:5]:
            print(f'  - {v.get("name")} (ID: {v.get("id")})')
    if new_s:
        print(f'\nПримеры новых скинов:')
        for s in new_s[:5]:
            print(f'  - {s.get("name")} (ID: {s.get("internal_id")})')

asyncio.run(check())
