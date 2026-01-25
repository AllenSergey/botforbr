#!/usr/bin/env python3
"""
Скрипт для исправления балансов пользователей, у которых были подтверждены выплаты 25.01.2026
и баланс был неправильно возвращен.
"""
import asyncio
import aiosqlite
import sys
from datetime import datetime
from config import DATABASE_PATH

async def fix_withdrawal_balances(dry_run=False):
    """Исправить балансы для заявок, подтвержденных 25.01.2026"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        # Находим все заявки, подтвержденные 25.01.2026
        print("Поиск заявок, подтвержденных 25.01.2026...")
        cursor = await db.execute("""
            SELECT id, user_id, amount, game_nickname, server_name, completed_at, created_at
            FROM withdrawal_requests
            WHERE status = 'completed'
              AND DATE(completed_at) = '2026-01-25'
            ORDER BY completed_at
        """)
        
        completed_requests = await cursor.fetchall()
        
        if not completed_requests:
            print("Не найдено заявок, подтвержденных 25.01.2026")
            return
        
        print(f"\nНайдено заявок: {len(completed_requests)}\n")
        print("=" * 100)
        
        fixed_count = 0
        skipped_count = 0
        
        for request in completed_requests:
            request_id = request['id']
            user_id = request['user_id']
            amount = request['amount']
            game_nickname = request['game_nickname']
            server_name = request['server_name']
            completed_at = request['completed_at']
            created_at = request['created_at']
            
            print(f"\nЗаявка #{request_id}")
            print(f"  Пользователь: {user_id}")
            print(f"  Сумма: {amount} доната")
            print(f"  Ник: {game_nickname} ({server_name})")
            print(f"  Создана: {created_at}")
            print(f"  Подтверждена: {completed_at}")
            
            # Проверяем текущий баланс пользователя
            cursor = await db.execute("""
                SELECT balance FROM user_balance WHERE user_id = ?
            """, (user_id,))
            balance_row = await cursor.fetchone()
            current_balance = balance_row[0] if balance_row else 0
            
            print(f"  Текущий баланс: {current_balance} доната")
            
            # Проверяем историю баланса после подтверждения заявки
            # Ищем записи о возврате баланса после подтверждения (в течение 5 минут после подтверждения)
            # Сначала ищем записи, связанные с withdrawal
            cursor = await db.execute("""
                SELECT id, created_at, amount, source, description
                FROM balance_history
                WHERE user_id = ?
                  AND created_at >= datetime(?, '-1 minute')
                  AND created_at <= datetime(?, '+5 minutes')
                  AND amount > 0
                  AND (source LIKE '%withdrawal%' OR description LIKE '%вывод%' OR description LIKE '%выплат%' OR description LIKE '%Выплата%')
                ORDER BY created_at DESC
            """, (user_id, completed_at, completed_at))
            
            refund_records = await cursor.fetchall()
            
            # Также проверяем все положительные записи в этот период (на случай, если возврат был через другой source)
            cursor = await db.execute("""
                SELECT id, created_at, amount, source, description
                FROM balance_history
                WHERE user_id = ?
                  AND created_at >= datetime(?, '-1 minute')
                  AND created_at <= datetime(?, '+5 minutes')
                  AND amount > 0
                  AND amount = ?
                ORDER BY created_at DESC
            """, (user_id, completed_at, completed_at, amount))
            
            all_refund_records = await cursor.fetchall()
            
            # Объединяем результаты, убирая дубликаты
            seen_ids = set()
            combined_records = []
            for record in refund_records + all_refund_records:
                if record['id'] not in seen_ids:
                    seen_ids.add(record['id'])
                    combined_records.append(record)
            
            if combined_records:
                print(f"  ⚠️  Найдено {len(combined_records)} записей о возврате баланса после подтверждения:")
                total_refunded = 0
                for record in combined_records:
                    print(f"    - {record['created_at']}: +{record['amount']} ({record['source']}) - {record['description']}")
                    total_refunded += record['amount']
                
                print(f"  Всего возвращено: {total_refunded} доната")
                
                # Проверяем, нужно ли списать баланс обратно
                # Если баланс больше, чем должен быть (учитывая что выплата была выполнена)
                # то нужно списать излишек
                
                # Считаем правильный баланс: текущий баланс минус сумма возврата
                expected_balance = current_balance - total_refunded
                
                # Используем combined_records вместо refund_records
                refund_records = combined_records
                
                if total_refunded > 0:
                    print(f"  Ожидаемый баланс (после исправления): {expected_balance} доната")
                    
                    if dry_run:
                        print(f"  [DRY RUN] Будет списано {total_refunded} доната")
                        fixed_count += 1
                    else:
                        # Автоматически списываем баланс обратно
                        # Списываем баланс
                        cursor = await db.execute("""
                            UPDATE user_balance 
                            SET balance = balance - ?, updated_at = CURRENT_TIMESTAMP
                            WHERE user_id = ?
                        """, (total_refunded, user_id))
                        
                        # Добавляем запись в историю
                        await db.execute("""
                            INSERT INTO balance_history (user_id, amount, source, description)
                            VALUES (?, ?, ?, ?)
                        """, (
                            user_id,
                            -total_refunded,
                            "withdrawal_fix",
                            f"Исправление баланса: возврат средств по заявке #{request_id} ({game_nickname} на {server_name})"
                        ))
                        
                        await db.commit()
                        print(f"  ✅ Баланс исправлен! Списано {total_refunded} доната")
                        fixed_count += 1
                else:
                    print(f"  ✓ Баланс в порядке, исправление не требуется")
                    skipped_count += 1
            else:
                # Проверяем, есть ли вообще запись о списании при создании заявки
                cursor = await db.execute("""
                    SELECT id, created_at, amount, source, description
                    FROM balance_history
                    WHERE user_id = ?
                      AND amount = ?
                      AND source = 'withdrawal_request'
                      AND created_at >= datetime(?, '-1 minute')
                      AND created_at <= datetime(?, '+1 minute')
                    ORDER BY created_at DESC
                    LIMIT 1
                """, (user_id, -amount, created_at, created_at))
                
                withdrawal_record = await cursor.fetchone()
                
                if withdrawal_record:
                    print(f"  ✓ Запись о списании найдена: {withdrawal_record['created_at']}")
                    print(f"  ✓ Баланс в порядке, исправление не требуется")
                    skipped_count += 1
                else:
                    print(f"  ⚠️  Не найдено записи о списании баланса при создании заявки!")
                    print(f"  Возможно, баланс не был списан при создании заявки.")
                    
                    # Проверяем, нужно ли списать баланс
                    if current_balance >= amount:
                        if dry_run:
                            print(f"  [DRY RUN] Будет списано {amount} доната (баланс не был списан при создании заявки)")
                            fixed_count += 1
                        else:
                            # Автоматически списываем баланс
                            cursor = await db.execute("""
                                UPDATE user_balance 
                                SET balance = balance - ?, updated_at = CURRENT_TIMESTAMP
                                WHERE user_id = ?
                            """, (amount, user_id))
                            
                            # Добавляем запись в историю
                            await db.execute("""
                                INSERT INTO balance_history (user_id, amount, source, description)
                                VALUES (?, ?, ?, ?)
                            """, (
                                user_id,
                                -amount,
                                "withdrawal_fix",
                                f"Исправление баланса: списание средств по заявке #{request_id} ({game_nickname} на {server_name})"
                            ))
                            
                            await db.commit()
                            print(f"  ✅ Баланс исправлен! Списано {amount} доната")
                            fixed_count += 1
                    else:
                        print(f"  ⚠️  Текущий баланс ({current_balance}) меньше суммы заявки ({amount})")
                        print(f"  Возможно, баланс уже был списан вручную или другим способом.")
                        skipped_count += 1
            
            print("-" * 100)
        
        print(f"\n{'=' * 100}")
        print(f"Итого:")
        print(f"  Исправлено: {fixed_count}")
        print(f"  Пропущено: {skipped_count}")
        print(f"  Всего обработано: {len(completed_requests)}")

if __name__ == "__main__":
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    if dry_run:
        print("=" * 100)
        print("РЕЖИМ ПРОВЕРКИ (DRY RUN) - изменения не будут применены")
        print("=" * 100)
    
    asyncio.run(fix_withdrawal_balances(dry_run=dry_run))
