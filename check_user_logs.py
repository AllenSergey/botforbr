#!/usr/bin/env python3
"""Скрипт для просмотра логов пользователя"""
import asyncio
import aiosqlite
from datetime import datetime

import os
from dotenv import load_dotenv

load_dotenv()
DATABASE_PATH = os.getenv("DATABASE_PATH", "database.db")

async def check_user_logs(user_id: int):
    """Проверить логи пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        print(f"\n{'='*80}")
        print(f"ЛОГИ ПОЛЬЗОВАТЕЛЯ: {user_id}")
        print(f"{'='*80}\n")
        
        # Основная информация
        cursor = await db.execute("""
            SELECT user_id, username, first_name, last_name, last_seen
            FROM users_stats
            WHERE user_id = ?
        """, (user_id,))
        user_info = await cursor.fetchone()
        
        if user_info:
            print(f"Username: @{user_info['username'] or '-'}")
            print(f"Имя: {user_info['first_name'] or ''} {user_info['last_name'] or ''}")
            print(f"Последняя активность: {user_info['last_seen']}")
        else:
            print("Пользователь не найден в users_stats")
        
        # Баланс
        cursor = await db.execute("""
            SELECT balance FROM user_balance WHERE user_id = ?
        """, (user_id,))
        balance_row = await cursor.fetchone()
        balance = balance_row[0] if balance_row else 0
        print(f"Баланс: {balance} доната\n")
        
        # История открытий кейсов
        print(f"{'-'*80}")
        print("ИСТОРИЯ ОТКРЫТИЙ КЕЙСОВ:")
        print(f"{'-'*80}")
        cursor = await db.execute("""
            SELECT 
                uco.opened_at,
                c.name as case_name,
                cp.prize_name,
                cp.donate_amount,
                uco.id
            FROM user_case_opens uco
            LEFT JOIN cases c ON uco.case_id = c.id
            LEFT JOIN case_prizes cp ON uco.prize_id = cp.id
            WHERE uco.user_id = ?
            ORDER BY uco.opened_at DESC
            LIMIT 50
        """, (user_id,))
        
        opens = await cursor.fetchall()
        if opens:
            print(f"{'Дата и время':<20} | {'Кейс':<30} | {'Приз':<25} | {'Донат':<10}")
            print("-" * 90)
            for open_row in opens:
                opened_at = open_row['opened_at']
                case_name = open_row['case_name'] or 'Неизвестный'
                prize_name = open_row['prize_name'] or 'Неизвестный'
                donate = open_row['donate_amount'] or 0
                print(f"{opened_at:<20} | {case_name:<30} | {prize_name:<25} | {donate:<10}")
        else:
            print("Нет открытий кейсов")
        
        # История баланса
        print(f"\n{'-'*80}")
        print("ИСТОРИЯ БАЛАНСА:")
        print(f"{'-'*80}")
        cursor = await db.execute("""
            SELECT created_at, amount, source, description
            FROM balance_history
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 50
        """, (user_id,))
        
        history = await cursor.fetchall()
        if history:
            print(f"{'Дата и время':<20} | {'Сумма':<10} | {'Источник':<20} | {'Описание':<30}")
            print("-" * 85)
            for entry in history:
                created_at = entry['created_at']
                amount = entry['amount']
                source = entry['source']
                description = entry['description'] or '-'
                print(f"{created_at:<20} | {amount:+10} | {source:<20} | {description:<30}")
        else:
            print("Нет истории баланса")
        
        # Бесплатные прокрутки
        print(f"\n{'-'*80}")
        print("БЕСПЛАТНЫЕ ПРОКРУТКИ:")
        print(f"{'-'*80}")
        cursor = await db.execute("""
            SELECT case_id, spins_count, updated_at
            FROM user_free_case_spins
            WHERE user_id = ?
        """, (user_id,))
        
        spins = await cursor.fetchall()
        if spins:
            for spin in spins:
                case_id = spin['case_id']
                # Получаем название кейса
                case_cursor = await db.execute("SELECT name FROM cases WHERE id = ?", (case_id,))
                case_row = await case_cursor.fetchone()
                case_name = case_row['name'] if case_row else f"Кейс #{case_id}"
                print(f"Кейс: {case_name} (ID: {case_id}) - {spin['spins_count']} прокруток (обновлено: {spin['updated_at']})")
        else:
            print("Нет бесплатных прокруток")
        
        # Блокировки кейсов
        print(f"\n{'-'*80}")
        print("БЛОКИРОВКИ КЕЙСОВ:")
        print(f"{'-'*80}")
        cursor = await db.execute("""
            SELECT case_id, locked_until
            FROM case_open_locks
            WHERE user_id = ?
        """, (user_id,))
        
        locks = await cursor.fetchall()
        if locks:
            for lock in locks:
                case_id = lock['case_id']
                case_cursor = await db.execute("SELECT name FROM cases WHERE id = ?", (case_id,))
                case_row = await case_cursor.fetchone()
                case_name = case_row['name'] if case_row else f"Кейс #{case_id}"
                print(f"Кейс: {case_name} (ID: {case_id}) - заблокирован до {lock['locked_until']}")
        else:
            print("Нет активных блокировок")
        
        print(f"\n{'='*80}\n")

if __name__ == "__main__":
    user_id = 7555966463
    asyncio.run(check_user_logs(user_id))

