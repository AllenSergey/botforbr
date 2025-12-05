#!/usr/bin/env python3
"""Тест импортов для проверки ошибок"""
import sys
import traceback

print("Тестируем импорты...")
print("=" * 50)

try:
    print("1. Импортируем database...")
    from database import db
    print("   ✓ database импортирован")
except Exception as e:
    print(f"   ✗ Ошибка: {e}")
    traceback.print_exc()
    sys.exit(1)

try:
    print("2. Импортируем handlers...")
    from handlers import router
    print("   ✓ handlers импортирован")
except Exception as e:
    print(f"   ✗ Ошибка: {e}")
    traceback.print_exc()
    sys.exit(1)

try:
    print("3. Проверяем методы database...")
    import asyncio
    async def test():
        await db.init_db()
        stats = await db.get_vehicles_stats()
        print(f"   ✓ get_vehicles_stats работает: {stats}")
        stats = await db.get_skins_stats()
        print(f"   ✓ get_skins_stats работает: {stats}")
    asyncio.run(test())
except Exception as e:
    print(f"   ✗ Ошибка: {e}")
    traceback.print_exc()
    sys.exit(1)

print("=" * 50)
print("Все тесты пройдены успешно!")

