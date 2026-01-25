import asyncio
import aiosqlite
from database import db

async def check():
    await db.init_db()
    async with aiosqlite.connect(db.db_path) as conn:
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute('SELECT id, post_date FROM case_verification_links WHERE post_date IS NOT NULL LIMIT 3')
        rows = await cursor.fetchall()
        for r in rows:
            print(f'ID: {r[0]}, post_date: {repr(r[1])}, type: {type(r[1])}')

asyncio.run(check())
