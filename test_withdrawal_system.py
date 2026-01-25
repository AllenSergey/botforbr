#!/usr/bin/env python3
"""
Тестовый скрипт для проверки корректности работы системы выплат
"""
import asyncio
import aiosqlite
from datetime import datetime
from config import DATABASE_PATH
from database import Database

# Тестовый пользователь ID (можно использовать существующего или создать нового)
TEST_USER_ID = 999999999  # Используем несуществующий ID для теста

async def test_withdrawal_system():
    """Тестирование системы выплат"""
    db = Database()
    
    print("=" * 100)
    print("ТЕСТИРОВАНИЕ СИСТЕМЫ ВЫПЛАТ")
    print("=" * 100)
    
    async with aiosqlite.connect(DATABASE_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        
        # Очищаем тестовые данные перед началом
        print("\n1. Подготовка тестовых данных...")
        await conn.execute("DELETE FROM withdrawal_requests WHERE user_id = ?", (TEST_USER_ID,))
        await conn.execute("DELETE FROM balance_history WHERE user_id = ?", (TEST_USER_ID,))
        await conn.execute("DELETE FROM user_balance WHERE user_id = ?", (TEST_USER_ID,))
        await conn.commit()
        
        # Создаем тестового пользователя с балансом
        initial_balance = 1000
        await conn.execute("""
            INSERT OR REPLACE INTO user_balance (user_id, balance)
            VALUES (?, ?)
        """, (TEST_USER_ID, initial_balance))
        await conn.commit()
        print(f"   ✓ Создан тестовый пользователь с балансом {initial_balance} доната")
        
        # Тест 1: Проверка создания заявки - баланс должен списаться
        print("\n2. ТЕСТ 1: Создание заявки на вывод")
        print("-" * 100)
        withdrawal_amount = 500
        
        try:
            request_id = await db.create_withdrawal_request(
                user_id=TEST_USER_ID,
                amount=withdrawal_amount,
                game_nickname="TestUser",
                server_name="TestServer"
            )
            print(f"   ✓ Заявка #{request_id} создана успешно")
            
            # Проверяем баланс
            balance_after_create = await db.get_user_balance(TEST_USER_ID)
            expected_balance = initial_balance - withdrawal_amount
            
            if balance_after_create == expected_balance:
                print(f"   ✓ Баланс списан корректно: {initial_balance} -> {balance_after_create} (ожидалось {expected_balance})")
            else:
                print(f"   ✗ ОШИБКА: Баланс не списан! Текущий: {balance_after_create}, ожидалось: {expected_balance}")
                return False
            
            # Проверяем запись в истории
            cursor = await conn.execute("""
                SELECT * FROM balance_history
                WHERE user_id = ? AND amount = ? AND source = 'withdrawal_request'
                ORDER BY created_at DESC LIMIT 1
            """, (TEST_USER_ID, -withdrawal_amount))
            history_record = await cursor.fetchone()
            
            if history_record:
                print(f"   ✓ Запись в истории баланса создана: {history_record['description']}")
            else:
                print(f"   ✗ ОШИБКА: Запись в истории баланса не найдена!")
                return False
            
        except Exception as e:
            print(f"   ✗ ОШИБКА при создании заявки: {e}")
            return False
        
        # Тест 2: Проверка подтверждения заявки - баланс НЕ должен возвращаться
        print("\n3. ТЕСТ 2: Подтверждение заявки")
        print("-" * 100)
        
        balance_before_complete = await db.get_user_balance(TEST_USER_ID)
        
        try:
            success = await db.complete_withdrawal_request(request_id, completed_by_user_id=1)
            
            if success:
                print(f"   ✓ Заявка #{request_id} подтверждена успешно")
            else:
                print(f"   ✗ ОШИБКА: Не удалось подтвердить заявку")
                return False
            
            # Проверяем баланс - он НЕ должен измениться
            balance_after_complete = await db.get_user_balance(TEST_USER_ID)
            
            if balance_after_complete == balance_before_complete:
                print(f"   ✓ Баланс не изменился при подтверждении: {balance_after_complete} (правильно)")
            else:
                print(f"   ✗ ОШИБКА: Баланс изменился при подтверждении! Было: {balance_before_complete}, стало: {balance_after_complete}")
                return False
            
            # Проверяем статус заявки
            cursor = await conn.execute("""
                SELECT status FROM withdrawal_requests WHERE id = ?
            """, (request_id,))
            request_status = await cursor.fetchone()
            
            if request_status and request_status['status'] == 'completed':
                print(f"   ✓ Статус заявки обновлен на 'completed'")
            else:
                print(f"   ✗ ОШИБКА: Статус заявки не обновлен!")
                return False
            
        except Exception as e:
            print(f"   ✗ ОШИБКА при подтверждении заявки: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Тест 3: Проверка повторного подтверждения - должно вернуть False
        print("\n4. ТЕСТ 3: Попытка повторного подтверждения заявки")
        print("-" * 100)
        
        try:
            success = await db.complete_withdrawal_request(request_id, completed_by_user_id=1)
            
            if not success:
                print(f"   ✓ Повторное подтверждение отклонено (правильно)")
            else:
                print(f"   ✗ ОШИБКА: Повторное подтверждение прошло успешно (не должно было!)")
                return False
            
        except Exception as e:
            print(f"   ✗ ОШИБКА при повторном подтверждении: {e}")
            return False
        
        # Тест 4: Создание новой заявки с недостаточным балансом
        print("\n5. ТЕСТ 4: Создание заявки с недостаточным балансом")
        print("-" * 100)
        
        current_balance = await db.get_user_balance(TEST_USER_ID)
        large_amount = current_balance + 1000
        
        try:
            request_id2 = await db.create_withdrawal_request(
                user_id=TEST_USER_ID,
                amount=large_amount,
                game_nickname="TestUser2",
                server_name="TestServer2"
            )
            print(f"   ✗ ОШИБКА: Заявка создана с недостаточным балансом!")
            return False
        except ValueError as e:
            print(f"   ✓ Заявка не создана (правильно): {e}")
        except Exception as e:
            print(f"   ✗ Неожиданная ошибка: {e}")
            return False
        
        # Тест 5: Создание новой заявки (после отклонения старой)
        print("\n6. ТЕСТ 5: Создание новой заявки после отклонения")
        print("-" * 100)
        
        # Создаем новую заявку
        withdrawal_amount2 = 200
        current_balance = await db.get_user_balance(TEST_USER_ID)
        
        if current_balance < withdrawal_amount2:
            # Добавляем баланс для теста
            await conn.execute("""
                UPDATE user_balance SET balance = balance + ? WHERE user_id = ?
            """, (withdrawal_amount2, TEST_USER_ID))
            await conn.commit()
            current_balance = await db.get_user_balance(TEST_USER_ID)
            print(f"   Добавлен баланс для теста: {current_balance} доната")
        
        try:
            request_id3 = await db.create_withdrawal_request(
                user_id=TEST_USER_ID,
                amount=withdrawal_amount2,
                game_nickname="TestUser3",
                server_name="TestServer3"
            )
            print(f"   ✓ Заявка #{request_id3} создана успешно")
            
            # Проверяем баланс
            balance_after_create2 = await db.get_user_balance(TEST_USER_ID)
            expected_balance2 = current_balance - withdrawal_amount2
            
            if balance_after_create2 == expected_balance2:
                print(f"   ✓ Баланс списан корректно: {current_balance} -> {balance_after_create2} (ожидалось {expected_balance2})")
            else:
                print(f"   ✗ ОШИБКА: Баланс не списан! Текущий: {balance_after_create2}, ожидалось: {expected_balance2}")
                return False
            
            # Отклоняем заявку
            print("\n7. ТЕСТ 6: Отклонение заявки")
            print("-" * 100)
            
            balance_before_reject = await db.get_user_balance(TEST_USER_ID)
            
            success = await db.reject_withdrawal_request(
                request_id3,
                rejected_by_user_id=1,
                rejection_reason="Тестовое отклонение"
            )
            
            if success:
                print(f"   ✓ Заявка #{request_id3} отклонена успешно")
            else:
                print(f"   ✗ ОШИБКА: Не удалось отклонить заявку")
                return False
            
            # Проверяем баланс - он НЕ должен измениться при отклонении
            balance_after_reject = await db.get_user_balance(TEST_USER_ID)
            
            if balance_after_reject == balance_before_reject:
                print(f"   ✓ Баланс не изменился при отклонении: {balance_after_reject} (правильно)")
            else:
                print(f"   ✗ ОШИБКА: Баланс изменился при отклонении! Было: {balance_before_reject}, стало: {balance_after_reject}")
                return False
            
            # Проверяем статус заявки
            cursor = await conn.execute("""
                SELECT status FROM withdrawal_requests WHERE id = ?
            """, (request_id3,))
            request_status = await cursor.fetchone()
            
            if request_status and request_status['status'] == 'rejected':
                print(f"   ✓ Статус заявки обновлен на 'rejected'")
            else:
                print(f"   ✗ ОШИБКА: Статус заявки не обновлен!")
                return False
            
        except Exception as e:
            print(f"   ✗ ОШИБКА: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Тест 7: Проверка has_pending_withdrawal_request
        print("\n8. ТЕСТ 7: Проверка наличия активных заявок")
        print("-" * 100)
        
        # Создаем новую заявку
        withdrawal_amount3 = 100
        current_balance = await db.get_user_balance(TEST_USER_ID)
        
        if current_balance < withdrawal_amount3:
            await conn.execute("""
                UPDATE user_balance SET balance = balance + ? WHERE user_id = ?
            """, (withdrawal_amount3, TEST_USER_ID))
            await conn.commit()
        
        try:
            request_id4 = await db.create_withdrawal_request(
                user_id=TEST_USER_ID,
                amount=withdrawal_amount3,
                game_nickname="TestUser4",
                server_name="TestServer4"
            )
            
            has_pending = await db.has_pending_withdrawal_request(TEST_USER_ID)
            
            if has_pending:
                print(f"   ✓ Активная заявка обнаружена (правильно)")
            else:
                print(f"   ✗ ОШИБКА: Активная заявка не обнаружена!")
                return False
            
            # Подтверждаем заявку
            await db.complete_withdrawal_request(request_id4, completed_by_user_id=1)
            
            has_pending_after = await db.has_pending_withdrawal_request(TEST_USER_ID)
            
            if not has_pending_after:
                print(f"   ✓ После подтверждения активных заявок нет (правильно)")
            else:
                print(f"   ✗ ОШИБКА: После подтверждения все еще есть активные заявки!")
                return False
            
        except Exception as e:
            print(f"   ✗ ОШИБКА: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Очистка тестовых данных
        print("\n9. Очистка тестовых данных...")
        await conn.execute("DELETE FROM withdrawal_requests WHERE user_id = ?", (TEST_USER_ID,))
        await conn.execute("DELETE FROM balance_history WHERE user_id = ?", (TEST_USER_ID,))
        await conn.execute("DELETE FROM user_balance WHERE user_id = ?", (TEST_USER_ID,))
        await conn.commit()
        print("   ✓ Тестовые данные удалены")
        
        print("\n" + "=" * 100)
        print("✅ ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        print("=" * 100)
        return True

if __name__ == "__main__":
    result = asyncio.run(test_withdrawal_system())
    exit(0 if result else 1)
