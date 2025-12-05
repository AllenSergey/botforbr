#!/usr/bin/env python3
"""Тестовый скрипт для проверки импортов"""
try:
    print("Импортируем handlers...")
    from handlers import router
    print("✓ handlers импортирован успешно")
    
    print("Импортируем main...")
    from main import main
    print("✓ main импортирован успешно")
    
    print("Все импорты успешны!")
except Exception as e:
    print(f"ОШИБКА: {e}")
    import traceback
    traceback.print_exc()

