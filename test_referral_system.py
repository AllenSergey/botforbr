#!/usr/bin/env python3
"""
Тестовый скрипт для проверки системы рефералов
Проверяет, что пользователи, которые уже использовали бота, не могут стать рефералами
"""
import asyncio
import aiosqlite
from datetime import datetime, timedelta
from config import DATABASE_PATH
from database import Database

# Тестовые ID пользователей
TEST_REFERRER_ID = 888888888
TEST_NEW_USER_ID = 999999999
TEST_EXISTING_USER_ID = 777777777

async def test_referral_system():
    """Тестирование системы рефералов"""
    db = Database()
    
    print("=" * 100)
    print("ТЕСТИРОВАНИЕ СИСТЕМЫ РЕФЕРАЛОВ")
    print("=" * 100)
    
    async with aiosqlite.connect(DATABASE_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        
        # Очищаем тестовые данные перед началом
        print("\n1. Подготовка тестовых данных...")
        await conn.execute("DELETE FROM referrals WHERE referrer_id = ? OR referred_id IN (?, ?)", 
                          (TEST_REFERRER_ID, TEST_NEW_USER_ID, TEST_EXISTING_USER_ID))
        await conn.execute("DELETE FROM pending_referrals WHERE referred_id IN (?, ?)", 
                          (TEST_NEW_USER_ID, TEST_EXISTING_USER_ID))
        await conn.execute("DELETE FROM users_stats WHERE user_id IN (?, ?, ?)", 
                          (TEST_REFERRER_ID, TEST_NEW_USER_ID, TEST_EXISTING_USER_ID))
        await conn.execute("DELETE FROM user_balance WHERE user_id = ?", (TEST_REFERRER_ID,))
        await conn.commit()
        
        # Создаем тестового реферера
        await conn.execute("""
            INSERT INTO users_stats (user_id, username, first_name, first_seen, last_seen)
            VALUES (?, 'TestReferrer', 'Referrer', datetime('now', '-1 day'), datetime('now'))
        """, (TEST_REFERRER_ID,))
        await conn.execute("""
            INSERT OR IGNORE INTO user_balance (user_id, balance) VALUES (?, 0)
        """, (TEST_REFERRER_ID,))
        await conn.commit()
        print(f"   ✓ Создан тестовый реферер: {TEST_REFERRER_ID}")
        
        # Тест 1: Новый пользователь (не был в системе) - должен стать рефералом
        print("\n2. ТЕСТ 1: Новый пользователь (не был в системе)")
        print("-" * 100)
        
        try:
            # Пользователь переходит по реферальной ссылке
            success = await db.save_pending_referral(TEST_REFERRER_ID, TEST_NEW_USER_ID)
            
            if success:
                print(f"   ✓ Реферальная ссылка сохранена для нового пользователя")
            else:
                print(f"   ✗ ОШИБКА: Реферальная ссылка не сохранена для нового пользователя")
                return False
            
            # Создаем пользователя в системе (как будто он вызвал /start)
            await conn.execute("""
                INSERT INTO users_stats (user_id, username, first_name, first_seen, last_seen)
                VALUES (?, 'TestNewUser', 'NewUser', datetime('now'), datetime('now'))
            """, (TEST_NEW_USER_ID,))
            await conn.commit()
            
            # Пытаемся создать реферала
            reward_amount = 100
            success = await db.create_referral(TEST_REFERRER_ID, TEST_NEW_USER_ID, reward_amount)
            
            if success:
                print(f"   ✓ Новый пользователь успешно стал рефералом (правильно)")
                
                # Проверяем, что награда начислена
                cursor = await conn.execute("""
                    SELECT balance FROM user_balance WHERE user_id = ?
                """, (TEST_REFERRER_ID,))
                balance_row = await cursor.fetchone()
                balance = balance_row[0] if balance_row else 0
                
                if balance == reward_amount:
                    print(f"   ✓ Награда начислена корректно: {balance} доната")
                else:
                    print(f"   ✗ ОШИБКА: Награда не начислена! Баланс: {balance}, ожидалось: {reward_amount}")
                    return False
            else:
                print(f"   ✗ ОШИБКА: Новый пользователь не стал рефералом (неправильно!)")
                return False
            
        except Exception as e:
            print(f"   ✗ ОШИБКА: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Тест 2: Существующий пользователь (уже был в системе) - НЕ должен стать рефералом
        print("\n3. ТЕСТ 2: Существующий пользователь (уже был в системе)")
        print("-" * 100)
        
        try:
            # Создаем пользователя, который УЖЕ был в системе (first_seen вчера)
            await conn.execute("""
                INSERT INTO users_stats (user_id, username, first_name, first_seen, last_seen)
                VALUES (?, 'TestExistingUser', 'ExistingUser', datetime('now', '-1 day'), datetime('now'))
            """, (TEST_EXISTING_USER_ID,))
            await conn.commit()
            print(f"   ✓ Создан существующий пользователь (first_seen вчера)")
            
            # Пользователь переходит по реферальной ссылке
            success = await db.save_pending_referral(TEST_REFERRER_ID, TEST_EXISTING_USER_ID)
            
            if not success:
                print(f"   ✓ Реферальная ссылка НЕ сохранена для существующего пользователя (правильно)")
            else:
                print(f"   ⚠️  Реферальная ссылка сохранена, но должна была быть отклонена")
                # Проверяем в create_referral
            
            # Пытаемся создать реферала
            initial_balance = await conn.execute("""
                SELECT balance FROM user_balance WHERE user_id = ?
            """, (TEST_REFERRER_ID,))
            balance_before = (await initial_balance.fetchone())[0]
            
            success = await db.create_referral(TEST_REFERRER_ID, TEST_EXISTING_USER_ID, reward_amount)
            
            if not success:
                print(f"   ✓ Существующий пользователь НЕ стал рефералом (правильно)")
                
                # Проверяем, что награда НЕ начислена
                cursor = await conn.execute("""
                    SELECT balance FROM user_balance WHERE user_id = ?
                """, (TEST_REFERRER_ID,))
                balance_after = (await cursor.fetchone())[0]
                
                if balance_after == balance_before:
                    print(f"   ✓ Награда НЕ начислена (правильно): баланс остался {balance_after}")
                else:
                    print(f"   ✗ ОШИБКА: Награда была начислена! Баланс изменился с {balance_before} на {balance_after}")
                    return False
            else:
                print(f"   ✗ ОШИБКА: Существующий пользователь стал рефералом (неправильно!)")
                return False
            
        except Exception as e:
            print(f"   ✗ ОШИБКА: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Тест 3: Пользователь, который уже был рефералом - не должен стать рефералом снова
        print("\n4. ТЕСТ 3: Пользователь, который уже был рефералом")
        print("-" * 100)
        
        try:
            # Пытаемся создать реферала повторно
            success = await db.create_referral(TEST_REFERRER_ID, TEST_NEW_USER_ID, reward_amount)
            
            if not success:
                print(f"   ✓ Повторное создание реферала отклонено (правильно)")
            else:
                print(f"   ✗ ОШИБКА: Повторное создание реферала прошло (неправильно!)")
                return False
            
        except Exception as e:
            print(f"   ✗ ОШИБКА: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Очистка тестовых данных
        print("\n5. Очистка тестовых данных...")
        await conn.execute("DELETE FROM referrals WHERE referrer_id = ? OR referred_id IN (?, ?)", 
                          (TEST_REFERRER_ID, TEST_NEW_USER_ID, TEST_EXISTING_USER_ID))
        await conn.execute("DELETE FROM pending_referrals WHERE referred_id IN (?, ?)", 
                          (TEST_NEW_USER_ID, TEST_EXISTING_USER_ID))
        await conn.execute("DELETE FROM users_stats WHERE user_id IN (?, ?, ?)", 
                          (TEST_REFERRER_ID, TEST_NEW_USER_ID, TEST_EXISTING_USER_ID))
        await conn.execute("DELETE FROM user_balance WHERE user_id = ?", (TEST_REFERRER_ID,))
        await conn.execute("DELETE FROM balance_history WHERE user_id = ?", (TEST_REFERRER_ID,))
        await conn.commit()
        print("   ✓ Тестовые данные удалены")
        
        print("\n" + "=" * 100)
        print("✅ ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        print("=" * 100)
        return True

if __name__ == "__main__":
    result = asyncio.run(test_referral_system())
    exit(0 if result else 1)
