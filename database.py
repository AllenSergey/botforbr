from __future__ import annotations
import aiosqlite
import json
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from config import DATABASE_PATH
from time_utils import moscow_now, moscow_strftime

logger = logging.getLogger(__name__)


class Database:
    def __init__(self):
        self.db_path = DATABASE_PATH

    async def init_db(self):
        """Инициализация базы данных"""
        async with aiosqlite.connect(self.db_path) as db:
            # Таблица типов номерных бизнесов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS business_types (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE
                )
            """)
            
            # Таблица бизнесов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS businesses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    type_id INTEGER,
                    number INTEGER,
                    info TEXT,
                    image_path TEXT,
                    is_unique BOOLEAN DEFAULT 0,
                    FOREIGN KEY (type_id) REFERENCES business_types(id)
                )
            """)
            
            # Таблица расположения бизнесов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS business_locations (
                    id INTEGER PRIMARY KEY DEFAULT 1,
                    locations_text TEXT DEFAULT '',
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    CHECK (id = 1)
                )
            """)
            
            # Вставляем начальную запись, если её нет
            await db.execute("""
                INSERT OR IGNORE INTO business_locations (id, locations_text) 
                VALUES (1, '')
            """)
            
            # Таблица слива обновления
            await db.execute("""
                CREATE TABLE IF NOT EXISTS update_leak (
                    id INTEGER PRIMARY KEY DEFAULT 1,
                    text TEXT DEFAULT '',
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    CHECK (id = 1)
                )
            """)
            
            # Вставляем начальную запись, если её нет
            await db.execute("""
                INSERT OR IGNORE INTO update_leak (id, text) 
                VALUES (1, '')
            """)
            
            # Таблица изображений для слива обновления
            await db.execute("""
                CREATE TABLE IF NOT EXISTS update_leak_images (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    image_path TEXT NOT NULL,
                    display_order INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица команд игры
            await db.execute("""
                CREATE TABLE IF NOT EXISTS commands (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    command TEXT NOT NULL,
                    description TEXT NOT NULL,
                    keywords TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Создаем индекс для быстрого поиска по командам и ключевым словам
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_commands_search 
                ON commands(command, keywords, description)
            """)
            
            # Таблица автомобилей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS vehicles (
                    id INTEGER PRIMARY KEY,
                    modelid INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    market_name TEXT,
                    cost INTEGER DEFAULT 0,
                    speed INTEGER DEFAULT 0,
                    acceleration REAL DEFAULT 0,
                    weight INTEGER DEFAULT 0,
                    epp INTEGER DEFAULT 0,
                    handling_stock TEXT,
                    handling_comfort TEXT,
                    handling_sport TEXT,
                    handling_drift TEXT,
                    handling_sport_plus TEXT,
                    image_name TEXT
                )
            """)
            
            # Миграция: добавляем поле image_name, если его нет
            try:
                await db.execute("ALTER TABLE vehicles ADD COLUMN image_name TEXT")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            # Миграция: добавляем поле is_new, если его нет
            try:
                await db.execute("ALTER TABLE vehicles ADD COLUMN is_new BOOLEAN DEFAULT 0")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            # Таблица промокодов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS promocodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    description TEXT,
                    reward TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица материалов для крафта
            await db.execute("""
                CREATE TABLE IF NOT EXISTS craft_materials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    location_info TEXT,
                    image_path TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица скинов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS skins (
                    internal_id INTEGER PRIMARY KEY,
                    model_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    rarity INTEGER DEFAULT 0,
                    trade_max_price INTEGER DEFAULT 0,
                    image_name TEXT
                )
            """)
            
            # Миграция: добавляем поле image_name, если его нет
            try:
                await db.execute("ALTER TABLE skins ADD COLUMN image_name TEXT")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            # Миграция: добавляем поле is_new, если его нет
            try:
                await db.execute("ALTER TABLE skins ADD COLUMN is_new BOOLEAN DEFAULT 0")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            # Таблица пользователей для статистики
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users_stats (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    first_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                    message_count INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1
                )
            """)
            
            # Таблица активности пользователей (для детальной статистики)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    action_type TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users_stats(user_id)
                )
            """)
            
            # Таблица для рассылок
            await db.execute("""
                CREATE TABLE IF NOT EXISTS broadcasts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_text TEXT,
                    message_type TEXT DEFAULT 'text',
                    image_path TEXT,
                    forwarded_from_chat_id INTEGER,
                    forwarded_from_message_id INTEGER,
                    created_by_user_id INTEGER,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    sent_at DATETIME,
                    status TEXT DEFAULT 'draft',
                    total_users INTEGER DEFAULT 0,
                    sent_users INTEGER DEFAULT 0,
                    failed_users INTEGER DEFAULT 0
                )
            """)
            
            # Таблица статусов рассылки для пользователей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS broadcast_status (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    broadcast_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    status TEXT DEFAULT 'pending',
                    sent_at DATETIME,
                    error_message TEXT,
                    FOREIGN KEY (broadcast_id) REFERENCES broadcasts(id),
                    FOREIGN KEY (user_id) REFERENCES users_stats(user_id),
                    UNIQUE(broadcast_id, user_id)
                )
            """)
            
            # Индексы для быстрого поиска статусов рассылки
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_broadcast_status 
                ON broadcast_status(broadcast_id, status)
            """)
            # Составной индекс для оптимизации оконных функций и подзапросов
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_broadcast_user_id 
                ON broadcast_status(broadcast_id, user_id, id DESC)
            """)
            
            # Миграция: добавляем новые колонки в таблицу broadcasts, если их нет
            try:
                await db.execute("ALTER TABLE broadcasts ADD COLUMN forwarded_from_chat_id INTEGER")
            except:
                pass  # Колонка уже существует
            
            try:
                await db.execute("ALTER TABLE broadcasts ADD COLUMN forwarded_from_message_id INTEGER")
            except:
                pass  # Колонка уже существует
            
            try:
                await db.execute("ALTER TABLE broadcasts ADD COLUMN created_by_user_id INTEGER")
            except:
                pass  # Колонка уже существует
            
            # Миграция: убираем ограничение NOT NULL с message_text, если оно есть
            # SQLite не поддерживает ALTER COLUMN напрямую, поэтому нужно пересоздать таблицу
            try:
                # Проверяем, есть ли ограничение NOT NULL
                cursor = await db.execute("PRAGMA table_info(broadcasts)")
                columns = await cursor.fetchall()
                message_text_col = [col for col in columns if col[1] == 'message_text']
                
                if message_text_col and message_text_col[0][3] == 1:  # 3 - notnull flag
                    # Пересоздаем таблицу без NOT NULL
                    await db.execute("""
                        CREATE TABLE IF NOT EXISTS broadcasts_new (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            message_text TEXT,
                            message_type TEXT DEFAULT 'text',
                            image_path TEXT,
                            forwarded_from_chat_id INTEGER,
                            forwarded_from_message_id INTEGER,
                            created_by_user_id INTEGER,
                            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                            sent_at DATETIME,
                            status TEXT DEFAULT 'draft',
                            total_users INTEGER DEFAULT 0,
                            sent_users INTEGER DEFAULT 0,
                            failed_users INTEGER DEFAULT 0
                        )
                    """)
                    await db.execute("""
                        INSERT INTO broadcasts_new 
                        SELECT * FROM broadcasts
                    """)
                    await db.execute("DROP TABLE broadcasts")
                    await db.execute("ALTER TABLE broadcasts_new RENAME TO broadcasts")
                    await db.commit()
            except Exception as e:
                # Если ошибка - возможно таблица уже правильная или другой формат
                pass
            
            await db.commit()
            
            # Таблица крафтов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS crafts (
                    internal_id INTEGER PRIMARY KEY,
                    item_name TEXT NOT NULL,
                    item_description TEXT,
                    crafting_cost INTEGER DEFAULT 0,
                    crafting_exp INTEGER DEFAULT 0,
                    crafting_time_sec INTEGER DEFAULT 0,
                    crafting_chance_percent REAL DEFAULT 0,
                    components TEXT NOT NULL,
                    item_category INTEGER DEFAULT 0,
                    item_class_id INTEGER DEFAULT 0,
                    visibility INTEGER DEFAULT 1
                )
            """)
            
            # Таблица статистики онлайна серверов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS server_online_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    server_id INTEGER NOT NULL,
                    server_name TEXT NOT NULL,
                    online INTEGER NOT NULL,
                    max_online INTEGER NOT NULL,
                    total_online INTEGER NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица сезонов BLACK PASS
            await db.execute("""
                CREATE TABLE IF NOT EXISTS black_pass_seasons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    season_number INTEGER NOT NULL UNIQUE,
                    season_name TEXT NOT NULL,
                    season_color TEXT,
                    season_days INTEGER DEFAULT 0,
                    daily_tasks_premium_amount INTEGER DEFAULT 0,
                    daily_tasks_amount INTEGER DEFAULT 0,
                    daily_tasks_reward INTEGER DEFAULT 0,
                    weekly_tasks_premium_amount INTEGER DEFAULT 0,
                    weekly_tasks_amount INTEGER DEFAULT 0,
                    weekly_tasks_reward INTEGER DEFAULT 0,
                    level_exp INTEGER DEFAULT 0,
                    level_price INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица делюкс наград BLACK PASS
            await db.execute("""
                CREATE TABLE IF NOT EXISTS black_pass_deluxe_rewards (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    name_store TEXT,
                    type_id INTEGER NOT NULL,
                    award_id INTEGER DEFAULT 0,
                    count INTEGER DEFAULT 0,
                    subcount INTEGER DEFAULT 0,
                    render_id TEXT,
                    season_number INTEGER NOT NULL,
                    FOREIGN KEY (season_number) REFERENCES black_pass_seasons(season_number)
                )
            """)
            
            # Таблица премиум уровней BLACK PASS
            await db.execute("""
                CREATE TABLE IF NOT EXISTS black_pass_premium_levels (
                    id INTEGER PRIMARY KEY,
                    level_number INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    rarity INTEGER DEFAULT 0,
                    type_id INTEGER NOT NULL,
                    award_id INTEGER DEFAULT 0,
                    count INTEGER DEFAULT 0,
                    type_reward INTEGER DEFAULT 0,
                    render_id TEXT,
                    image_path TEXT,
                    season_number INTEGER NOT NULL,
                    FOREIGN KEY (season_number) REFERENCES black_pass_seasons(season_number)
                )
            """)
            
            # Таблица стандартных уровней BLACK PASS
            await db.execute("""
                CREATE TABLE IF NOT EXISTS black_pass_standard_levels (
                    id INTEGER PRIMARY KEY,
                    level_number INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    rarity INTEGER DEFAULT 0,
                    type_id INTEGER NOT NULL,
                    award_id INTEGER DEFAULT 0,
                    count INTEGER DEFAULT 0,
                    type_reward INTEGER DEFAULT 0,
                    render_id TEXT,
                    image_path TEXT,
                    season_number INTEGER NOT NULL,
                    FOREIGN KEY (season_number) REFERENCES black_pass_seasons(season_number)
                )
            """)
            
            # Таблица задач BLACK PASS
            await db.execute("""
                CREATE TABLE IF NOT EXISTS black_pass_tasks (
                    id INTEGER PRIMARY KEY,
                    type_id INTEGER NOT NULL,
                    type_name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    requirement_description TEXT,
                    count INTEGER DEFAULT 0,
                    award INTEGER DEFAULT 0,
                    route_id INTEGER,
                    level INTEGER DEFAULT 0,
                    type_btn INTEGER DEFAULT 0,
                    conditions INTEGER,
                    season_number INTEGER NOT NULL,
                    FOREIGN KEY (season_number) REFERENCES black_pass_seasons(season_number)
                )
            """)
            
            # Создаем индексы для быстрого поиска
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_vehicles_name ON vehicles(name)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_vehicles_market_name ON vehicles(market_name)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_server_online_stats_timestamp ON server_online_stats(timestamp)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_server_online_stats_server_id ON server_online_stats(server_id)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_black_pass_seasons_number ON black_pass_seasons(season_number)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_black_pass_premium_levels_season ON black_pass_premium_levels(season_number)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_black_pass_standard_levels_season ON black_pass_standard_levels(season_number)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_black_pass_tasks_season ON black_pass_tasks(season_number)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_black_pass_tasks_type ON black_pass_tasks(type_id)
            """)
            
            # Таблица обязательных каналов для подписки
            await db.execute("""
                CREATE TABLE IF NOT EXISTS required_channels (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id TEXT NOT NULL UNIQUE,
                    channel_username TEXT,
                    channel_title TEXT,
                    display_order INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица розыгрышей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS giveaways (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    text TEXT NOT NULL,
                    required_channel_id TEXT,
                    winners_count INTEGER DEFAULT 1,
                    is_active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица участников розыгрышей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS giveaway_participants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    giveaway_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (giveaway_id) REFERENCES giveaways(id) ON DELETE CASCADE,
                    UNIQUE(giveaway_id, user_id)
                )
            """)
            
            # Таблица рекламы (прайс-лист и контакт)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS advertising (
                    id INTEGER PRIMARY KEY DEFAULT 1,
                    broadcast_price TEXT DEFAULT '',
                    giveaway_price TEXT DEFAULT '',
                    channel_post_price TEXT DEFAULT '',
                    contact_info TEXT DEFAULT '',
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    CHECK (id = 1)
                )
            """)
            
            # Вставляем начальную запись, если её нет
            await db.execute("""
                INSERT OR IGNORE INTO advertising (id, broadcast_price, giveaway_price, channel_post_price, contact_info) 
                VALUES (1, '', '', '', '')
            """)
            
            # Таблица победителей розыгрышей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS giveaway_winners (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    giveaway_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    selected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    notification_sent BOOLEAN DEFAULT 0,
                    notification_sent_at DATETIME,
                    FOREIGN KEY (giveaway_id) REFERENCES giveaways(id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES giveaway_participants(user_id),
                    UNIQUE(giveaway_id, user_id)
                )
            """)
            
            # Миграция: добавляем поля для отслеживания уведомлений, если их нет
            try:
                await db.execute("ALTER TABLE giveaway_winners ADD COLUMN notification_sent BOOLEAN DEFAULT 0")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            try:
                await db.execute("ALTER TABLE giveaway_winners ADD COLUMN notification_sent_at DATETIME")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_required_channels_active 
                ON required_channels(is_active, display_order)
            """)
            
            # Таблица кейсов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS cases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    image_path TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    display_order INTEGER DEFAULT 0,
                    is_stars_case BOOLEAN DEFAULT 0,
                    stars_price INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Миграция: добавляем поля для Stars кейсов, если их нет
            try:
                await db.execute("ALTER TABLE cases ADD COLUMN is_stars_case BOOLEAN DEFAULT 0")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            try:
                await db.execute("ALTER TABLE cases ADD COLUMN stars_price INTEGER DEFAULT 0")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            # Таблица призов в кейсах
            await db.execute("""
                CREATE TABLE IF NOT EXISTS case_prizes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id INTEGER NOT NULL,
                    prize_name TEXT NOT NULL,
                    prize_description TEXT,
                    donate_amount INTEGER NOT NULL DEFAULT 0,
                    drop_chance REAL NOT NULL DEFAULT 0.0,
                    display_order INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
                )
            """)
            
            # Таблица истории открытий кейсов пользователями
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_case_opens (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    case_id INTEGER NOT NULL,
                    prize_id INTEGER NOT NULL,
                    opened_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (case_id) REFERENCES cases(id),
                    FOREIGN KEY (prize_id) REFERENCES case_prizes(id)
                )
            """)
            
            # Таблица баланса пользователей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_balance (
                    user_id INTEGER PRIMARY KEY,
                    balance INTEGER NOT NULL DEFAULT 0,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица истории баланса
            await db.execute("""
                CREATE TABLE IF NOT EXISTS balance_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    amount INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    description TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES user_balance(user_id)
                )
            """)
            
            # Таблица блокировок открытия кейсов (для сброса попыток без удаления истории)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS case_open_locks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    case_id INTEGER NOT NULL,
                    locked_until DATETIME NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, case_id)
                )
            """)
            
            # Таблица настроек проверки ссылок для кейсов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS case_verification_settings (
                    id INTEGER PRIMARY KEY DEFAULT 1,
                    is_enabled BOOLEAN DEFAULT 0,
                    rotation_interval_minutes INTEGER DEFAULT 60,
                    CHECK (id = 1)
                )
            """)
            
            # Вставляем начальную запись, если её нет
            await db.execute("""
                INSERT OR IGNORE INTO case_verification_settings (id, is_enabled, rotation_interval_minutes) 
                VALUES (1, 0, 60)
            """)
            
            # Таблица ссылок для проверки
            await db.execute("""
                CREATE TABLE IF NOT EXISTS case_verification_links (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    display_order INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_used_at DATETIME,
                    post_date DATETIME
                )
            """)
            
            # Миграция: добавляем поле post_date, если его нет
            try:
                await db.execute("ALTER TABLE case_verification_links ADD COLUMN post_date DATETIME")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            # Таблица кликов по ссылкам (статистика по дням)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS case_link_clicks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    link_id INTEGER NOT NULL,
                    click_date DATE NOT NULL,
                    click_count INTEGER DEFAULT 0,
                    FOREIGN KEY (link_id) REFERENCES case_verification_links(id) ON DELETE CASCADE,
                    UNIQUE(link_id, click_date)
                )
            """)
            
            # Таблица настроек вывода доната
            await db.execute("""
                CREATE TABLE IF NOT EXISTS withdrawal_settings (
                    id INTEGER PRIMARY KEY DEFAULT 1,
                    min_amount INTEGER DEFAULT 450,
                    CHECK (id = 1)
                )
            """)
            
            # Вставляем начальную запись, если её нет
            await db.execute("""
                INSERT OR IGNORE INTO withdrawal_settings (id, min_amount) 
                VALUES (1, 450)
            """)
            
            # Таблица сессий проверки пользователей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS case_verification_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    case_id INTEGER NOT NULL,
                    link_id INTEGER,
                    session_token TEXT NOT NULL UNIQUE,
                    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    verified_at DATETIME,
                    is_verified BOOLEAN DEFAULT 0,
                    FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE,
                    FOREIGN KEY (link_id) REFERENCES case_verification_links(id) ON DELETE SET NULL
                )
            """)
            
            # Таблица заявок на вывод доната
            await db.execute("""
                CREATE TABLE IF NOT EXISTS withdrawal_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    amount INTEGER NOT NULL,
                    game_nickname TEXT NOT NULL,
                    server_name TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    completed_at DATETIME,
                    completed_by_user_id INTEGER,
                    rejection_reason TEXT,
                    FOREIGN KEY (user_id) REFERENCES users_stats(user_id)
                )
            """)
            
            # Миграция: добавляем поле rejection_reason, если его нет
            try:
                await db.execute("ALTER TABLE withdrawal_requests ADD COLUMN rejection_reason TEXT")
            except aiosqlite.OperationalError:
                pass  # Колонка уже существует
            
            # Таблица промокодов для BLACK RUSSIA (старая система - просто список промокодов)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS promocodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    description TEXT,
                    reward TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица промокодов для бота (новая система - активация промокодов с наградами)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS bot_promocodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    reward_type TEXT NOT NULL,
                    reward_value INTEGER NOT NULL,
                    case_id INTEGER,
                    max_uses INTEGER NOT NULL DEFAULT 1,
                    current_uses INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (case_id) REFERENCES cases(id)
                )
            """)
            
            # Таблица использования промокодов бота пользователями
            await db.execute("""
                CREATE TABLE IF NOT EXISTS bot_promocode_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    promocode_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    used_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (promocode_id) REFERENCES bot_promocodes(id),
                    FOREIGN KEY (user_id) REFERENCES users_stats(user_id),
                    UNIQUE(promocode_id, user_id)
                )
            """)
            
            # Таблица бесплатных прокруток кейсов от промокодов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_free_case_spins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    case_id INTEGER NOT NULL,
                    spins_count INTEGER NOT NULL DEFAULT 0,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users_stats(user_id),
                    FOREIGN KEY (case_id) REFERENCES cases(id),
                    UNIQUE(user_id, case_id)
                )
            """)
            
            # Таблица настроек реферальной системы
            await db.execute("""
                CREATE TABLE IF NOT EXISTS referral_settings (
                    id INTEGER PRIMARY KEY DEFAULT 1,
                    reward_amount INTEGER NOT NULL DEFAULT 100,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    CHECK (id = 1)
                )
            """)
            
            # Вставляем начальную запись, если её нет
            await db.execute("""
                INSERT OR IGNORE INTO referral_settings (id, reward_amount)
                VALUES (1, 100)
            """)
            
            # Таблица рефералов (кто кого пригласил)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS referrals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    referrer_id INTEGER NOT NULL,
                    referred_id INTEGER NOT NULL,
                    reward_amount INTEGER NOT NULL DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (referrer_id) REFERENCES users_stats(user_id),
                    FOREIGN KEY (referred_id) REFERENCES users_stats(user_id),
                    UNIQUE(referred_id)
                )
            """)
            
            # Временная таблица для хранения реферальных ссылок до подписки
            await db.execute("""
                CREATE TABLE IF NOT EXISTS pending_referrals (
                    referred_id INTEGER PRIMARY KEY,
                    referrer_id INTEGER NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (referrer_id) REFERENCES users_stats(user_id)
                )
            """)
            
            # Индексы для кейсов
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_cases_active 
                ON cases(is_active, display_order)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_case_prizes_case 
                ON case_prizes(case_id, is_active)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_case_opens_user 
                ON user_case_opens(user_id, opened_at)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_case_opens_date 
                ON user_case_opens(user_id, DATE(opened_at))
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_balance_history_user 
                ON balance_history(user_id, created_at)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_promocodes_code 
                ON promocodes(code, is_active)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_bot_promocodes_code 
                ON bot_promocodes(code, is_active)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_bot_promocode_usage_user 
                ON bot_promocode_usage(user_id, promocode_id)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_free_case_spins_user 
                ON user_free_case_spins(user_id, case_id)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_referrals_referrer 
                ON referrals(referrer_id, created_at)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_referrals_referred 
                ON referrals(referred_id)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_pending_referrals_referred 
                ON pending_referrals(referred_id)
            """)
            
            # Добавляем колонку image_path, если её нет (для существующих БД)
            try:
                await db.execute("ALTER TABLE businesses ADD COLUMN image_path TEXT")
                await db.commit()
            except aiosqlite.OperationalError:
                # Колонка уже существует
                pass
            
            await db.commit()

    async def add_business_type(self, name: str) -> int:
        """Добавить тип бизнеса"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "INSERT OR IGNORE INTO business_types (name) VALUES (?)",
                (name,)
            )
            await db.commit()
            if cursor.lastrowid:
                return cursor.lastrowid
            # Если уже существует, получить ID
            cursor = await db.execute(
                "SELECT id FROM business_types WHERE name = ?",
                (name,)
            )
            row = await cursor.fetchone()
            return row[0] if row else None

    async def add_business(self, name: str, info: str, type_id: Optional[int] = None, 
                          number: Optional[int] = None, is_unique: bool = False, 
                          image_path: Optional[str] = None):
        """Добавить бизнес"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO businesses (name, type_id, number, info, image_path, is_unique)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, type_id, number, info, image_path, 1 if is_unique else 0))
            await db.commit()

    async def get_unique_businesses(self) -> List[Dict]:
        """Получить список уникальных бизнесов"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, name, info, image_path FROM businesses 
                WHERE is_unique = 1 
                ORDER BY name
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_business_types(self) -> List[Dict]:
        """Получить список типов номерных бизнесов"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, name FROM business_types 
                ORDER BY name
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_businesses_by_type(self, type_id: int) -> List[Dict]:
        """Получить список бизнесов по типу"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, name, number, info, image_path FROM businesses 
                WHERE type_id = ? AND is_unique = 0
                ORDER BY number
            """, (type_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_business_type_by_id(self, type_id: int) -> Optional[Dict]:
        """Получить тип бизнеса по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT id, name FROM business_types WHERE id = ?",
                (type_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_business_info(self, business_id: int) -> Optional[Dict]:
        """Получить информацию о бизнесе"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT b.id, b.name, b.info, b.number, b.is_unique, b.image_path, bt.name as type_name, b.type_id
                FROM businesses b
                LEFT JOIN business_types bt ON b.type_id = bt.id
                WHERE b.id = ?
            """, (business_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_business_locations(self) -> Optional[str]:
        """Получить текст расположения бизнесов"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT locations_text FROM business_locations WHERE id = 1"
            )
            row = await cursor.fetchone()
            return row[0] if row else None

    async def update_business_locations(self, locations_text: str) -> bool:
        """Обновить текст расположения бизнесов"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE business_locations 
                SET locations_text = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE id = 1
            """, (locations_text,))
            await db.commit()
            return cursor.rowcount > 0

    async def get_update_leak(self) -> Optional[Dict]:
        """Получить текст слива обновления"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT text, updated_at FROM update_leak WHERE id = 1"
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def update_update_leak_text(self, text: str) -> bool:
        """Обновить текст слива обновления"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE update_leak 
                SET text = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE id = 1
            """, (text,))
            await db.commit()
            return cursor.rowcount > 0

    async def get_update_leak_images(self) -> List[Dict]:
        """Получить все изображения слива обновления"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, image_path, display_order 
                FROM update_leak_images 
                ORDER BY display_order, id
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def add_update_leak_image(self, image_path: str, display_order: int = 0) -> int:
        """Добавить изображение для слива обновления"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO update_leak_images (image_path, display_order)
                VALUES (?, ?)
            """, (image_path, display_order))
            await db.commit()
            return cursor.lastrowid

    async def delete_update_leak_image(self, image_id: int) -> bool:
        """Удалить изображение слива обновления"""
        async with aiosqlite.connect(self.db_path) as db:
            # Получаем информацию об изображении перед удалением
            cursor = await db.execute(
                "SELECT image_path FROM update_leak_images WHERE id = ?",
                (image_id,)
            )
            row = await cursor.fetchone()
            
            cursor = await db.execute(
                "DELETE FROM update_leak_images WHERE id = ?",
                (image_id,)
            )
            await db.commit()
            return cursor.rowcount > 0

    async def update_update_leak_image_order(self, image_id: int, display_order: int) -> bool:
        """Обновить порядок отображения изображения"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE update_leak_images 
                SET display_order = ? 
                WHERE id = ?
            """, (display_order, image_id))
            await db.commit()
            return cursor.rowcount > 0

    # Методы для работы с командами игры
    async def add_command(self, category: str, command: str, description: str, keywords: str = None) -> int:
        """Добавить команду в базу данных"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO commands (category, command, description, keywords)
                VALUES (?, ?, ?, ?)
            """, (category, command, description, keywords))
            await db.commit()
            return cursor.lastrowid

    async def search_commands(self, search_query: str) -> List[Dict]:
        """Поиск команд по ключевым словам, названию команды или описанию"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Разбиваем поисковый запрос на отдельные слова
            search_terms = search_query.lower().split()
            
            # Формируем условия поиска для каждого слова
            conditions = []
            params = []
            
            for term in search_terms:
                search_pattern = f"%{term}%"
                conditions.append("""
                    (LOWER(command) LIKE ? 
                     OR LOWER(description) LIKE ? 
                     OR LOWER(keywords) LIKE ?)
                """)
                params.extend([search_pattern, search_pattern, search_pattern])
            
            # Объединяем условия через AND (все слова должны совпадать)
            where_clause = " AND ".join(conditions)
            
            cursor = await db.execute(f"""
                SELECT id, category, command, description, keywords
                FROM commands
                WHERE {where_clause}
                ORDER BY 
                    CASE 
                        WHEN LOWER(command) LIKE ? THEN 1
                        WHEN LOWER(keywords) LIKE ? THEN 2
                        ELSE 3
                    END,
                    category, command
                LIMIT 50
            """, params + [f"%{search_query.lower()}%", f"%{search_query.lower()}%"])
            
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_commands_by_category(self, category: str = None) -> List[Dict]:
        """Получить все команды, опционально отфильтрованные по категории"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if category:
                cursor = await db.execute("""
                    SELECT id, category, command, description, keywords
                    FROM commands
                    WHERE category = ?
                    ORDER BY command
                """, (category,))
            else:
                cursor = await db.execute("""
                    SELECT id, category, command, description, keywords
                    FROM commands
                    ORDER BY category, command
                """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_all_categories(self) -> List[str]:
        """Получить список всех категорий команд"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT DISTINCT category
                FROM commands
                ORDER BY category
            """)
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

    async def get_all_businesses(self) -> List[Dict]:
        """Получить все бизнесы"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT b.id, b.name, b.info, b.number, b.is_unique, b.image_path, bt.name as type_name, b.type_id
                FROM businesses b
                LEFT JOIN business_types bt ON b.type_id = bt.id
                ORDER BY b.is_unique DESC, bt.name, b.number
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def update_business(self, business_id: int, name: str, info: str, 
                             type_id: Optional[int] = None, number: Optional[int] = None, 
                             is_unique: bool = False, image_path: Optional[str] = None) -> bool:
        """Обновить бизнес"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE businesses 
                SET name = ?, info = ?, type_id = ?, number = ?, is_unique = ?, image_path = ?
                WHERE id = ?
            """, (name, info, type_id, number, 1 if is_unique else 0, image_path, business_id))
            await db.commit()
            return cursor.rowcount > 0

    async def delete_business(self, business_id: int) -> bool:
        """Удалить бизнес"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM businesses WHERE id = ?", (business_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def delete_business_type(self, type_id: int) -> bool:
        """Удалить тип бизнеса"""
        async with aiosqlite.connect(self.db_path) as db:
            # Сначала удаляем все бизнесы этого типа
            await db.execute("DELETE FROM businesses WHERE type_id = ?", (type_id,))
            # Затем удаляем сам тип
            cursor = await db.execute("DELETE FROM business_types WHERE id = ?", (type_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def update_business_type(self, type_id: int, name: str) -> bool:
        """Обновить тип бизнеса"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "UPDATE business_types SET name = ? WHERE id = ?",
                (name, type_id)
            )
            await db.commit()
            return cursor.rowcount > 0

    # Методы для работы с автомобилями
    async def add_vehicle(self, vehicle_data: Dict, is_new: bool = False, image_name: str = None) -> bool:
        """Добавить автомобиль в базу данных"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute("""
                    INSERT OR REPLACE INTO vehicles (
                        id, modelid, name, market_name, cost, speed, acceleration,
                        weight, epp, handling_stock, handling_comfort, handling_sport,
                        handling_drift, handling_sport_plus, image_name, is_new
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    vehicle_data.get('id'),
                    vehicle_data.get('modelid'),
                    vehicle_data.get('name'),
                    vehicle_data.get('market_name'),
                    vehicle_data.get('cost', 0),
                    vehicle_data.get('speed', 0),
                    vehicle_data.get('acceleration', 0),
                    vehicle_data.get('weight', 0),
                    vehicle_data.get('epp', 0),
                    json.dumps(vehicle_data.get('handlingStock', [])),
                    json.dumps(vehicle_data.get('handlingComfort', [])),
                    json.dumps(vehicle_data.get('handlingSport', [])),
                    json.dumps(vehicle_data.get('handlingDrift', [])),
                    json.dumps(vehicle_data.get('handlingSportPlus', [])),
                    image_name,
                    1 if is_new else 0
                ))
                await db.commit()
                return True
            except Exception as e:
                print(f"Ошибка при добавлении автомобиля {vehicle_data.get('id')}: {e}")
                return False

    async def search_vehicles(self, query: str, limit: int = 10) -> List[Dict]:
        """Поиск автомобилей по названию с приоритетами"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            query_normalized = query.strip()
            query_lower = query_normalized.lower()
            query_upper = query_normalized.upper()
            
            # Поиск с приоритетами: точное совпадение > начало строки > вхождение
            cursor = await db.execute("""
                SELECT id, modelid, name, market_name, cost, speed, acceleration,
                       weight, epp, handling_stock, handling_comfort, handling_sport,
                       handling_drift, handling_sport_plus, image_name, is_new,
                       CASE 
                           WHEN name = ? OR market_name = ? THEN 1
                           WHEN name LIKE ? OR market_name LIKE ? THEN 2
                           WHEN name LIKE ? OR market_name LIKE ? THEN 3
                           WHEN name LIKE ? OR market_name LIKE ? THEN 4
                           ELSE 5
                       END as priority
                FROM vehicles
                WHERE name LIKE ? OR market_name LIKE ?
                   OR name LIKE ? OR market_name LIKE ?
                   OR name LIKE ? OR market_name LIKE ?
                ORDER BY priority, name
                LIMIT ?
            """, (
                query_normalized, query_normalized,  # точное совпадение
                f"{query_normalized}%", f"{query_normalized}%",  # начало строки
                f"%{query_normalized}%", f"%{query_normalized}%",  # вхождение
                f"%{query_lower}%", f"%{query_lower}%",  # нижний регистр
                f"%{query_normalized}%", f"%{query_normalized}%",  # для WHERE
                f"%{query_lower}%", f"%{query_lower}%",
                f"%{query_upper}%", f"%{query_upper}%",
                limit
            ))
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                vehicle = dict(row)
                # Удаляем поле priority, оно использовалось только для сортировки
                if 'priority' in vehicle:
                    del vehicle['priority']
                # Преобразуем JSON строки обратно в списки
                for field in ['handling_stock', 'handling_comfort', 'handling_sport', 
                             'handling_drift', 'handling_sport_plus']:
                    if vehicle[field]:
                        try:
                            vehicle[field] = json.loads(vehicle[field])
                        except:
                            vehicle[field] = []
                    else:
                        vehicle[field] = []
                result.append(vehicle)
            return result

    async def get_vehicle_by_id(self, vehicle_id: int) -> Optional[Dict]:
        """Получить автомобиль по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, modelid, name, market_name, cost, speed, acceleration,
                       weight, epp, handling_stock, handling_comfort, handling_sport,
                       handling_drift, handling_sport_plus, image_name, is_new
                FROM vehicles
                WHERE id = ?
            """, (vehicle_id,))
            row = await cursor.fetchone()
            if row:
                vehicle = dict(row)
                # Преобразуем JSON строки обратно в списки
                for field in ['handling_stock', 'handling_comfort', 'handling_sport', 
                             'handling_drift', 'handling_sport_plus']:
                    if vehicle[field]:
                        try:
                            vehicle[field] = json.loads(vehicle[field])
                        except:
                            vehicle[field] = []
                    else:
                        vehicle[field] = []
                return vehicle
            return None

    async def get_new_vehicles(self) -> List[Dict]:
        """Получить все новые автомобили"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, modelid, name, market_name, cost, speed, acceleration,
                       weight, epp, handling_stock, handling_comfort, handling_sport,
                       handling_drift, handling_sport_plus, image_name, is_new
                FROM vehicles
                WHERE is_new = 1
                ORDER BY name
            """)
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                vehicle = dict(row)
                # Преобразуем JSON строки обратно в списки
                for field in ['handling_stock', 'handling_comfort', 'handling_sport', 
                             'handling_drift', 'handling_sport_plus']:
                    if vehicle[field]:
                        try:
                            vehicle[field] = json.loads(vehicle[field])
                        except:
                            vehicle[field] = []
                    else:
                        vehicle[field] = []
                result.append(vehicle)
            return result

    async def mark_vehicle_as_old(self, vehicle_id: int) -> bool:
        """Пометить автомобиль как не новый"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE vehicles SET is_new = 0 WHERE id = ?
            """, (vehicle_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def get_all_vehicles_ids(self) -> List[Dict]:
        """Получить все ID автомобилей"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT id FROM vehicles")
            rows = await cursor.fetchall()
            return [{'id': row[0]} for row in rows]

    async def get_vehicles_stats(self) -> Dict[str, int]:
        """Получить статистику по автомобилям"""
        async with aiosqlite.connect(self.db_path) as db:
            # Общее количество
            cursor = await db.execute("SELECT COUNT(*) FROM vehicles")
            total = (await cursor.fetchone())[0]
            
            # Количество с изображениями
            cursor = await db.execute("SELECT COUNT(*) FROM vehicles WHERE image_name IS NOT NULL AND image_name != ''")
            with_images = (await cursor.fetchone())[0]
            
            return {
                'total': total,
                'with_images': with_images
            }

    # Методы для работы с промокодами
    async def get_all_promocodes(self) -> List[Dict]:
        """Получить все промокоды"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, code, description, reward, is_active, created_at, updated_at
                FROM promocodes
                ORDER BY created_at DESC
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_active_promocodes(self) -> List[Dict]:
        """Получить только активные промокоды"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, code, description, reward, is_active, created_at, updated_at
                FROM promocodes
                WHERE is_active = 1
                ORDER BY created_at DESC
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def add_promocode(self, code: str, description: str = "", reward: str = "", is_active: bool = True) -> int:
        """Добавить промокод"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO promocodes (code, description, reward, is_active)
                VALUES (?, ?, ?, ?)
            """, (code, description, reward, 1 if is_active else 0))
            await db.commit()
            return cursor.lastrowid

    async def update_promocode(self, promocode_id: int, code: str, description: str = "", 
                               reward: str = "", is_active: bool = True) -> bool:
        """Обновить промокод"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE promocodes
                SET code = ?, description = ?, reward = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (code, description, reward, 1 if is_active else 0, promocode_id))
            await db.commit()
            return cursor.rowcount > 0

    async def delete_promocode(self, promocode_id: int) -> bool:
        """Удалить промокод"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM promocodes WHERE id = ?", (promocode_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def get_promocode_by_id(self, promocode_id: int) -> Optional[Dict]:
        """Получить промокод по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, code, description, reward, is_active, created_at, updated_at
                FROM promocodes
                WHERE id = ?
            """, (promocode_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    # Методы для работы с материалами крафта
    async def get_all_craft_materials(self) -> List[Dict]:
        """Получить все материалы для крафта"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, name, description, location_info, image_path, created_at, updated_at
                FROM craft_materials
                ORDER BY name
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_craft_material_by_id(self, material_id: int) -> Optional[Dict]:
        """Получить материал по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, name, description, location_info, image_path, created_at, updated_at
                FROM craft_materials
                WHERE id = ?
            """, (material_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def add_craft_material(self, name: str, description: str = "", 
                                 location_info: str = "", image_path: str = None) -> int:
        """Добавить материал для крафта"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO craft_materials (name, description, location_info, image_path)
                VALUES (?, ?, ?, ?)
            """, (name, description, location_info, image_path))
            await db.commit()
            return cursor.lastrowid

    async def update_craft_material(self, material_id: int, name: str, description: str = "",
                                   location_info: str = "", image_path: str = None) -> bool:
        """Обновить материал для крафта"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE craft_materials
                SET name = ?, description = ?, location_info = ?, image_path = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (name, description, location_info, image_path, material_id))
            await db.commit()
            return cursor.rowcount > 0

    async def delete_craft_material(self, material_id: int) -> bool:
        """Удалить материал для крафта"""
        async with aiosqlite.connect(self.db_path) as db:
            # Получаем информацию о материале перед удалением
            material = await self.get_craft_material_by_id(material_id)
            
            cursor = await db.execute("DELETE FROM craft_materials WHERE id = ?", (material_id,))
            await db.commit()
            
            # Удаляем изображение, если оно есть
            if material and material.get('image_path'):
                import os
                image_path = os.path.join("uploads", material['image_path'])
                if os.path.exists(image_path):
                    try:
                        os.remove(image_path)
                    except:
                        pass
            
            return cursor.rowcount > 0

    # Методы для работы со скинами
    async def add_skin(self, skin_data: Dict, is_new: bool = False, image_name: str = None) -> bool:
        """Добавить скин в базу данных"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute("""
                    INSERT OR REPLACE INTO skins (
                        internal_id, model_id, name, description, rarity, trade_max_price, image_name, is_new
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    skin_data.get('internalId'),
                    skin_data.get('modelId'),
                    skin_data.get('name'),
                    skin_data.get('description'),
                    skin_data.get('rarity', 0),
                    skin_data.get('tradeMaxPrice', 0),
                    image_name,
                    1 if is_new else 0
                ))
                await db.commit()
                return True
            except Exception as e:
                print(f"Ошибка при добавлении скина {skin_data.get('internalId')}: {e}")
                return False

    async def search_skins(self, query: str, limit: int = 10) -> List[Dict]:
        """Поиск скинов по названию или ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            query_normalized = query.strip()
            query_lower = query_normalized.lower()
            query_upper = query_normalized.upper()
            
            # Проверяем, является ли запрос числом (поиск по ID)
            is_numeric = False
            query_id = None
            try:
                query_id = int(query_normalized)
                is_numeric = True
            except ValueError:
                pass
            
            # Если запрос - число, ищем по ID с приоритетом
            if is_numeric:
                cursor = await db.execute("""
                    SELECT internal_id, model_id, name, description, rarity, trade_max_price, image_name, is_new,
                           CASE 
                               WHEN internal_id = ? THEN 1
                               WHEN model_id = ? THEN 2
                               WHEN name LIKE ? THEN 3
                               WHEN name LIKE ? THEN 4
                               ELSE 5
                           END as priority
                    FROM skins
                    WHERE internal_id = ? OR model_id = ? OR name LIKE ? OR name LIKE ?
                    ORDER BY priority, name
                    LIMIT ?
                """, (
                    query_id, query_id,  # точное совпадение по ID
                    f"{query_normalized}%", f"%{query_normalized}%",  # по названию
                    query_id, query_id,  # для WHERE
                    f"%{query_normalized}%", f"%{query_lower}%",
                    limit
                ))
            else:
                # Если запрос - текст, ищем только по названию
                # Используем несколько вариантов для поиска независимо от регистра
                cursor = await db.execute("""
                    SELECT internal_id, model_id, name, description, rarity, trade_max_price, image_name, is_new,
                           CASE 
                               WHEN name = ? THEN 1
                               WHEN name LIKE ? THEN 2
                               WHEN name LIKE ? THEN 3
                               WHEN name LIKE ? THEN 4
                               WHEN name LIKE ? THEN 5
                               ELSE 6
                           END as priority
                    FROM skins
                    WHERE name LIKE ? OR name LIKE ? OR name LIKE ? OR name LIKE ? OR name LIKE ?
                    ORDER BY priority, name
                    LIMIT ?
                """, (
                    query_normalized,  # точное совпадение
                    f"{query_normalized}%",  # начало строки
                    f"%{query_normalized}%",  # вхождение
                    f"%{query_lower}%",  # нижний регистр
                    f"%{query_upper}%",  # верхний регистр
                    f"%{query_normalized}%",  # для WHERE
                    f"%{query_lower}%",
                    f"%{query_upper}%",
                    f"{query_normalized}%",
                    f"{query_lower}%",
                    limit
                ))
            
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                skin = dict(row)
                # Удаляем поле priority, оно использовалось только для сортировки
                if 'priority' in skin:
                    del skin['priority']
                # Обрабатываем None значения
                if skin.get('trade_max_price') is None:
                    skin['trade_max_price'] = 0
                if skin.get('rarity') is None:
                    skin['rarity'] = 0
                result.append(skin)
            return result

    async def get_skin_by_id(self, internal_id: int) -> Optional[Dict]:
        """Получить скин по internal_id"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT internal_id, model_id, name, description, rarity, trade_max_price, image_name, is_new
                FROM skins
                WHERE internal_id = ?
            """, (internal_id,))
            row = await cursor.fetchone()
            if row:
                skin = dict(row)
                # Убеждаемся, что None значения обработаны правильно
                if skin.get('trade_max_price') is None:
                    skin['trade_max_price'] = 0
                if skin.get('rarity') is None:
                    skin['rarity'] = 0
                return skin
            return None

    async def get_new_skins(self) -> List[Dict]:
        """Получить все новые скины"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT internal_id, model_id, name, description, rarity, trade_max_price, image_name, is_new
                FROM skins
                WHERE is_new = 1
                ORDER BY name
            """)
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                skin = dict(row)
                # Обрабатываем None значения
                if skin.get('trade_max_price') is None:
                    skin['trade_max_price'] = 0
                if skin.get('rarity') is None:
                    skin['rarity'] = 0
                result.append(skin)
            return result

    async def mark_skin_as_old(self, internal_id: int) -> bool:
        """Пометить скин как не новый"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE skins SET is_new = 0 WHERE internal_id = ?
            """, (internal_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def get_all_skins_ids(self) -> List[Dict]:
        """Получить все ID скинов"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT internal_id FROM skins")
            rows = await cursor.fetchall()
            return [{'internal_id': row[0]} for row in rows]

    async def get_skins_stats(self) -> Dict[str, int]:
        """Получить статистику по скинам"""
        async with aiosqlite.connect(self.db_path) as db:
            # Общее количество
            cursor = await db.execute("SELECT COUNT(*) FROM skins")
            total = (await cursor.fetchone())[0]
            
            # Количество с изображениями
            cursor = await db.execute("SELECT COUNT(*) FROM skins WHERE image_name IS NOT NULL AND image_name != ''")
            with_images = (await cursor.fetchone())[0]
            
            return {
                'total': total,
                'with_images': with_images
            }

    async def get_all_skins(self) -> List[Dict]:
        """Получить все скины"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT internal_id, model_id, name, description, rarity, trade_max_price, image_name
                FROM skins
                ORDER BY name
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def update_skin(self, internal_id: int, model_id: int, name: str, 
                         description: str = "", rarity: int = 0, trade_max_price: int = 0) -> bool:
        """Обновить скин"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE skins
                SET model_id = ?, name = ?, description = ?, rarity = ?, trade_max_price = ?
                WHERE internal_id = ?
            """, (model_id, name, description, rarity, trade_max_price, internal_id))
            await db.commit()
            return cursor.rowcount > 0

    async def delete_skin(self, internal_id: int) -> bool:
        """Удалить скин"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM skins WHERE internal_id = ?", (internal_id,))
            await db.commit()
            return cursor.rowcount > 0

    # Методы для работы со статистикой пользователей
    async def update_user_stats(self, user_id: int, username: str = None, 
                                first_name: str = None, last_name: str = None, 
                                action_type: str = "message"):
        """Обновить статистику пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, существует ли пользователь
            cursor = await db.execute("SELECT user_id FROM users_stats WHERE user_id = ?", (user_id,))
            user_exists = await cursor.fetchone()
            
            if user_exists:
                # Обновляем существующего пользователя
                await db.execute("""
                    UPDATE users_stats
                    SET last_seen = CURRENT_TIMESTAMP,
                        message_count = message_count + 1,
                        username = COALESCE(?, username),
                        first_name = COALESCE(?, first_name),
                        last_name = COALESCE(?, last_name)
                    WHERE user_id = ?
                """, (username, first_name, last_name, user_id))
            else:
                # Создаем нового пользователя
                await db.execute("""
                    INSERT INTO users_stats (user_id, username, first_name, last_name, first_seen, last_seen, message_count)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1)
                """, (user_id, username, first_name, last_name))
            
            # Записываем активность
            await db.execute("""
                INSERT INTO user_activity (user_id, action_type)
                VALUES (?, ?)
            """, (user_id, action_type))
            
            await db.commit()

    async def get_total_users(self) -> int:
        """Получить общее количество пользователей"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT COUNT(*) as count FROM users_stats")
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def get_active_users_count(self, days: int = None) -> int:
        """Получить количество активных пользователей за период"""
        async with aiosqlite.connect(self.db_path) as db:
            if days:
                cursor = await db.execute("""
                    SELECT COUNT(DISTINCT user_id) as count
                    FROM user_activity
                    WHERE timestamp >= datetime('now', '-' || ? || ' days')
                """, (days,))
            else:
                cursor = await db.execute("SELECT COUNT(*) as count FROM users_stats WHERE is_active = 1")
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def get_users_stats_by_period(self) -> Dict:
        """Получить статистику пользователей по периодам"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Всего пользователей
            cursor = await db.execute("SELECT COUNT(*) as count FROM users_stats")
            total = (await cursor.fetchone())[0]
            
            # За сегодня
            cursor = await db.execute("""
                SELECT COUNT(DISTINCT user_id) as count
                FROM user_activity
                WHERE date(timestamp) = date('now')
            """)
            today = (await cursor.fetchone())[0]
            
            # За неделю
            cursor = await db.execute("""
                SELECT COUNT(DISTINCT user_id) as count
                FROM user_activity
                WHERE timestamp >= datetime('now', '-7 days')
            """)
            week = (await cursor.fetchone())[0]
            
            # За месяц
            cursor = await db.execute("""
                SELECT COUNT(DISTINCT user_id) as count
                FROM user_activity
                WHERE timestamp >= datetime('now', '-30 days')
            """)
            month = (await cursor.fetchone())[0]
            
            return {
                'total': total,
                'today': today,
                'week': week,
                'month': month
            }

    async def get_daily_activity_stats(self, days: int = 30) -> List[Dict]:
        """Получить статистику активности по дням"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    date(timestamp) as date,
                    COUNT(DISTINCT user_id) as unique_users,
                    COUNT(*) as total_actions
                FROM user_activity
                WHERE timestamp >= datetime('now', '-' || ? || ' days')
                GROUP BY date(timestamp)
                ORDER BY date(timestamp)
            """, (days,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_all_users_for_broadcast(self) -> List[Dict]:
        """Получить всех активных пользователей для рассылки (не заблокированных бота)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT DISTINCT user_id, username, first_name, last_name
                FROM users_stats
                WHERE is_active = 1
                ORDER BY user_id
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # Методы для работы с рассылками
    async def create_broadcast(self, message_text: str = None, message_type: str = 'text', 
                               image_path: str = None, forwarded_from_chat_id: int = None,
                               forwarded_from_message_id: int = None, created_by_user_id: int = None) -> int:
        """Создать новую рассылку"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO broadcasts (
                    message_text, message_type, image_path, 
                    forwarded_from_chat_id, forwarded_from_message_id, created_by_user_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'draft')
            """, (message_text, message_type, image_path, forwarded_from_chat_id, 
                  forwarded_from_message_id, created_by_user_id))
            await db.commit()
            return cursor.lastrowid

    async def get_broadcast(self, broadcast_id: int) -> Optional[Dict]:
        """Получить информацию о рассылке"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM broadcasts WHERE id = ?
            """, (broadcast_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_all_broadcasts(self) -> List[Dict]:
        """Получить все рассылки"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM broadcasts 
                ORDER BY created_at DESC
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def update_broadcast_status(self, broadcast_id: int, status: str, 
                                     total_users: int = None, sent_users: int = None, 
                                     failed_users: int = None):
        """Обновить статус рассылки"""
        async with aiosqlite.connect(self.db_path) as db:
            updates = ["status = ?"]
            params = [status]
            
            if total_users is not None:
                updates.append("total_users = ?")
                params.append(total_users)
            if sent_users is not None:
                updates.append("sent_users = ?")
                params.append(sent_users)
            if failed_users is not None:
                updates.append("failed_users = ?")
                params.append(failed_users)
            
            if status == 'sent':
                updates.append("sent_at = datetime('now')")
            
            params.append(broadcast_id)
            
            await db.execute(f"""
                UPDATE broadcasts 
                SET {', '.join(updates)}
                WHERE id = ?
            """, params)
            await db.commit()

    async def add_broadcast_status(self, broadcast_id: int, user_id: int, status: str = 'pending', 
                                   error_message: str = None):
        """Добавить или обновить статус рассылки для пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            # Сначала проверяем, существует ли запись
            cursor = await db.execute("""
                SELECT id FROM broadcast_status 
                WHERE broadcast_id = ? AND user_id = ?
            """, (broadcast_id, user_id))
            existing = await cursor.fetchone()
            
            if existing:
                # Обновляем существующую запись
                await db.execute("""
                    UPDATE broadcast_status 
                    SET status = ?,
                        sent_at = CASE WHEN ? = 'sent' THEN datetime('now') ELSE sent_at END,
                        error_message = ?
                    WHERE broadcast_id = ? AND user_id = ?
                """, (status, status, error_message, broadcast_id, user_id))
            else:
                # Создаем новую запись
                await db.execute("""
                    INSERT INTO broadcast_status 
                    (broadcast_id, user_id, status, sent_at, error_message)
                    VALUES (?, ?, ?, 
                        CASE WHEN ? = 'sent' THEN datetime('now') ELSE NULL END, 
                        ?)
                """, (broadcast_id, user_id, status, status, error_message))
            await db.commit()

    async def get_broadcast_statistics(self, broadcast_id: int) -> Dict:
        """Получить статистику рассылки (только уникальные пользователи, последняя запись для каждого)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Оптимизированный запрос с использованием оконной функции
            cursor = await db.execute("""
                WITH latest_status AS (
                    SELECT bs.user_id, bs.status,
                           ROW_NUMBER() OVER (PARTITION BY bs.user_id ORDER BY bs.id DESC) as rn
                    FROM broadcast_status bs
                    WHERE bs.broadcast_id = ?
                )
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'sent' THEN 1 ELSE 0 END) as sent,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending
                FROM latest_status
                WHERE rn = 1
            """, (broadcast_id,))
            row = await cursor.fetchone()
            return dict(row) if row else {'total': 0, 'sent': 0, 'failed': 0, 'pending': 0}

    async def get_broadcast_users_status(self, broadcast_id: int, limit: int = None, offset: int = 0) -> List[Dict]:
        """Получить статусы всех пользователей для рассылки (только последняя запись для каждого пользователя)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Оптимизированный запрос с использованием оконной функции ROW_NUMBER
            # Это намного быстрее, чем подзапрос для каждой строки
            query = """
                WITH latest_status AS (
                    SELECT bs.*, us.username, us.first_name, us.last_name,
                           ROW_NUMBER() OVER (PARTITION BY bs.user_id ORDER BY bs.id DESC) as rn
                FROM broadcast_status bs
                LEFT JOIN users_stats us ON bs.user_id = us.user_id
                WHERE bs.broadcast_id = ?
                )
                SELECT id, broadcast_id, user_id, status, sent_at, error_message, 
                       username, first_name, last_name
                FROM latest_status
                WHERE rn = 1
                ORDER BY status, sent_at DESC
            """
            params = [broadcast_id]
            if limit:
                query += " LIMIT ? OFFSET ?"
                params.extend([limit, offset])
            cursor = await db.execute(query, tuple(params))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_broadcast_users_status_count(self, broadcast_id: int) -> int:
        """Получить общее количество уникальных пользователей в рассылке"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT COUNT(DISTINCT user_id) as count
                FROM broadcast_status
                WHERE broadcast_id = ?
            """, (broadcast_id,))
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def get_broadcast_pending_users(self, broadcast_id: int) -> List[Dict]:
        """Получить список пользователей с pending статусом для рассылки"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Оптимизированный запрос с использованием оконной функции
            cursor = await db.execute("""
                WITH latest_status AS (
                    SELECT bs.user_id, bs.status, us.username, us.first_name, us.last_name,
                           ROW_NUMBER() OVER (PARTITION BY bs.user_id ORDER BY bs.id DESC) as rn
                FROM broadcast_status bs
                LEFT JOIN users_stats us ON bs.user_id = us.user_id
                WHERE bs.broadcast_id = ?
                )
                SELECT DISTINCT user_id, username, first_name, last_name
                FROM latest_status
                WHERE rn = 1 AND status = 'pending'
            """, (broadcast_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def delete_broadcast(self, broadcast_id: int) -> bool:
        """Удалить рассылку"""
        async with aiosqlite.connect(self.db_path) as db:
            # Сначала удаляем статусы
            await db.execute("DELETE FROM broadcast_status WHERE broadcast_id = ?", (broadcast_id,))
            # Затем удаляем рассылку
            cursor = await db.execute("DELETE FROM broadcasts WHERE id = ?", (broadcast_id,))
            await db.commit()
            return cursor.rowcount > 0

    # Методы для работы с крафтами
    async def add_craft(self, craft_data: Dict) -> bool:
        """Добавить крафт в базу данных"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute("""
                    INSERT OR REPLACE INTO crafts (
                        internal_id, item_name, item_description, crafting_cost,
                        crafting_exp, crafting_time_sec, crafting_chance_percent,
                        components, item_category, item_class_id, visibility
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    craft_data.get('internal_id'),
                    craft_data.get('item_name'),
                    craft_data.get('item_description'),
                    craft_data.get('crafting_cost', 0),
                    craft_data.get('crafting_exp', 0),
                    craft_data.get('crafting_time_sec', 0),
                    craft_data.get('crafting_chance_percent', 0),
                    json.dumps(craft_data.get('components', []), ensure_ascii=False),
                    craft_data.get('item_category', 0),
                    craft_data.get('item_class_id', 0),
                    craft_data.get('visibility', 1)
                ))
                await db.commit()
                return True
            except Exception as e:
                print(f"Ошибка при добавлении крафта {craft_data.get('internal_id')}: {e}")
                return False

    async def search_crafts(self, query: str, limit: int = 10) -> List[Dict]:
        """Поиск крафтов по названию"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            query_normalized = query.strip()
            query_lower = query_normalized.lower()
            
            cursor = await db.execute("""
                SELECT internal_id, item_name, item_description, crafting_cost,
                       crafting_exp, crafting_time_sec, crafting_chance_percent,
                       components, item_category, item_class_id
                FROM crafts
                WHERE visibility = 1
                  AND (item_name LIKE ? OR item_name LIKE ? OR item_name LIKE ?)
                ORDER BY 
                    CASE 
                        WHEN item_name = ? THEN 1
                        WHEN item_name LIKE ? THEN 2
                        WHEN item_name LIKE ? THEN 3
                        ELSE 4
                    END,
                    item_name
                LIMIT ?
            """, (
                f"%{query_normalized}%",
                f"%{query_lower}%",
                f"{query_normalized}%",
                query_normalized,
                f"{query_normalized}%",
                f"%{query_normalized}%",
                limit
            ))
            
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                craft = dict(row)
                # Парсим JSON компонентов
                if craft.get('components'):
                    try:
                        craft['components'] = json.loads(craft['components'])
                    except:
                        craft['components'] = []
                result.append(craft)
            return result

    async def get_craft_by_id(self, internal_id: int) -> Optional[Dict]:
        """Получить крафт по internal_id"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT internal_id, item_name, item_description, crafting_cost,
                       crafting_exp, crafting_time_sec, crafting_chance_percent,
                       components, item_category, item_class_id
                FROM crafts
                WHERE internal_id = ?
            """, (internal_id,))
            row = await cursor.fetchone()
            if row:
                craft = dict(row)
                # Парсим JSON компонентов
                if craft.get('components'):
                    try:
                        craft['components'] = json.loads(craft['components'])
                    except:
                        craft['components'] = []
                return craft
            return None

    async def get_all_crafts(self) -> List[Dict]:
        """Получить все крафты"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT internal_id, item_name, item_description, crafting_cost,
                       crafting_exp, crafting_time_sec, crafting_chance_percent,
                       components, item_category, item_class_id
                FROM crafts
                WHERE visibility = 1
                ORDER BY item_name
            """)
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                craft = dict(row)
                # Парсим JSON компонентов
                if craft.get('components'):
                    try:
                        craft['components'] = json.loads(craft['components'])
                    except:
                        craft['components'] = []
                result.append(craft)
            return result

    # Методы для статистики онлайна серверов
    async def save_server_online_stats(self, servers_data: List[Dict], total_online: int):
        """Сохранить статистику онлайна серверов"""
        # Используем московское время
        moscow_timestamp = moscow_strftime(moscow_now())
        async with aiosqlite.connect(self.db_path) as db:
            for server in servers_data:
                await db.execute("""
                    INSERT INTO server_online_stats 
                    (server_id, server_name, online, max_online, total_online, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    server.get('id', 0),
                    server.get('name', 'N/A'),
                    server.get('online', 0),
                    server.get('max_online', 0),
                    total_online,
                    moscow_timestamp
                ))
            await db.commit()

    async def get_server_online_stats(self, hours: int = 24, server_id: Optional[int] = None) -> List[Dict]:
        """Получить статистику онлайна за последние N часов"""
        # Вычисляем границу времени в московском часовом поясе
        moscow_now_dt = moscow_now()
        moscow_boundary = moscow_now_dt - timedelta(hours=hours)
        moscow_boundary_str = moscow_strftime(moscow_boundary)
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if server_id:
                cursor = await db.execute("""
                    SELECT server_id, server_name, online, max_online, total_online, timestamp
                    FROM server_online_stats
                    WHERE server_id = ?
                      AND timestamp >= ?
                    ORDER BY timestamp ASC
                """, (server_id, moscow_boundary_str))
            else:
                cursor = await db.execute("""
                    SELECT server_id, server_name, online, max_online, total_online, timestamp
                    FROM server_online_stats
                    WHERE timestamp >= ?
                    ORDER BY timestamp ASC
                """, (moscow_boundary_str,))
            
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_server_online_stats_by_period(self, period: str = 'day') -> List[Dict]:
        """Получить статистику онлайна за период (day, week, month)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            period_map = {
                'day': "1 day",
                'week': "7 days",
                'month': "30 days"
            }
            
            period_str = period_map.get(period, "1 day")
            
            cursor = await db.execute("""
                SELECT 
                    server_id,
                    server_name,
                    AVG(online) as avg_online,
                    MAX(online) as max_online_value,
                    MIN(online) as min_online,
                    AVG(total_online) as avg_total_online,
                    MAX(total_online) as max_total_online,
                    MIN(total_online) as min_total_online,
                    COUNT(*) as data_points
                FROM server_online_stats
                WHERE timestamp >= datetime('now', '-' || ?)
                GROUP BY server_id, server_name
                ORDER BY server_id ASC
            """, (period_str,))
            
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_total_online_history(self, hours: int = 24) -> List[Dict]:
        """Получить историю общего онлайна за период"""
        # Вычисляем границу времени в московском часовом поясе
        moscow_now_dt = moscow_now()
        moscow_boundary = moscow_now_dt - timedelta(hours=hours)
        moscow_boundary_str = moscow_strftime(moscow_boundary)
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    timestamp,
                    MAX(total_online) as total_online,
                    COUNT(*) as server_count
                FROM server_online_stats
                WHERE timestamp >= ?
                GROUP BY timestamp
                ORDER BY timestamp ASC
            """, (moscow_boundary_str,))
            
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_last_update_time(self) -> Optional[str]:
        """Получить время последнего обновления статистики онлайна"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT MAX(timestamp) as last_update
                FROM server_online_stats
            """)
            row = await cursor.fetchone()
            if row and row[0]:
                return row[0]
            return None

    async def get_latest_total_online(self) -> Optional[int]:
        """Получить последний общий онлайн из БД"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT total_online
                FROM server_online_stats
                WHERE timestamp = (SELECT MAX(timestamp) FROM server_online_stats)
                LIMIT 1
            """)
            row = await cursor.fetchone()
            if row and row[0] is not None:
                return row[0]
            return None

    async def clear_server_online_stats(self) -> bool:
        """Очистить все данные статистики онлайна серверов"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                cursor = await db.execute("DELETE FROM server_online_stats")
                await db.commit()
                logger.info(f"Очищено записей статистики онлайна: {cursor.rowcount}")
                return True
            except Exception as e:
                logger.error(f"Ошибка при очистке статистики онлайна: {e}", exc_info=True)
                return False

    # Методы для BLACK PASS
    async def add_black_pass_season(self, season_data: Dict) -> bool:
        """Добавить сезон BLACK PASS"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT OR REPLACE INTO black_pass_seasons 
                    (season_number, season_name, season_color, season_days,
                     daily_tasks_premium_amount, daily_tasks_amount, daily_tasks_reward,
                     weekly_tasks_premium_amount, weekly_tasks_amount, weekly_tasks_reward,
                     level_exp, level_price)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    season_data.get('seasonNumber'),
                    season_data.get('season_name', ''),
                    season_data.get('season_color', ''),
                    season_data.get('season_days', 0),
                    season_data.get('dailyTasksPremiumAmount', 0),
                    season_data.get('dailyTasksAmount', 0),
                    season_data.get('dailyTasksReward', 0),
                    season_data.get('weeklyTasksPremiumAmount', 0) or season_data.get('weaklyTasksPremiumAmount', 0),
                    season_data.get('weeklyTasksAmount', 0) or season_data.get('weaklyTasksAmount', 0),
                    season_data.get('weeklyTasksReward', 0) or season_data.get('weaklyTasksReward', 0),
                    season_data.get('levelExp', 0),
                    season_data.get('levelPrice', 0)
                ))
                await db.commit()
                return True
        except Exception as e:
            print(f"Ошибка при добавлении сезона: {e}")
            return False

    async def add_black_pass_deluxe_reward(self, reward_data: Dict, season_number: int) -> bool:
        """Добавить делюкс награду"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT OR REPLACE INTO black_pass_deluxe_rewards
                    (id, name, name_store, type_id, award_id, count, subcount, render_id, season_number)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    reward_data.get('id'),
                    reward_data.get('name', ''),
                    reward_data.get('nameStore'),
                    reward_data.get('typeId', 0),
                    reward_data.get('awardId', 0),
                    reward_data.get('count', 0),
                    reward_data.get('subcount', 0),
                    reward_data.get('renderId'),
                    season_number
                ))
                await db.commit()
                return True
        except Exception as e:
            print(f"Ошибка при добавлении делюкс награды: {e}")
            return False

    async def add_black_pass_premium_level(self, level_data: Dict, season_number: int) -> bool:
        """Добавить премиум уровень"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT OR REPLACE INTO black_pass_premium_levels
                    (id, level_number, name, description, rarity, type_id, award_id, 
                     count, type_reward, render_id, image_path, season_number)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    level_data.get('id'),
                    level_data.get('id'),  # level_number = id
                    level_data.get('name', ''),
                    level_data.get('description', ''),
                    level_data.get('rarity', 0),
                    level_data.get('typeId', 0),
                    level_data.get('awardId', 0),
                    level_data.get('count', 0),
                    level_data.get('typeReward', 0),
                    level_data.get('renderId'),
                    level_data.get('imagePath'),
                    season_number
                ))
                await db.commit()
                return True
        except Exception as e:
            print(f"Ошибка при добавлении премиум уровня: {e}")
            return False

    async def add_black_pass_standard_level(self, level_data: Dict, season_number: int) -> bool:
        """Добавить стандартный уровень"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT OR REPLACE INTO black_pass_standard_levels
                    (id, level_number, name, description, rarity, type_id, award_id,
                     count, type_reward, render_id, image_path, season_number)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    level_data.get('id'),
                    level_data.get('id'),  # level_number = id
                    level_data.get('name', ''),
                    level_data.get('description', ''),
                    level_data.get('rarity', 0),
                    level_data.get('typeId', 0),
                    level_data.get('awardId', 0),
                    level_data.get('count', 0),
                    level_data.get('typeReward', 0),
                    level_data.get('renderId'),
                    level_data.get('imagePath'),
                    season_number
                ))
                await db.commit()
                return True
        except Exception as e:
            print(f"Ошибка при добавлении стандартного уровня: {e}")
            return False

    async def add_black_pass_task(self, task_data: Dict, season_number: int) -> bool:
        """Добавить задачу"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT OR REPLACE INTO black_pass_tasks
                    (id, type_id, type_name, description, requirement_description,
                     count, award, route_id, level, type_btn, conditions, season_number)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    task_data.get('id'),
                    task_data.get('typeId', 0),
                    task_data.get('typeName', ''),
                    task_data.get('description', ''),
                    task_data.get('requirementDescription', ''),
                    task_data.get('count', 0),
                    task_data.get('award', 0),
                    task_data.get('routeId'),
                    task_data.get('level', 0),
                    task_data.get('typeBtn', 0),
                    task_data.get('conditions'),
                    season_number
                ))
                await db.commit()
                return True
        except Exception as e:
            print(f"Ошибка при добавлении задачи: {e}")
            return False

    async def get_current_black_pass_season(self) -> Optional[Dict]:
        """Получить текущий сезон BLACK PASS"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM black_pass_seasons
                ORDER BY season_number DESC
                LIMIT 1
            """)
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

    async def get_black_pass_deluxe_rewards(self, season_number: Optional[int] = None) -> List[Dict]:
        """Получить делюкс награды"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if season_number:
                cursor = await db.execute("""
                    SELECT * FROM black_pass_deluxe_rewards
                    WHERE season_number = ?
                    ORDER BY id
                """, (season_number,))
            else:
                cursor = await db.execute("""
                    SELECT * FROM black_pass_deluxe_rewards
                    ORDER BY season_number DESC, id
                """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_black_pass_premium_levels(self, season_number: Optional[int] = None) -> List[Dict]:
        """Получить премиум уровни"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if season_number:
                cursor = await db.execute("""
                    SELECT * FROM black_pass_premium_levels
                    WHERE season_number = ?
                    ORDER BY level_number
                """, (season_number,))
            else:
                cursor = await db.execute("""
                    SELECT * FROM black_pass_premium_levels
                    ORDER BY season_number DESC, level_number
                """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_black_pass_standard_levels(self, season_number: Optional[int] = None) -> List[Dict]:
        """Получить стандартные уровни"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if season_number:
                cursor = await db.execute("""
                    SELECT * FROM black_pass_standard_levels
                    WHERE season_number = ?
                    ORDER BY level_number
                """, (season_number,))
            else:
                cursor = await db.execute("""
                    SELECT * FROM black_pass_standard_levels
                    ORDER BY season_number DESC, level_number
                """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_black_pass_tasks(self, season_number: Optional[int] = None, task_type: Optional[int] = None) -> List[Dict]:
        """Получить задачи"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            query = "SELECT * FROM black_pass_tasks WHERE 1=1"
            params = []
            
            if season_number:
                query += " AND season_number = ?"
                params.append(season_number)
            
            if task_type:
                query += " AND type_id = ?"
                params.append(task_type)
            
            query += " ORDER BY type_id, id"
            
            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def search_black_pass_levels(self, query: str, level_type: str = "all", season_number: Optional[int] = None) -> List[Dict]:
        """Поиск уровней по названию"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            search_term = f"%{query}%"
            results = []
            
            if level_type in ["all", "premium"]:
                if season_number:
                    cursor = await db.execute("""
                        SELECT * FROM black_pass_premium_levels
                        WHERE (name LIKE ? OR description LIKE ?) AND season_number = ?
                        ORDER BY level_number
                    """, (search_term, search_term, season_number))
                else:
                    cursor = await db.execute("""
                        SELECT * FROM black_pass_premium_levels
                        WHERE name LIKE ? OR description LIKE ?
                        ORDER BY season_number DESC, level_number
                    """, (search_term, search_term))
                results.extend([dict(row) for row in await cursor.fetchall()])
            
            if level_type in ["all", "standard"]:
                if season_number:
                    cursor = await db.execute("""
                        SELECT * FROM black_pass_standard_levels
                        WHERE (name LIKE ? OR description LIKE ?) AND season_number = ?
                        ORDER BY level_number
                    """, (search_term, search_term, season_number))
                else:
                    cursor = await db.execute("""
                        SELECT * FROM black_pass_standard_levels
                        WHERE name LIKE ? OR description LIKE ?
                        ORDER BY season_number DESC, level_number
                    """, (search_term, search_term))
                results.extend([dict(row) for row in await cursor.fetchall()])
            
            return results

    # Методы для работы с обязательными каналами
    async def get_required_channels(self, active_only: bool = True) -> List[Dict]:
        """Получить список обязательных каналов"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if active_only:
                cursor = await db.execute("""
                    SELECT id, channel_id, channel_username, channel_title, display_order, is_active
                    FROM required_channels
                    WHERE is_active = 1
                    ORDER BY display_order ASC, id ASC
                """)
            else:
                cursor = await db.execute("""
                    SELECT id, channel_id, channel_username, channel_title, display_order, is_active
                    FROM required_channels
                    ORDER BY display_order ASC, id ASC
                """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def add_required_channel(self, channel_id: str, channel_username: str = None, 
                                   channel_title: str = None, display_order: int = 0) -> int:
        """Добавить обязательный канал"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO required_channels (channel_id, channel_username, channel_title, display_order)
                VALUES (?, ?, ?, ?)
            """, (channel_id, channel_username, channel_title, display_order))
            await db.commit()
            return cursor.lastrowid

    async def update_required_channel(self, channel_id: int, channel_username: str = None,
                                     channel_title: str = None, display_order: int = None,
                                     is_active: bool = None) -> bool:
        """Обновить информацию о канале"""
        async with aiosqlite.connect(self.db_path) as db:
            updates = []
            params = []
            
            if channel_username is not None:
                updates.append("channel_username = ?")
                params.append(channel_username)
            if channel_title is not None:
                updates.append("channel_title = ?")
                params.append(channel_title)
            if display_order is not None:
                updates.append("display_order = ?")
                params.append(display_order)
            if is_active is not None:
                updates.append("is_active = ?")
                params.append(is_active)
            
            if not updates:
                return False
            
            params.append(channel_id)
            query = f"UPDATE required_channels SET {', '.join(updates)} WHERE id = ?"
            await db.execute(query, params)
            await db.commit()
            return True

    async def delete_required_channel(self, channel_id: int) -> bool:
        """Удалить обязательный канал"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM required_channels WHERE id = ?", (channel_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def get_required_channel(self, channel_id: int) -> Optional[Dict]:
        """Получить информацию о канале по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT id, channel_id, channel_username, channel_title, display_order, is_active
                FROM required_channels
                WHERE id = ?
            """, (channel_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    # Методы для работы с кейсами
    async def get_all_cases(self, active_only: bool = True) -> List[Dict]:
        """Получить список всех кейсов"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if active_only:
                cursor = await db.execute("""
                    SELECT * FROM cases
                    WHERE is_active = 1
                    ORDER BY display_order ASC, id ASC
                """)
            else:
                cursor = await db.execute("""
                    SELECT * FROM cases
                    ORDER BY display_order ASC, id ASC
                """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_case(self, case_id: int) -> Optional[Dict]:
        """Получить информацию о кейсе по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM cases WHERE id = ?", (case_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def add_case(self, name: str, description: str = None, image_path: str = None,
                      display_order: int = 0, is_active: bool = True, 
                      is_stars_case: bool = False, stars_price: int = 0) -> int:
        """Добавить новый кейс"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO cases (name, description, image_path, display_order, is_active, is_stars_case, stars_price)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (name, description, image_path, display_order, 1 if is_active else 0, 
                  1 if is_stars_case else 0, stars_price))
            await db.commit()
            return cursor.lastrowid

    async def update_case(self, case_id: int, name: str = None, description: str = None,
                         image_path: str = None, display_order: int = None,
                         is_active: bool = None, is_stars_case: bool = None,
                         stars_price: int = None) -> bool:
        """Обновить информацию о кейсе"""
        async with aiosqlite.connect(self.db_path) as db:
            updates = []
            params = []
            
            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if description is not None:
                updates.append("description = ?")
                params.append(description)
            if image_path is not None:
                updates.append("image_path = ?")
                params.append(image_path)
            if display_order is not None:
                updates.append("display_order = ?")
                params.append(display_order)
            if is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if is_active else 0)
            if is_stars_case is not None:
                updates.append("is_stars_case = ?")
                params.append(1 if is_stars_case else 0)
            if stars_price is not None:
                updates.append("stars_price = ?")
                params.append(stars_price)
            
            if not updates:
                return False
            
            params.append(case_id)
            query = f"UPDATE cases SET {', '.join(updates)} WHERE id = ?"
            await db.execute(query, params)
            await db.commit()
            return True

    async def delete_case(self, case_id: int) -> bool:
        """Удалить кейс"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM cases WHERE id = ?", (case_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def get_case_prizes(self, case_id: int, active_only: bool = True) -> List[Dict]:
        """Получить список призов для кейса"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if active_only:
                cursor = await db.execute("""
                    SELECT * FROM case_prizes
                    WHERE case_id = ? AND is_active = 1
                    ORDER BY display_order ASC, id ASC
                """, (case_id,))
            else:
                cursor = await db.execute("""
                    SELECT * FROM case_prizes
                    WHERE case_id = ?
                    ORDER BY display_order ASC, id ASC
                """, (case_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_case_prize(self, prize_id: int) -> Optional[Dict]:
        """Получить информацию о призе по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM case_prizes WHERE id = ?", (prize_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def add_case_prize(self, case_id: int, prize_name: str, prize_description: str = None,
                            donate_amount: int = 0, drop_chance: float = 0.0,
                            display_order: int = 0, is_active: bool = True) -> int:
        """Добавить приз в кейс"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO case_prizes 
                (case_id, prize_name, prize_description, donate_amount, drop_chance, display_order, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (case_id, prize_name, prize_description, donate_amount, drop_chance,
                  display_order, 1 if is_active else 0))
            await db.commit()
            return cursor.lastrowid

    async def update_case_prize(self, prize_id: int, prize_name: str = None,
                               prize_description: str = None, donate_amount: int = None,
                               drop_chance: float = None, display_order: int = None,
                               is_active: bool = None) -> bool:
        """Обновить информацию о призе"""
        async with aiosqlite.connect(self.db_path) as db:
            updates = []
            params = []
            
            if prize_name is not None:
                updates.append("prize_name = ?")
                params.append(prize_name)
            if prize_description is not None:
                updates.append("prize_description = ?")
                params.append(prize_description)
            if donate_amount is not None:
                updates.append("donate_amount = ?")
                params.append(donate_amount)
            if drop_chance is not None:
                updates.append("drop_chance = ?")
                params.append(drop_chance)
            if display_order is not None:
                updates.append("display_order = ?")
                params.append(display_order)
            if is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if is_active else 0)
            
            if not updates:
                return False
            
            params.append(prize_id)
            query = f"UPDATE case_prizes SET {', '.join(updates)} WHERE id = ?"
            await db.execute(query, params)
            await db.commit()
            return True

    async def delete_case_prize(self, prize_id: int) -> bool:
        """Удалить приз из кейса"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM case_prizes WHERE id = ?", (prize_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def can_user_open_case(self, user_id: int, case_id: int) -> bool:
        """Проверить, может ли пользователь открыть кейс (24 часа с последнего открытия)"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем блокировку - если блокировки нет, разрешаем открытие
            cursor = await db.execute("""
                SELECT locked_until FROM case_open_locks
                WHERE user_id = ? AND case_id = ?
            """, (user_id, case_id))
            lock_row = await cursor.fetchone()
            
            # Если блокировки нет вообще - разрешаем открытие
            if not lock_row:
                return True
            
            # Если блокировка истекла - разрешаем открытие
            locked_until_str = lock_row[0]
            locked_until = datetime.fromisoformat(locked_until_str.replace('Z', '').replace('+00:00', ''))
            if locked_until.tzinfo is not None:
                locked_until = locked_until.replace(tzinfo=None)
            
            now = moscow_now().replace(tzinfo=None)
            if locked_until <= now:
                return True
            
            # Блокировка еще активна
            return False

    async def get_last_case_open_time(self, user_id: int, case_id: int) -> Optional[str]:
        """Получить время последнего открытия кейса пользователем"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT opened_at FROM user_case_opens
                WHERE user_id = ? AND case_id = ?
                ORDER BY opened_at DESC
                LIMIT 1
            """, (user_id, case_id))
            row = await cursor.fetchone()
            return row[0] if row else None
    
    async def get_next_case_open_time(self, user_id: int, case_id: int) -> Optional[datetime]:
        """Получить время следующего возможного открытия кейса"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем блокировку
            cursor = await db.execute("""
                SELECT locked_until FROM case_open_locks
                WHERE user_id = ? AND case_id = ?
            """, (user_id, case_id))
            lock_row = await cursor.fetchone()
            
            if lock_row:
                locked_until_str = lock_row[0]
                locked_until = datetime.fromisoformat(locked_until_str.replace('Z', '').replace('+00:00', ''))
                if locked_until.tzinfo is not None:
                    locked_until = locked_until.replace(tzinfo=None)
                
                # Если блокировка еще активна, возвращаем время её окончания
                now = moscow_now().replace(tzinfo=None)
                if locked_until > now:
                    return locked_until
            
            # Если блокировки нет или она истекла - кейс доступен
            return None

    async def get_case_opens_history(self, case_id: int, limit: int = 100) -> List[Dict]:
        """Получить историю открытий кейса с информацией о пользователях"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    uco.id,
                    uco.user_id,
                    uco.case_id,
                    uco.prize_id,
                    uco.opened_at,
                    cp.prize_name,
                    cp.donate_amount,
                    us.username,
                    us.first_name,
                    us.last_name
                FROM user_case_opens uco
                LEFT JOIN case_prizes cp ON uco.prize_id = cp.id
                LEFT JOIN users_stats us ON uco.user_id = us.user_id
                WHERE uco.case_id = ?
                ORDER BY uco.opened_at DESC
                LIMIT ?
            """, (case_id, limit))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_top_case_wins(self, limit: int = 5) -> List[Dict]:
        """Получить топ выигрышей по сумме доната"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    uco.id,
                    uco.user_id,
                    uco.case_id,
                    uco.prize_id,
                    uco.opened_at,
                    cp.prize_name,
                    cp.donate_amount,
                    c.name as case_name,
                    us.username,
                    us.first_name,
                    us.last_name
                FROM user_case_opens uco
                LEFT JOIN case_prizes cp ON uco.prize_id = cp.id
                LEFT JOIN cases c ON uco.case_id = c.id
                LEFT JOIN users_stats us ON uco.user_id = us.user_id
                WHERE cp.donate_amount > 0
                ORDER BY cp.donate_amount DESC, uco.opened_at DESC
                LIMIT ?
            """, (limit,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_recent_case_wins(self, limit: int = 10) -> List[Dict]:
        """Получить последние выигрыши"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    uco.id,
                    uco.user_id,
                    uco.case_id,
                    uco.prize_id,
                    uco.opened_at,
                    cp.prize_name,
                    cp.donate_amount,
                    c.name as case_name,
                    us.username,
                    us.first_name,
                    us.last_name
                FROM user_case_opens uco
                LEFT JOIN case_prizes cp ON uco.prize_id = cp.id
                LEFT JOIN cases c ON uco.case_id = c.id
                LEFT JOIN users_stats us ON uco.user_id = us.user_id
                ORDER BY uco.opened_at DESC
                LIMIT ?
            """, (limit,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def reset_today_case_opens(self, case_id: int = None) -> int:
        """Сбросить блокировки открытия кейсов (без удаления истории)"""
        async with aiosqlite.connect(self.db_path) as db:
            if case_id:
                # Удаляем ВСЕ блокировки для конкретного кейса (не только активные)
                cursor = await db.execute("""
                    DELETE FROM case_open_locks
                    WHERE case_id = ?
                """, (case_id,))
            else:
                # Удаляем все блокировки для всех кейсов
                cursor = await db.execute("""
                    DELETE FROM case_open_locks
                """)
            await db.commit()
            return cursor.rowcount

    async def open_case(self, user_id: int, case_id: int, prize_id: int) -> int:
        """Записать открытие кейса пользователем и установить блокировку на 24 часа"""
        async with aiosqlite.connect(self.db_path) as db:
            # Записываем открытие кейса
            cursor = await db.execute("""
                INSERT INTO user_case_opens (user_id, case_id, prize_id)
                VALUES (?, ?, ?)
            """, (user_id, case_id, prize_id))
            open_id = cursor.lastrowid
            
            # Устанавливаем блокировку на 24 часа
            locked_until = moscow_now() + timedelta(hours=24)
            await db.execute("""
                INSERT OR REPLACE INTO case_open_locks (user_id, case_id, locked_until)
                VALUES (?, ?, ?)
            """, (user_id, case_id, locked_until.strftime('%Y-%m-%d %H:%M:%S')))
            
            await db.commit()
            return open_id

    async def get_user_balance(self, user_id: int) -> int:
        """Получить баланс пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT balance FROM user_balance WHERE user_id = ?
            """, (user_id,))
            row = await cursor.fetchone()
            if row:
                return row[0]
            # Если пользователя нет в таблице, создаем запись с нулевым балансом
            await db.execute("""
                INSERT OR IGNORE INTO user_balance (user_id, balance)
                VALUES (?, 0)
            """, (user_id,))
            await db.commit()
            return 0

    async def add_to_user_balance(self, user_id: int, amount: int, source: str,
                                  description: str = None) -> bool:
        """Добавить средства на баланс пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            # Создаем запись баланса, если её нет
            await db.execute("""
                INSERT OR IGNORE INTO user_balance (user_id, balance)
                VALUES (?, 0)
            """, (user_id,))
            
            # Обновляем баланс
            await db.execute("""
                UPDATE user_balance 
                SET balance = balance + ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """, (amount, user_id))
            
            # Добавляем запись в историю
            await db.execute("""
                INSERT INTO balance_history (user_id, amount, source, description)
                VALUES (?, ?, ?, ?)
            """, (user_id, amount, source, description))
            
            await db.commit()
            return True

    async def get_balance_history(self, user_id: int, limit: int = 50) -> List[Dict]:
        """Получить историю баланса пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM balance_history
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            """, (user_id, limit))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_case_statistics(self, case_id: int, days: int = 7) -> Dict:
        """Получить статистику открытий кейса за указанное количество дней"""
        async with aiosqlite.connect(self.db_path) as db:
            # Статистика за день
            cursor = await db.execute("""
                SELECT COUNT(*) FROM user_case_opens
                WHERE case_id = ? AND DATE(opened_at) = DATE('now')
            """, (case_id,))
            today_opens = (await cursor.fetchone())[0]
            
            # Статистика за неделю
            cursor = await db.execute("""
                SELECT COUNT(*) FROM user_case_opens
                WHERE case_id = ? 
                AND opened_at >= datetime('now', '-' || ? || ' days')
            """, (case_id, days))
            period_opens = (await cursor.fetchone())[0]
            
            # Статистика по призам
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    cp.id,
                    cp.prize_name,
                    cp.donate_amount,
                    COUNT(uco.id) as drop_count
                FROM case_prizes cp
                LEFT JOIN user_case_opens uco ON cp.id = uco.prize_id
                WHERE cp.case_id = ?
                AND (uco.opened_at >= datetime('now', '-' || ? || ' days') OR uco.id IS NULL)
                GROUP BY cp.id, cp.prize_name, cp.donate_amount
                ORDER BY drop_count DESC
            """, (case_id, days))
            prize_stats = [dict(row) for row in await cursor.fetchall()]
            
            return {
                'today_opens': today_opens,
                'period_opens': period_opens,
                'prize_stats': prize_stats
            }
    
    async def get_stars_case_revenue(self, case_id: int) -> Dict:
        """Получить статистику заработка от Stars кейса
        
        Returns:
            Dict с ключами:
            - total_stars: общее количество полученных звезд
            - total_usd: общее количество долларов
            - total_rub: общее количество рублей
            - total_payouts_donate: общее количество выплаченных донатов
            - total_payouts_rub: общее количество выплаченных рублей
            - net_revenue_rub: чистая прибыль в рублях
        """
        # Получаем информацию о кейсе
        case = await self.get_case(case_id)
        if not case or not case.get('is_stars_case'):
            return {
                'total_stars': 0,
                'total_usd': 0.0,
                'total_rub': 0.0,
                'total_payouts_donate': 0,
                'total_payouts_rub': 0.0,
                'net_revenue_rub': 0.0
            }
        
        stars_price = case.get('stars_price', 0)
        if stars_price <= 0:
            return {
                'total_stars': 0,
                'total_usd': 0.0,
                'total_rub': 0.0,
                'total_payouts_donate': 0,
                'total_payouts_rub': 0.0,
                'net_revenue_rub': 0.0
            }
        
        async with aiosqlite.connect(self.db_path) as db:
            # Подсчитываем количество открытий Stars кейса
            cursor = await db.execute("""
                SELECT COUNT(*) FROM user_case_opens
                WHERE case_id = ?
            """, (case_id,))
            total_opens = (await cursor.fetchone())[0]
            
            # Общее количество полученных звезд
            total_stars = total_opens * stars_price
            
            # Конвертация в доллары: 737 звезд = 9.58 доллара
            # 1 звезда = 9.58 / 737 = 0.013 доллара
            stars_to_usd_rate = 9.58 / 737
            total_usd = total_stars * stars_to_usd_rate
            
            # Конвертация в рубли (примерно 1 доллар = 80 рублей)
            # Можно использовать текущий курс, но для простоты используем фиксированный
            usd_to_rub_rate = 80.0
            total_rub = total_usd * usd_to_rub_rate
            
            # Подсчитываем выплаты пользователям из balance_history
            # Связываем через user_case_opens - находим все открытия Stars кейса
            # и соответствующие выплаты по user_id и времени (в пределах 5 минут от открытия)
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT SUM(bh.amount) as total_payouts
                FROM balance_history bh
                INNER JOIN user_case_opens uco ON bh.user_id = uco.user_id
                WHERE uco.case_id = ?
                AND bh.source = 'case_prize_stars'
                AND ABS((julianday(bh.created_at) - julianday(uco.opened_at)) * 24 * 60) <= 5
            """, (case_id,))
            row = await cursor.fetchone()
            total_payouts_donate = row['total_payouts'] if row and row['total_payouts'] else 0
            
            # Конвертация выплат в рубли: 1 рубль = 2 доната
            # Значит 1 донат = 0.5 рубля
            donate_to_rub_rate = 0.5
            total_payouts_rub = total_payouts_donate * donate_to_rub_rate
            
            # Чистая прибыль
            net_revenue_rub = total_rub - total_payouts_rub
            
            return {
                'total_stars': total_stars,
                'total_usd': round(total_usd, 2),
                'total_rub': round(total_rub, 2),
                'total_payouts_donate': total_payouts_donate,
                'total_payouts_rub': round(total_payouts_rub, 2),
                'net_revenue_rub': round(net_revenue_rub, 2)
            }

    async def select_random_prize(self, case_id: int) -> Optional[Dict]:
        """Выбрать случайный приз из кейса на основе шансов"""
        import random
        
        prizes = await self.get_case_prizes(case_id, active_only=True)
        if not prizes:
            return None
        
        # Проверяем, что сумма шансов не превышает 100%
        total_chance = sum(prize['drop_chance'] for prize in prizes)
        if total_chance > 100.0:
            logger.warning(f"Сумма шансов для кейса {case_id} превышает 100%: {total_chance}%")
        
        # Нормализуем шансы, если сумма не равна 100%
        if total_chance == 0:
            # Если все шансы равны 0, распределяем равномерно
            chance_per_prize = 100.0 / len(prizes)
            for prize in prizes:
                prize['normalized_chance'] = chance_per_prize
        else:
            # Нормализуем относительно суммы
            for prize in prizes:
                prize['normalized_chance'] = (prize['drop_chance'] / total_chance) * 100.0
        
        # Выбираем случайный приз на основе шансов
        rand = random.uniform(0, 100)
        cumulative = 0
        
        for prize in prizes:
            cumulative += prize['normalized_chance']
            if rand <= cumulative:
                return prize
        
        # Если что-то пошло не так, возвращаем последний приз
        return prizes[-1]

    # Методы для работы с пользователями
    async def get_all_users(self, search: str = None, min_balance: int = None, 
                           max_balance: int = None, limit: int = 100, offset: int = 0) -> List[Dict]:
        """Получить список пользователей с фильтрацией"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            query = """
                SELECT DISTINCT
                    us.user_id,
                    us.username,
                    us.first_name,
                    us.last_name,
                    COALESCE(ub.balance, 0) as balance,
                    MAX(COALESCE(ua.timestamp, us.last_seen)) as last_activity
                FROM users_stats us
                LEFT JOIN user_balance ub ON us.user_id = ub.user_id
                LEFT JOIN user_activity ua ON us.user_id = ua.user_id
                WHERE 1=1
            """
            params = []
            
            if search:
                query += " AND (us.username LIKE ? OR us.first_name LIKE ? OR us.last_name LIKE ? OR CAST(us.user_id AS TEXT) LIKE ?)"
                search_term = f"%{search}%"
                params.extend([search_term, search_term, search_term, search_term])
            
            query += " GROUP BY us.user_id, us.username, us.first_name, us.last_name, ub.balance"
            
            if min_balance is not None:
                query += " HAVING COALESCE(ub.balance, 0) >= ?"
                params.append(min_balance)
            
            if max_balance is not None:
                if min_balance is not None:
                    query += " AND COALESCE(ub.balance, 0) <= ?"
                else:
                    query += " HAVING COALESCE(ub.balance, 0) <= ?"
                params.append(max_balance)
            
            query += " ORDER BY ub.balance DESC, us.user_id DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_user_count(self, search: str = None, min_balance: int = None,
                            max_balance: int = None) -> int:
        """Получить количество пользователей с фильтрацией"""
        async with aiosqlite.connect(self.db_path) as db:
            # Используем подзапрос для правильного подсчета с фильтрами по балансу
            query = """
                SELECT COUNT(DISTINCT us.user_id)
                FROM users_stats us
                LEFT JOIN user_balance ub ON us.user_id = ub.user_id
                WHERE 1=1
            """
            params = []
            
            if search:
                query += " AND (us.username LIKE ? OR us.first_name LIKE ? OR us.last_name LIKE ? OR CAST(us.user_id AS TEXT) LIKE ?)"
                search_term = f"%{search}%"
                params.extend([search_term, search_term, search_term, search_term])
            
            # Если есть фильтры по балансу, используем подзапрос
            if min_balance is not None or max_balance is not None:
                query = """
                    SELECT COUNT(*)
                    FROM (
                        SELECT DISTINCT us.user_id
                        FROM users_stats us
                        LEFT JOIN user_balance ub ON us.user_id = ub.user_id
                        LEFT JOIN user_activity ua ON us.user_id = ua.user_id
                        WHERE 1=1
                """
                if search:
                    query += " AND (us.username LIKE ? OR us.first_name LIKE ? OR us.last_name LIKE ? OR CAST(us.user_id AS TEXT) LIKE ?)"
                    search_term = f"%{search}%"
                    params = [search_term, search_term, search_term, search_term]
                else:
                    params = []
                
                query += " GROUP BY us.user_id, ub.balance"
                query += " HAVING 1=1"
                
                if min_balance is not None:
                    query += " AND COALESCE(ub.balance, 0) >= ?"
                    params.append(min_balance)
                if max_balance is not None:
                    query += " AND COALESCE(ub.balance, 0) <= ?"
                    params.append(max_balance)
                
                query += ")"
            
            cursor = await db.execute(query, params)
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def get_user_profile(self, user_id: int) -> Optional[Dict]:
        """Получить профиль пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Получаем основную информацию
            cursor = await db.execute("""
                SELECT 
                    user_id,
                    username,
                    first_name,
                    last_name,
                    last_seen as last_activity
                FROM users_stats
                WHERE user_id = ?
            """, (user_id,))
            user_row = await cursor.fetchone()
            
            if not user_row:
                return None
            
            user_data = dict(user_row)
            
            # Получаем баланс
            balance = await self.get_user_balance(user_id)
            user_data['balance'] = balance
            
            # Получаем историю открытий кейсов
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    uco.id,
                    uco.case_id,
                    uco.prize_id,
                    uco.opened_at,
                    c.name as case_name,
                    cp.prize_name,
                    cp.donate_amount
                FROM user_case_opens uco
                LEFT JOIN cases c ON uco.case_id = c.id
                LEFT JOIN case_prizes cp ON uco.prize_id = cp.id
                WHERE uco.user_id = ?
                ORDER BY uco.opened_at DESC
            """, (user_id,))
            case_opens = [dict(row) for row in await cursor.fetchall()]
            user_data['case_opens'] = case_opens
            
            # Получаем историю баланса
            balance_history = await self.get_balance_history(user_id, limit=100)
            user_data['balance_history'] = balance_history
            
            # Статистика по кейсам
            cursor = await db.execute("""
                SELECT 
                    c.id as case_id,
                    c.name as case_name,
                    COUNT(uco.id) as opens_count,
                    SUM(cp.donate_amount) as total_donated
                FROM user_case_opens uco
                LEFT JOIN cases c ON uco.case_id = c.id
                LEFT JOIN case_prizes cp ON uco.prize_id = cp.id
                WHERE uco.user_id = ?
                GROUP BY c.id, c.name
                ORDER BY opens_count DESC
            """, (user_id,))
            case_stats = [dict(row) for row in await cursor.fetchall()]
            user_data['case_stats'] = case_stats
            
            return user_data

    # Методы для работы с заявками на вывод
    async def create_withdrawal_request(self, user_id: int, amount: int, 
                                        game_nickname: str, server_name: str) -> int:
        """Создать заявку на вывод доната (баланс списывается сразу)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Создаем запись баланса, если её нет
            await db.execute("""
                INSERT OR IGNORE INTO user_balance (user_id, balance)
                VALUES (?, 0)
            """, (user_id,))
            
            # Проверяем текущий баланс перед списанием
            cursor = await db.execute("""
                SELECT balance FROM user_balance WHERE user_id = ?
            """, (user_id,))
            balance_row = await cursor.fetchone()
            current_balance = balance_row[0] if balance_row else 0
            
            # Проверяем, достаточно ли средств
            if current_balance < amount:
                raise ValueError(f"Недостаточно средств на балансе. Текущий баланс: {current_balance}, требуется: {amount}")
            
            # Списываем баланс сразу при создании заявки
            cursor = await db.execute("""
                UPDATE user_balance 
                SET balance = balance - ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ? AND balance >= ?
            """, (amount, user_id, amount))
            
            # Проверяем, что списание прошло успешно
            if cursor.rowcount == 0:
                raise ValueError(f"Не удалось списать баланс. Возможно, недостаточно средств.")
            
            # Добавляем запись в историю
            await db.execute("""
                INSERT INTO balance_history (user_id, amount, source, description)
                VALUES (?, ?, ?, ?)
            """, (
                user_id,
                -amount,
                "withdrawal_request",
                f"Заявка на вывод: {game_nickname} ({server_name})"
            ))
            
            # Создаем заявку
            cursor = await db.execute("""
                INSERT INTO withdrawal_requests (user_id, amount, game_nickname, server_name)
                VALUES (?, ?, ?, ?)
            """, (user_id, amount, game_nickname, server_name))
            await db.commit()
            return cursor.lastrowid

    async def get_withdrawal_request(self, request_id: int) -> Optional[Dict]:
        """Получить заявку на вывод"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT wr.*, 
                       us.username, us.first_name, us.last_name
                FROM withdrawal_requests wr
                LEFT JOIN users_stats us ON wr.user_id = us.user_id
                WHERE wr.id = ?
            """, (request_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_all_withdrawal_requests(self, status: str = None) -> List[Dict]:
        """Получить все заявки на вывод"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if status:
                cursor = await db.execute("""
                    SELECT wr.*, 
                           us.username, us.first_name, us.last_name
                    FROM withdrawal_requests wr
                    LEFT JOIN users_stats us ON wr.user_id = us.user_id
                    WHERE wr.status = ?
                    ORDER BY wr.created_at DESC
                """, (status,))
            else:
                cursor = await db.execute("""
                    SELECT wr.*, 
                           us.username, us.first_name, us.last_name
                    FROM withdrawal_requests wr
                    LEFT JOIN users_stats us ON wr.user_id = us.user_id
                    ORDER BY wr.created_at DESC
                """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def complete_withdrawal_request(self, request_id: int, completed_by_user_id: int) -> bool:
        """Отметить заявку на вывод как выполненную (баланс уже списан при создании)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Получаем информацию о заявке в той же транзакции
            cursor = await db.execute("""
                SELECT * FROM withdrawal_requests WHERE id = ?
            """, (request_id,))
            request_row = await cursor.fetchone()
            if not request_row:
                return False
            
            request = dict(request_row)
            
            # Проверяем, что заявка еще в статусе pending
            if request['status'] != 'pending':
                return False
            
            # Обновляем статус заявки (баланс уже списан при создании заявки)
            # Используем WHERE с проверкой статуса для защиты от повторного подтверждения
            cursor = await db.execute("""
                UPDATE withdrawal_requests
                SET status = 'completed',
                    completed_at = datetime('now'),
                    completed_by_user_id = ?
                WHERE id = ? AND status = 'pending'
            """, (completed_by_user_id, request_id))
            
            if cursor.rowcount == 0:
                return False
            
            # Обновляем запись в истории баланса для ЭТОЙ конкретной заявки
            # Используем более точный поиск по времени создания заявки
            await db.execute("""
                UPDATE balance_history
                SET description = ?, source = ?
                WHERE id = (
                    SELECT bh.id FROM balance_history bh
                    WHERE bh.user_id = ? 
                      AND bh.amount = ? 
                      AND bh.source = 'withdrawal_request'
                      AND bh.created_at >= (
                          SELECT datetime(created_at, '-1 minute') 
                          FROM withdrawal_requests 
                          WHERE id = ?
                      )
                      AND bh.created_at <= (
                          SELECT datetime(created_at, '+1 minute') 
                          FROM withdrawal_requests 
                          WHERE id = ?
                      )
                    ORDER BY bh.created_at DESC LIMIT 1
                )
            """, (
                f"Вывод доната выполнен: {request['game_nickname']} ({request['server_name']})",
                "withdrawal",
                request['user_id'],
                -request['amount'],
                request_id,
                request_id
            ))
            
            await db.commit()
            return True
    
    async def reject_withdrawal_request(self, request_id: int, rejected_by_user_id: int, 
                                       rejection_reason: str) -> bool:
        """Отклонить заявку на вывод (баланс остается списанным)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Получаем информацию о заявке
            cursor = await db.execute("""
                SELECT * FROM withdrawal_requests WHERE id = ?
            """, (request_id,))
            request_row = await cursor.fetchone()
            if not request_row:
                return False
            
            request = dict(request_row)
            
            # Проверяем, что заявка еще в статусе pending
            if request['status'] != 'pending':
                return False
            
            # Обновляем статус заявки на rejected
            # Используем WHERE с проверкой статуса для защиты от повторного отклонения
            cursor = await db.execute("""
                UPDATE withdrawal_requests
                SET status = 'rejected',
                    completed_at = datetime('now'),
                    completed_by_user_id = ?,
                    rejection_reason = ?
                WHERE id = ? AND status = 'pending'
            """, (rejected_by_user_id, rejection_reason, request_id))
            
            if cursor.rowcount == 0:
                return False
            
            # Обновляем запись в истории баланса для ЭТОЙ конкретной заявки
            # Используем более точный поиск по времени создания заявки
            await db.execute("""
                UPDATE balance_history
                SET description = ?, source = ?
                WHERE id = (
                    SELECT bh.id FROM balance_history bh
                    WHERE bh.user_id = ? 
                      AND bh.amount = ? 
                      AND bh.source = 'withdrawal_request'
                      AND bh.created_at >= (
                          SELECT datetime(created_at, '-1 minute') 
                          FROM withdrawal_requests 
                          WHERE id = ?
                      )
                      AND bh.created_at <= (
                          SELECT datetime(created_at, '+1 minute') 
                          FROM withdrawal_requests 
                          WHERE id = ?
                      )
                    ORDER BY bh.created_at DESC LIMIT 1
                )
            """, (
                f"Заявка на вывод отклонена: {request['game_nickname']} ({request['server_name']})",
                "withdrawal_rejected",
                request['user_id'],
                -request['amount'],
                request_id,
                request_id
            ))
            
            await db.commit()
            return True

    async def get_user_withdrawal_requests(self, user_id: int) -> List[Dict]:
        """Получить заявки на вывод конкретного пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM withdrawal_requests
                WHERE user_id = ?
                ORDER BY created_at DESC
            """, (user_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_withdrawal_settings(self) -> Dict:
        """Получить настройки вывода доната"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM withdrawal_settings WHERE id = 1
            """)
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return {"id": 1, "min_amount": 450}
    
    async def update_withdrawal_settings(self, min_amount: int) -> bool:
        """Обновить настройки вывода доната"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE withdrawal_settings 
                SET min_amount = ?
                WHERE id = 1
            """, (min_amount,))
            await db.commit()
            return True

    async def has_pending_withdrawal_request(self, user_id: int) -> bool:
        """Проверить, есть ли у пользователя активная (pending) заявка на вывод"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT COUNT(*) FROM withdrawal_requests
                WHERE user_id = ? AND status = 'pending'
            """, (user_id,))
            count = (await cursor.fetchone())[0]
            return count > 0

    # Методы для работы с промокодами BLACK RUSSIA (старая система - просто список)
    # Эти методы остаются без изменений для старой системы
    
    # Методы для работы с промокодами бота (новая система - активация с наградами)
    async def get_all_bot_promocodes(self, active_only: bool = False) -> List[Dict]:
        """Получить все промокоды бота"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if active_only:
                cursor = await db.execute("""
                    SELECT p.*, c.name as case_name
                    FROM bot_promocodes p
                    LEFT JOIN cases c ON p.case_id = c.id
                    WHERE p.is_active = 1
                    ORDER BY p.created_at DESC
                """)
            else:
                cursor = await db.execute("""
                    SELECT p.*, c.name as case_name
                    FROM bot_promocodes p
                    LEFT JOIN cases c ON p.case_id = c.id
                    ORDER BY p.created_at DESC
                """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_bot_promocode_by_code(self, code: str) -> Optional[Dict]:
        """Получить промокод бота по коду"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT p.*, c.name as case_name
                FROM bot_promocodes p
                LEFT JOIN cases c ON p.case_id = c.id
                WHERE p.code = ?
            """, (code,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def get_bot_promocode_by_id(self, promocode_id: int) -> Optional[Dict]:
        """Получить промокод бота по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT p.*, c.name as case_name
                FROM bot_promocodes p
                LEFT JOIN cases c ON p.case_id = c.id
                WHERE p.id = ?
            """, (promocode_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def add_bot_promocode(self, code: str, reward_type: str, reward_value: int,
                           case_id: Optional[int] = None, max_uses: int = 1) -> int:
        """Добавить промокод бота"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO bot_promocodes (code, reward_type, reward_value, case_id, max_uses)
                VALUES (?, ?, ?, ?, ?)
            """, (code, reward_type, reward_value, case_id, max_uses))
            await db.commit()
            return cursor.lastrowid

    async def update_bot_promocode(self, promocode_id: int, code: str, reward_type: str,
                              reward_value: int, case_id: Optional[int] = None,
                              max_uses: int = 1, is_active: bool = True) -> bool:
        """Обновить промокод бота"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE bot_promocodes
                SET code = ?, reward_type = ?, reward_value = ?, case_id = ?,
                    max_uses = ?, is_active = ?
                WHERE id = ?
            """, (code, reward_type, reward_value, case_id, max_uses,
                  1 if is_active else 0, promocode_id))
            await db.commit()
            return cursor.rowcount > 0

    async def delete_bot_promocode(self, promocode_id: int) -> bool:
        """Удалить промокод бота"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                DELETE FROM bot_promocodes WHERE id = ?
            """, (promocode_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def has_user_used_bot_promocode(self, user_id: int, promocode_id: int) -> bool:
        """Проверить, использовал ли пользователь промокод бота"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT COUNT(*) FROM bot_promocode_usage
                WHERE user_id = ? AND promocode_id = ?
            """, (user_id, promocode_id))
            count = (await cursor.fetchone())[0]
            return count > 0

    async def can_use_bot_promocode(self, promocode_id: int) -> bool:
        """Проверить, можно ли использовать промокод бота (не исчерпан ли лимит)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT current_uses, max_uses, is_active
                FROM bot_promocodes
                WHERE id = ?
            """, (promocode_id,))
            row = await cursor.fetchone()
            if not row:
                return False
            promocode = dict(row)
            return (promocode['is_active'] == 1 and
                   promocode['current_uses'] < promocode['max_uses'])

    async def use_bot_promocode(self, user_id: int, promocode_id: int) -> bool:
        """Использовать промокод бота (добавить запись об использовании и обновить счетчик)"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, можно ли использовать
            if not await self.can_use_bot_promocode(promocode_id):
                return False
            
            # Проверяем, использовал ли пользователь уже этот промокод
            if await self.has_user_used_bot_promocode(user_id, promocode_id):
                return False
            
            # Добавляем запись об использовании
            await db.execute("""
                INSERT INTO bot_promocode_usage (promocode_id, user_id)
                VALUES (?, ?)
            """, (promocode_id, user_id))
            
            # Обновляем счетчик использований
            await db.execute("""
                UPDATE bot_promocodes
                SET current_uses = current_uses + 1
                WHERE id = ?
            """, (promocode_id,))
            
            await db.commit()
            return True

    async def get_bot_promocode_statistics(self, promocode_id: int) -> Dict:
        """Получить статистику использования промокода бота"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # Получаем информацию о промокоде
            cursor = await db.execute("""
                SELECT * FROM bot_promocodes WHERE id = ?
            """, (promocode_id,))
            promocode_row = await cursor.fetchone()
            if not promocode_row:
                return {}
            
            promocode = dict(promocode_row)
            
            # Получаем список использований
            cursor = await db.execute("""
                SELECT pu.*, us.username, us.first_name, us.last_name
                FROM bot_promocode_usage pu
                LEFT JOIN users_stats us ON pu.user_id = us.user_id
                WHERE pu.promocode_id = ?
                ORDER BY pu.used_at DESC
            """, (promocode_id,))
            usage_rows = await cursor.fetchall()
            
            return {
                'promocode': promocode,
                'usage': [dict(row) for row in usage_rows]
            }

    # Методы для работы с бесплатными прокрутками кейсов
    async def add_free_case_spins(self, user_id: int, case_id: int, spins_count: int) -> bool:
        """Добавить бесплатные прокрутки кейса пользователю"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, есть ли уже запись
            cursor = await db.execute("""
                SELECT spins_count FROM user_free_case_spins
                WHERE user_id = ? AND case_id = ?
            """, (user_id, case_id))
            row = await cursor.fetchone()
            
            if row:
                # Обновляем существующую запись
                await db.execute("""
                    UPDATE user_free_case_spins
                    SET spins_count = spins_count + ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND case_id = ?
                """, (spins_count, user_id, case_id))
            else:
                # Создаем новую запись
                await db.execute("""
                    INSERT INTO user_free_case_spins (user_id, case_id, spins_count, updated_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                """, (user_id, case_id, spins_count))
            
            await db.commit()
            return True

    async def get_free_case_spins(self, user_id: int, case_id: int) -> int:
        """Получить количество бесплатных прокруток для кейса"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT spins_count FROM user_free_case_spins
                WHERE user_id = ? AND case_id = ?
            """, (user_id, case_id))
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def use_free_case_spin(self, user_id: int, case_id: int) -> bool:
        """Использовать одну бесплатную прокрутку"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, есть ли бесплатные прокрутки
            current_spins = await self.get_free_case_spins(user_id, case_id)
            if current_spins <= 0:
                return False
            
            # Уменьшаем количество на 1
            await db.execute("""
                UPDATE user_free_case_spins
                SET spins_count = spins_count - 1,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ? AND case_id = ? AND spins_count > 0
            """, (user_id, case_id))
            
            await db.commit()
            
            # Проверяем, остались ли прокрутки, и удаляем запись если нет
            remaining = await self.get_free_case_spins(user_id, case_id)
            if remaining <= 0:
                await db.execute("""
                    DELETE FROM user_free_case_spins
                    WHERE user_id = ? AND case_id = ?
                """, (user_id, case_id))
                await db.commit()
            
            return True

    async def open_case_with_free_spin(self, user_id: int, case_id: int, prize_id: int) -> int:
        """Открыть кейс за бесплатную прокрутку (без установки блокировки на 24 часа)"""
        async with aiosqlite.connect(self.db_path) as db:
            # Записываем открытие кейса
            cursor = await db.execute("""
                INSERT INTO user_case_opens (user_id, case_id, prize_id)
                VALUES (?, ?, ?)
            """, (user_id, case_id, prize_id))
            open_id = cursor.lastrowid
            
            # НЕ устанавливаем блокировку на 24 часа для бесплатных прокруток
            # Пользователь может использовать бесплатные прокрутки в любое время
            
            await db.commit()
            return open_id

    # ========== РЕФЕРАЛЬНАЯ СИСТЕМА ==========
    
    async def get_referral_reward_amount(self) -> int:
        """Получить размер награды за приглашение"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT reward_amount FROM referral_settings WHERE id = 1
            """)
            row = await cursor.fetchone()
            return row[0] if row else 100
    
    async def update_referral_reward_amount(self, amount: int) -> bool:
        """Обновить размер награды за приглашение"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE referral_settings 
                SET reward_amount = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = 1
            """, (amount,))
            await db.commit()
            return cursor.rowcount > 0
    
    async def has_referral_code(self, user_id: int) -> bool:
        """Проверить, есть ли у пользователя реферальная ссылка (пригласил ли кого-то)"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT COUNT(*) FROM referrals WHERE referrer_id = ?
            """, (user_id,))
            row = await cursor.fetchone()
            return (row[0] if row else 0) > 0
    
    async def get_referrer_id(self, referred_id: int) -> Optional[int]:
        """Получить ID пользователя, который пригласил данного пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT referrer_id FROM referrals WHERE referred_id = ?
            """, (referred_id,))
            row = await cursor.fetchone()
            return row[0] if row else None
    
    async def save_pending_referral(self, referrer_id: int, referred_id: int) -> bool:
        """Сохранить временную реферальную ссылку (до подписки)"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                # Проверяем, не был ли уже зарегистрирован этот пользователь
                cursor = await db.execute("""
                    SELECT id FROM referrals WHERE referred_id = ?
                """, (referred_id,))
                if await cursor.fetchone():
                    return False  # Пользователь уже был приглашен
                
                # ВАЖНО: Проверяем, был ли пользователь уже в системе
                # Если пользователь уже использовал бота ранее, он не может быть рефералом
                cursor = await db.execute("""
                    SELECT first_seen FROM users_stats WHERE user_id = ?
                """, (referred_id,))
                existing_user = await cursor.fetchone()
                
                if existing_user:
                    # Пользователь уже был в системе - не сохраняем реферальную ссылку
                    logger.info(f"Пользователь {referred_id} уже использовал бота ранее (first_seen: {existing_user[0]}), реферальная ссылка не сохраняется")
                    return False
                
                # Сохраняем временную запись
                await db.execute("""
                    INSERT OR REPLACE INTO pending_referrals (referred_id, referrer_id)
                    VALUES (?, ?)
                """, (referred_id, referrer_id))
                await db.commit()
                return True
            except Exception as e:
                logger.error(f"Ошибка при сохранении временной реферальной ссылки: {e}")
                return False
    
    async def get_pending_referral(self, referred_id: int) -> Optional[int]:
        """Получить ID реферера из временной таблицы"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT referrer_id FROM pending_referrals WHERE referred_id = ?
            """, (referred_id,))
            row = await cursor.fetchone()
            return row[0] if row else None
    
    async def remove_pending_referral(self, referred_id: int) -> bool:
        """Удалить временную реферальную ссылку после создания основной записи"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                DELETE FROM pending_referrals WHERE referred_id = ?
            """, (referred_id,))
            await db.commit()
            return cursor.rowcount > 0
    
    async def create_referral(self, referrer_id: int, referred_id: int, reward_amount: int) -> bool:
        """Создать запись о реферале и начислить награду"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                # Проверяем, не был ли уже зарегистрирован этот пользователь
                cursor = await db.execute("""
                    SELECT id FROM referrals WHERE referred_id = ?
                """, (referred_id,))
                if await cursor.fetchone():
                    return False  # Пользователь уже был приглашен кем-то
                
                # Проверяем, что пользователь не приглашает сам себя
                if referrer_id == referred_id:
                    return False
                
                # ВАЖНО: Проверяем, был ли пользователь уже в системе до перехода по реферальной ссылке
                # Получаем время создания pending_referral (когда пользователь перешел по ссылке)
                cursor = await db.execute("""
                    SELECT created_at FROM pending_referrals 
                    WHERE referred_id = ? AND referrer_id = ?
                    ORDER BY created_at DESC LIMIT 1
                """, (referred_id, referrer_id))
                pending_row = await cursor.fetchone()
                
                # Проверяем, был ли пользователь уже в системе
                cursor = await db.execute("""
                    SELECT first_seen FROM users_stats WHERE user_id = ?
                """, (referred_id,))
                user_row = await cursor.fetchone()
                
                if user_row and pending_row:
                    # Пользователь существует в системе
                    first_seen = user_row[0]
                    referral_link_time = pending_row[0]
                    
                    # Если пользователь был создан ДО перехода по реферальной ссылке (с запасом в 2 минуты на случай рассинхронизации),
                    # то он уже использовал бота ранее и не может быть рефералом
                    cursor = await db.execute("""
                        SELECT 1 FROM users_stats 
                        WHERE user_id = ? AND datetime(first_seen) < datetime(?, '-2 minutes')
                    """, (referred_id, referral_link_time))
                    existing_before_referral = await cursor.fetchone()
                    
                    if existing_before_referral:
                        # Пользователь уже был в системе до перехода по реферальной ссылке
                        logger.info(f"Пользователь {referred_id} уже использовал бота ранее (first_seen: {first_seen}, referral_link_time: {referral_link_time}), реферал не засчитывается")
                        # Удаляем pending_referral, так как это не новый пользователь
                        await db.execute("""
                            DELETE FROM pending_referrals WHERE referred_id = ?
                        """, (referred_id,))
                        await db.commit()
                        return False
                elif user_row and not pending_row:
                    # Пользователь существует, но нет pending_referral - значит он уже был в системе
                    logger.info(f"Пользователь {referred_id} уже использовал бота ранее (first_seen: {user_row[0]}), нет pending_referral, реферал не засчитывается")
                    return False
                
                # Создаем запись о реферале
                await db.execute("""
                    INSERT INTO referrals (referrer_id, referred_id, reward_amount)
                    VALUES (?, ?, ?)
                """, (referrer_id, referred_id, reward_amount))
                
                # Удаляем временную запись, если она есть
                await db.execute("""
                    DELETE FROM pending_referrals WHERE referred_id = ?
                """, (referred_id,))
                
                # Создаем запись баланса, если её нет
                await db.execute("""
                    INSERT OR IGNORE INTO user_balance (user_id, balance)
                    VALUES (?, 0)
                """, (referrer_id,))
                
                # Начисляем награду рефереру
                await db.execute("""
                    UPDATE user_balance 
                    SET balance = balance + ?, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ?
                """, (reward_amount, referrer_id))
                
                # Добавляем запись в историю баланса
                await db.execute("""
                    INSERT INTO balance_history (user_id, amount, source, description)
                    VALUES (?, ?, ?, ?)
                """, (
                    referrer_id,
                    reward_amount,
                    "referral",
                    f"Награда за приглашение пользователя {referred_id}"
                ))
                
                await db.commit()
                return True
            except aiosqlite.IntegrityError:
                # Пользователь уже был приглашен
                return False
    
    async def get_referral_statistics(self, user_id: Optional[int] = None, period: Optional[str] = None) -> Dict:
        """Получить статистику по рефералам
        
        Args:
            user_id: ID пользователя (если None - общая статистика)
            period: Период фильтрации ('day', 'week', 'month') или None для всех данных
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Формируем условие WHERE для периода
            period_condition = ""
            period_params = []
            
            if period:
                now = moscow_now()
                if period == 'day':
                    start_date = (now - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "AND datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
                elif period == 'week':
                    start_date = (now - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "AND datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
                elif period == 'month':
                    start_date = (now - timedelta(days=30)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "AND datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
            
            if user_id:
                # Статистика для конкретного пользователя
                cursor = await db.execute(f"""
                    SELECT COUNT(*) as total_referrals, SUM(r.reward_amount) as total_rewards
                    FROM referrals r
                    WHERE r.referrer_id = ? {period_condition}
                """, (user_id, *period_params))
                row = await cursor.fetchone()
                return {
                    'total_referrals': row['total_referrals'] if row and row['total_referrals'] else 0,
                    'total_rewards': row['total_rewards'] if row and row['total_rewards'] else 0
                }
            else:
                # Общая статистика
                where_clause = f"WHERE 1=1 {period_condition}" if period_condition else ""
                cursor = await db.execute(f"""
                    SELECT COUNT(*) as total_referrals, SUM(r.reward_amount) as total_rewards
                    FROM referrals r
                    {where_clause}
                """, tuple(period_params))
                row = await cursor.fetchone()
                return {
                    'total_referrals': row['total_referrals'] if row and row['total_referrals'] else 0,
                    'total_rewards': row['total_rewards'] if row and row['total_rewards'] else 0
                }
    
    async def get_user_referrals(self, user_id: int) -> List[Dict]:
        """Получить список всех рефералов пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    r.id,
                    r.referred_id,
                    r.reward_amount,
                    r.created_at,
                    u.username,
                    u.first_name,
                    u.last_name
                FROM referrals r
                LEFT JOIN users_stats u ON r.referred_id = u.user_id
                WHERE r.referrer_id = ?
                ORDER BY r.created_at DESC
            """, (user_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_all_referrals(self, period: Optional[str] = None) -> List[Dict]:
        """Получить все рефералы для админки
        
        Args:
            period: Период фильтрации ('day', 'week', 'month') или None для всех данных
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Формируем условие WHERE для периода
            period_condition = ""
            period_params = []
            
            if period:
                now = moscow_now()
                if period == 'day':
                    start_date = (now - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "WHERE datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
                elif period == 'week':
                    start_date = (now - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "WHERE datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
                elif period == 'month':
                    start_date = (now - timedelta(days=30)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "WHERE datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
            
            cursor = await db.execute(f"""
                SELECT 
                    r.id,
                    r.referrer_id,
                    r.referred_id,
                    r.reward_amount,
                    r.created_at,
                    u1.username as referrer_username,
                    u1.first_name as referrer_first_name,
                    u1.last_name as referrer_last_name,
                    u2.username as referred_username,
                    u2.first_name as referred_first_name,
                    u2.last_name as referred_last_name
                FROM referrals r
                LEFT JOIN users_stats u1 ON r.referrer_id = u1.user_id
                LEFT JOIN users_stats u2 ON r.referred_id = u2.user_id
                {period_condition}
                ORDER BY r.created_at DESC
            """, tuple(period_params))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_top_referrers(self, limit: int = 10, period: Optional[str] = None) -> List[Dict]:
        """Получить топ реферов (кто пригласил больше всего людей)
        
        Args:
            limit: Количество записей в топе
            period: Период фильтрации ('day', 'week', 'month') или None для всех данных
        """
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Формируем условие WHERE для периода
            period_condition = ""
            period_params = []
            
            if period:
                now = moscow_now()
                if period == 'day':
                    start_date = (now - timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "WHERE datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
                elif period == 'week':
                    start_date = (now - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "WHERE datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
                elif period == 'month':
                    start_date = (now - timedelta(days=30)).strftime('%Y-%m-%d %H:%M:%S')
                    period_condition = "WHERE datetime(r.created_at) >= datetime(?)"
                    period_params = [start_date]
            
            cursor = await db.execute(f"""
                SELECT 
                    r.referrer_id,
                    COUNT(*) as referrals_count,
                    SUM(r.reward_amount) as total_rewards,
                    u.username as referrer_username,
                    u.first_name as referrer_first_name,
                    u.last_name as referrer_last_name
                FROM referrals r
                LEFT JOIN users_stats u ON r.referrer_id = u.user_id
                {period_condition}
                GROUP BY r.referrer_id
                ORDER BY referrals_count DESC, total_rewards DESC
                LIMIT ?
            """, (*period_params, limit))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_all_tables(self) -> List[str]:
        """Получить список всех таблиц в базе данных"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
    
    async def get_table_info(self, table_name: str) -> List[Dict]:
        """Получить информацию о структуре таблицы"""
        # Валидация имени таблицы (только буквы, цифры и подчеркивания)
        if not table_name.replace('_', '').isalnum():
            raise ValueError(f"Некорректное имя таблицы: {table_name}")
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            # PRAGMA не поддерживает параметризованные запросы, но мы валидировали имя таблицы
            cursor = await db.execute(f"PRAGMA table_info([{table_name}])")
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_table_data(self, table_name: str, limit: int = 100, offset: int = 0, search: str = None, search_column: str = None) -> Dict:
        """Получить данные из таблицы с пагинацией и поиском"""
        # Валидация имени таблицы
        if not table_name.replace('_', '').isalnum():
            raise ValueError(f"Некорректное имя таблицы: {table_name}")
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Получаем информацию о колонках
            table_info = await self.get_table_info(table_name)
            columns = [col['name'] for col in table_info]
            
            # Формируем WHERE условие для поиска
            where_clause = ""
            params = []
            if search and search_column:
                # Валидация имени колонки
                if search_column.replace('_', '').isalnum() and search_column in columns:
                    where_clause = f"WHERE [{search_column}] LIKE ?"
                    params.append(f"%{search}%")
            
            # Получаем общее количество записей
            count_query = f"SELECT COUNT(*) FROM [{table_name}] {where_clause}"
            cursor = await db.execute(count_query, params)
            total_count = (await cursor.fetchone())[0]
            
            # Получаем данные с пагинацией
            query = f"SELECT * FROM [{table_name}] {where_clause} LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()
            
            return {
                'data': [dict(row) for row in rows],
                'total_count': total_count,
                'columns': columns,
                'limit': limit,
                'offset': offset
            }
    
    async def get_table_row(self, table_name: str, primary_key_value: str, primary_key_column: str = 'id') -> Optional[Dict]:
        """Получить одну запись из таблицы по первичному ключу"""
        # Валидация имени таблицы и колонки
        if not table_name.replace('_', '').isalnum():
            raise ValueError(f"Некорректное имя таблицы: {table_name}")
        if not primary_key_column.replace('_', '').isalnum():
            raise ValueError(f"Некорректное имя колонки: {primary_key_column}")
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                f"SELECT * FROM [{table_name}] WHERE [{primary_key_column}] = ?",
                (primary_key_value,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None
    
    async def update_table_row(self, table_name: str, primary_key_value: str, data: Dict, primary_key_column: str = 'id') -> bool:
        """Обновить запись в таблице"""
        try:
            # Валидация имени таблицы и колонки
            if not table_name.replace('_', '').isalnum():
                raise ValueError(f"Некорректное имя таблицы: {table_name}")
            if not primary_key_column.replace('_', '').isalnum():
                raise ValueError(f"Некорректное имя колонки: {primary_key_column}")
            
            async with aiosqlite.connect(self.db_path) as db:
                # Получаем информацию о колонках
                table_info = await self.get_table_info(table_name)
                valid_columns = {col['name'] for col in table_info}
                
                # Фильтруем данные, оставляя только валидные колонки
                filtered_data = {k: v for k, v in data.items() if k in valid_columns and k != primary_key_column}
                
                if not filtered_data:
                    return False
                
                # Формируем SQL запрос с экранированием имен колонок
                set_clause = ", ".join([f"[{col}] = ?" for col in filtered_data.keys()])
                values = list(filtered_data.values())
                values.append(primary_key_value)
                
                query = f"UPDATE [{table_name}] SET {set_clause} WHERE [{primary_key_column}] = ?"
                await db.execute(query, values)
                await db.commit()
                return True
        except Exception as e:
            logger.error(f"Ошибка при обновлении записи в таблице {table_name}: {e}", exc_info=True)
            return False
    
    async def insert_table_row(self, table_name: str, data: Dict) -> Optional[int]:
        """Вставить новую запись в таблицу"""
        try:
            # Валидация имени таблицы
            if not table_name.replace('_', '').isalnum():
                raise ValueError(f"Некорректное имя таблицы: {table_name}")
            
            async with aiosqlite.connect(self.db_path) as db:
                # Получаем информацию о колонках
                table_info = await self.get_table_info(table_name)
                valid_columns = {col['name'] for col in table_info}
                
                # Фильтруем данные, оставляя только валидные колонки
                # Исключаем колонки с AUTOINCREMENT (pk=1 и type содержит INTEGER PRIMARY KEY)
                filtered_data = {}
                for col in table_info:
                    col_name = col['name']
                    # Пропускаем PRIMARY KEY с AUTOINCREMENT, если значение не указано явно
                    if col.get('pk') == 1 and col_name not in data:
                        # Проверяем, есть ли AUTOINCREMENT (в SQLite это определяется по типу)
                        continue
                    
                    if col_name in data and data[col_name] is not None and data[col_name] != '':
                        filtered_data[col_name] = data[col_name]
                    # Если колонка не обязательна и не указана, пропускаем её
                    # (будет использовано значение по умолчанию или NULL)
                
                if not filtered_data:
                    # Если нет данных для вставки, но есть обязательные колонки, это ошибка
                    # Попробуем вставить пустую запись (для таблиц с только AUTOINCREMENT)
                    has_required = any(col.get('notnull', 0) == 1 and col.get('pk', 0) != 1 for col in table_info)
                    if has_required:
                        return None
                
                # Формируем SQL запрос с экранированием имен колонок
                columns = list(filtered_data.keys())
                if not columns:
                    # Если нет колонок, пробуем вставить с DEFAULT VALUES
                    query = f"INSERT INTO [{table_name}] DEFAULT VALUES"
                    cursor = await db.execute(query)
                else:
                    placeholders = ", ".join(["?" for _ in columns])
                    values = list(filtered_data.values())
                    escaped_columns = ", ".join([f"[{col}]" for col in columns])
                    query = f"INSERT INTO [{table_name}] ({escaped_columns}) VALUES ({placeholders})"
                    cursor = await db.execute(query, values)
                
                await db.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Ошибка при вставке записи в таблицу {table_name}: {e}", exc_info=True)
            return None
    
    async def delete_table_row(self, table_name: str, primary_key_value: str, primary_key_column: str = 'id') -> bool:
        """Удалить запись из таблицы"""
        try:
            # Валидация имени таблицы и колонки
            if not table_name.replace('_', '').isalnum():
                raise ValueError(f"Некорректное имя таблицы: {table_name}")
            if not primary_key_column.replace('_', '').isalnum():
                raise ValueError(f"Некорректное имя колонки: {primary_key_column}")
            
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    f"DELETE FROM [{table_name}] WHERE [{primary_key_column}] = ?",
                    (primary_key_value,)
                )
                await db.commit()
                return True
        except Exception as e:
            logger.error(f"Ошибка при удалении записи из таблицы {table_name}: {e}", exc_info=True)
            return False
    
    # Методы для работы с розыгрышами
    async def create_giveaway(self, title: str, text: str, required_channel_id: str = None, winners_count: int = 1) -> int:
        """Создать новый розыгрыш"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO giveaways (title, text, required_channel_id, winners_count, is_active)
                VALUES (?, ?, ?, ?, 1)
            """, (title, text, required_channel_id, winners_count))
            await db.commit()
            return cursor.lastrowid
    
    async def get_active_giveaways(self) -> List[Dict]:
        """Получить все активные розыгрыши с количеством участников"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT g.*, 
                       COUNT(gp.user_id) as participants_count
                FROM giveaways g
                LEFT JOIN giveaway_participants gp ON g.id = gp.giveaway_id
                WHERE g.is_active = 1
                GROUP BY g.id
                ORDER BY g.created_at DESC
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_giveaway_by_id(self, giveaway_id: int) -> Optional[Dict]:
        """Получить розыгрыш по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT g.*, 
                       COUNT(gp.user_id) as participants_count
                FROM giveaways g
                LEFT JOIN giveaway_participants gp ON g.id = gp.giveaway_id
                WHERE g.id = ?
                GROUP BY g.id
            """, (giveaway_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None
    
    async def add_giveaway_participant(self, giveaway_id: int, user_id: int) -> bool:
        """Добавить участника в розыгрыш"""
        async with aiosqlite.connect(self.db_path) as db:
            try:
                await db.execute("""
                    INSERT INTO giveaway_participants (giveaway_id, user_id)
                    VALUES (?, ?)
                """, (giveaway_id, user_id))
                await db.commit()
                return True
            except aiosqlite.IntegrityError:
                # Пользователь уже участвует
                return False
    
    async def is_user_participant(self, giveaway_id: int, user_id: int) -> bool:
        """Проверить, участвует ли пользователь в розыгрыше"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT COUNT(*) FROM giveaway_participants
                WHERE giveaway_id = ? AND user_id = ?
            """, (giveaway_id, user_id))
            count = await cursor.fetchone()
            return count[0] > 0 if count else False
    
    async def get_giveaway_participants(self, giveaway_id: int) -> List[Dict]:
        """Получить список участников розыгрыша"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT gp.*, us.username, us.first_name, us.last_name
                FROM giveaway_participants gp
                LEFT JOIN users_stats us ON gp.user_id = us.user_id
                WHERE gp.giveaway_id = ?
                ORDER BY gp.joined_at DESC
            """, (giveaway_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def update_giveaway(self, giveaway_id: int, title: str = None, text: str = None, 
                              required_channel_id: str = None, winners_count: int = None, 
                              is_active: bool = None) -> bool:
        """Обновить розыгрыш"""
        async with aiosqlite.connect(self.db_path) as db:
            updates = []
            params = []
            
            if title is not None:
                updates.append("title = ?")
                params.append(title)
            if text is not None:
                updates.append("text = ?")
                params.append(text)
            if required_channel_id is not None:
                updates.append("required_channel_id = ?")
                params.append(required_channel_id)
            if winners_count is not None:
                updates.append("winners_count = ?")
                params.append(winners_count)
            if is_active is not None:
                updates.append("is_active = ?")
                params.append(is_active)
            
            if not updates:
                return False
            
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(giveaway_id)
            
            query = f"UPDATE giveaways SET {', '.join(updates)} WHERE id = ?"
            cursor = await db.execute(query, params)
            await db.commit()
            return cursor.rowcount > 0
    
    async def delete_giveaway(self, giveaway_id: int) -> bool:
        """Удалить розыгрыш"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM giveaways WHERE id = ?", (giveaway_id,))
            await db.commit()
            return cursor.rowcount > 0
    
    async def get_all_giveaways(self) -> List[Dict]:
        """Получить все розыгрыши (для админки)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT g.*, 
                       COUNT(DISTINCT gp.user_id) as participants_count,
                       COUNT(DISTINCT gw.user_id) as selected_winners_count
                FROM giveaways g
                LEFT JOIN giveaway_participants gp ON g.id = gp.giveaway_id
                LEFT JOIN giveaway_winners gw ON g.id = gw.giveaway_id
                GROUP BY g.id
                ORDER BY g.created_at DESC
            """)
            rows = await cursor.fetchall()
            result = []
            for row in rows:
                giveaway = dict(row)
                # Проверяем, выбраны ли победители
                giveaway['has_winners'] = (giveaway.get('selected_winners_count', 0) or 0) > 0
                result.append(giveaway)
            return result
    
    async def select_giveaway_winners(self, giveaway_id: int) -> List[Dict]:
        """Выбрать случайных победителей розыгрыша"""
        async with aiosqlite.connect(self.db_path) as db:
            # Получаем информацию о розыгрыше
            giveaway = await self.get_giveaway_by_id(giveaway_id)
            if not giveaway:
                return []
            
            winners_count = giveaway.get('winners_count', 1)
            
            # Получаем всех участников
            participants = await self.get_giveaway_participants(giveaway_id)
            
            if not participants or len(participants) == 0:
                return []
            
            # Проверяем, не выбраны ли уже победители
            existing_winners = await self.get_giveaway_winners(giveaway_id)
            if existing_winners:
                return existing_winners  # Возвращаем уже выбранных победителей
            
            # Выбираем случайных победителей
            import random
            selected_participants = random.sample(participants, min(winners_count, len(participants)))
            
            # Сохраняем победителей в БД
            db.row_factory = aiosqlite.Row
            for participant in selected_participants:
                await db.execute("""
                    INSERT INTO giveaway_winners (giveaway_id, user_id)
                    VALUES (?, ?)
                """, (giveaway_id, participant['user_id']))
            
            await db.commit()
            
            # Получаем полную информацию о победителях
            return await self.get_giveaway_winners(giveaway_id)
    
    async def get_giveaway_winners(self, giveaway_id: int) -> List[Dict]:
        """Получить список победителей розыгрыша"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT gw.*, us.username, us.first_name, us.last_name
                FROM giveaway_winners gw
                LEFT JOIN users_stats us ON gw.user_id = us.user_id
                WHERE gw.giveaway_id = ?
                ORDER BY gw.selected_at DESC
            """, (giveaway_id,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def mark_winner_notification_sent(self, giveaway_id: int, user_id: int) -> bool:
        """Отметить, что уведомление победителю отправлено"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                UPDATE giveaway_winners 
                SET notification_sent = 1, notification_sent_at = CURRENT_TIMESTAMP
                WHERE giveaway_id = ? AND user_id = ?
            """, (giveaway_id, user_id))
            await db.commit()
            return cursor.rowcount > 0
    
    async def has_winners(self, giveaway_id: int) -> bool:
        """Проверить, выбраны ли уже победители для розыгрыша"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT COUNT(*) FROM giveaway_winners
                WHERE giveaway_id = ?
            """, (giveaway_id,))
            count = await cursor.fetchone()
            return count[0] > 0 if count else False

    # Методы для работы с рекламой
    async def get_advertising_info(self) -> Dict:
        """Получить информацию о рекламе (прайс-лист и контакт)"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM advertising WHERE id = 1
            """)
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return {
                "id": 1,
                "broadcast_price": "",
                "giveaway_price": "",
                "channel_post_price": "",
                "contact_info": "",
                "updated_at": None
            }
    
    async def update_advertising_info(self, broadcast_price: str = None, 
                                     giveaway_price: str = None,
                                     channel_post_price: str = None,
                                     contact_info: str = None) -> bool:
        """Обновить информацию о рекламе"""
        async with aiosqlite.connect(self.db_path) as db:
            updates = []
            params = []
            
            if broadcast_price is not None:
                updates.append("broadcast_price = ?")
                params.append(broadcast_price)
            
            if giveaway_price is not None:
                updates.append("giveaway_price = ?")
                params.append(giveaway_price)
            
            if channel_post_price is not None:
                updates.append("channel_post_price = ?")
                params.append(channel_post_price)
            
            if contact_info is not None:
                updates.append("contact_info = ?")
                params.append(contact_info)
            
            if not updates:
                return False
            
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(1)  # id = 1
            
            query = f"""
                UPDATE advertising 
                SET {', '.join(updates)}
                WHERE id = ?
            """
            cursor = await db.execute(query, params)
            await db.commit()
            return cursor.rowcount > 0

    # Методы для системы проверки ссылок перед открытием кейса
    async def get_verification_settings(self) -> Dict:
        """Получить настройки системы проверки ссылок"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM case_verification_settings WHERE id = 1
            """)
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return {"id": 1, "is_enabled": False, "rotation_interval_minutes": 60}
    
    async def update_verification_settings(self, is_enabled: bool, rotation_interval_minutes: int = None) -> bool:
        """Обновить настройки системы проверки"""
        async with aiosqlite.connect(self.db_path) as db:
            if rotation_interval_minutes is not None:
                await db.execute("""
                    UPDATE case_verification_settings 
                    SET is_enabled = ?, rotation_interval_minutes = ?
                    WHERE id = 1
                """, (is_enabled, rotation_interval_minutes))
            else:
                await db.execute("""
                    UPDATE case_verification_settings 
                    SET is_enabled = ?
                    WHERE id = 1
                """, (is_enabled,))
            await db.commit()
            return True
    
    async def get_all_verification_links(self) -> List[Dict]:
        """Получить все ссылки для проверки"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM case_verification_links
                ORDER BY display_order, id
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_active_verification_links(self) -> List[Dict]:
        """Получить только активные ссылки"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM case_verification_links
                WHERE is_active = 1
                ORDER BY display_order, id
            """)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def get_current_verification_link(self) -> Optional[Dict]:
        """Получить текущую активную ссылку на основе ротации"""
        async with aiosqlite.connect(self.db_path) as db:
            settings = await self.get_verification_settings()
            if not settings.get('is_enabled'):
                return None
            
            active_links = await self.get_active_verification_links()
            if not active_links:
                return None
            
            if len(active_links) == 1:
                return active_links[0]
            
            # Ротация на основе интервала
            interval_minutes = settings.get('rotation_interval_minutes', 60)
            now = moscow_now()
            total_minutes = now.hour * 60 + now.minute
            link_index = (total_minutes // interval_minutes) % len(active_links)
            
            return active_links[link_index]
    
    async def add_verification_link(self, url: str, display_order: int = 0, post_date: Optional[str] = None) -> int:
        """Добавить новую ссылку для проверки"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO case_verification_links (url, display_order, post_date)
                VALUES (?, ?, ?)
            """, (url, display_order, post_date))
            await db.commit()
            return cursor.lastrowid
    
    async def delete_expired_verification_links(self) -> int:
        """Удалить ссылки, которые были добавлены более 48 часов назад от даты поста"""
        async with aiosqlite.connect(self.db_path) as db:
            from time_utils import moscow_now
            
            # Получаем текущее время в Москве в формате для SQLite
            now_str = moscow_now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Удаляем ссылки, у которых post_date + 48 часов прошло
            # SQLite datetime() функция добавляет время к дате
            cursor = await db.execute("""
                DELETE FROM case_verification_links
                WHERE post_date IS NOT NULL 
                AND datetime(post_date, '+48 hours') <= datetime(?)
            """, (now_str,))
            
            await db.commit()
            return cursor.rowcount
    
    async def update_verification_link(self, link_id: int, url: str = None, 
                                      display_order: int = None, is_active: bool = None,
                                      post_date: str = None) -> bool:
        """Обновить ссылку для проверки"""
        async with aiosqlite.connect(self.db_path) as db:
            updates = []
            params = []
            
            if url is not None:
                updates.append("url = ?")
                params.append(url)
            if display_order is not None:
                updates.append("display_order = ?")
                params.append(display_order)
            if is_active is not None:
                updates.append("is_active = ?")
                params.append(is_active)
            if post_date is not None:
                updates.append("post_date = ?")
                params.append(post_date)
            
            if not updates:
                return False
            
            params.append(link_id)
            await db.execute(f"""
                UPDATE case_verification_links 
                SET {', '.join(updates)}
                WHERE id = ?
            """, params)
            await db.commit()
            return True
    
    async def delete_verification_link(self, link_id: int) -> bool:
        """Удалить ссылку для проверки"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                DELETE FROM case_verification_links WHERE id = ?
            """, (link_id,))
            await db.commit()
            return cursor.rowcount > 0
    
    async def record_link_click(self, link_id: int) -> bool:
        """Записать клик по ссылке (для статистики)"""
        async with aiosqlite.connect(self.db_path) as db:
            today = moscow_now().date().isoformat()
            await db.execute("""
                INSERT INTO case_link_clicks (link_id, click_date, click_count)
                VALUES (?, ?, 1)
                ON CONFLICT(link_id, click_date) DO UPDATE SET
                click_count = click_count + 1
            """, (link_id, today))
            await db.commit()
            return True
    
    async def get_link_clicks_statistics(self, days: int = 7) -> List[Dict]:
        """Получить статистику кликов по ссылкам за последние N дней"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT 
                    cvl.id,
                    cvl.url,
                    DATE(clc.click_date) as date,
                    COALESCE(SUM(clc.click_count), 0) as total_clicks
                FROM case_verification_links cvl
                LEFT JOIN case_link_clicks clc ON cvl.id = clc.link_id
                    AND clc.click_date >= date('now', '-' || ? || ' days')
                GROUP BY cvl.id, cvl.url, DATE(clc.click_date)
                ORDER BY cvl.id, date DESC
            """, (days,))
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def create_verification_session(self, user_id: int, case_id: int, link_id: int) -> str:
        """Создать сессию проверки для пользователя"""
        import secrets
        session_token = secrets.token_urlsafe(32)
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO case_verification_sessions 
                (user_id, case_id, link_id, session_token)
                VALUES (?, ?, ?, ?)
            """, (user_id, case_id, link_id, session_token))
            await db.commit()
            return session_token
    
    async def verify_session(self, session_token: str, user_id: int) -> bool:
        """Проверить сессию и отметить как проверенную"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, что сессия существует и принадлежит пользователю
            cursor = await db.execute("""
                SELECT id, started_at FROM case_verification_sessions
                WHERE session_token = ? AND user_id = ? AND is_verified = 0
            """, (session_token, user_id))
            session = await cursor.fetchone()
            
            if not session:
                return False
            
            # Проверяем, что прошло минимум 10 секунд
            started_at = datetime.fromisoformat(session[1].replace('Z', '').replace('+00:00', ''))
            if started_at.tzinfo is not None:
                started_at = started_at.replace(tzinfo=None)
            
            now = moscow_now().replace(tzinfo=None)
            time_spent = (now - started_at).total_seconds()
            
            if time_spent < 10:
                return False
            
            # Отмечаем сессию как проверенную
            await db.execute("""
                UPDATE case_verification_sessions
                SET is_verified = 1, verified_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (session[0],))
            await db.commit()
            return True
    
    async def has_valid_verification(self, user_id: int, case_id: int) -> bool:
        """Проверить, есть ли у пользователя валидная проверка для открытия кейса"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, есть ли проверенная сессия за последние 24 часа
            cursor = await db.execute("""
                SELECT COUNT(*) FROM case_verification_sessions
                WHERE user_id = ? AND case_id = ? 
                AND is_verified = 1
                AND verified_at >= datetime('now', '-24 hours')
            """, (user_id, case_id))
            count = await cursor.fetchone()
            return count[0] > 0 if count else False
    
    async def get_active_session(self, user_id: int, case_id: int) -> Optional[Dict]:
        """Получить активную (не проверенную) сессию пользователя для кейса"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM case_verification_sessions
                WHERE user_id = ? AND case_id = ? 
                AND is_verified = 0
                ORDER BY started_at DESC
                LIMIT 1
            """, (user_id, case_id))
            row = await cursor.fetchone()
            return dict(row) if row else None
    
    async def check_session_time_since_creation(self, user_id: int, case_id: int, min_seconds: int = 5) -> tuple[bool, Optional[float]]:
        """
        Проверить, прошло ли минимум min_seconds секунд с момента создания активной сессии.
        Возвращает (is_valid, seconds_passed) где is_valid - прошло ли достаточно времени,
        seconds_passed - сколько секунд прошло (None если сессии нет)
        """
        async with aiosqlite.connect(self.db_path) as db:
            # Ищем активную (не проверенную) сессию для пользователя и кейса
            cursor = await db.execute("""
                SELECT started_at FROM case_verification_sessions
                WHERE user_id = ? AND case_id = ? 
                AND is_verified = 0
                ORDER BY started_at DESC
                LIMIT 1
            """, (user_id, case_id))
            row = await cursor.fetchone()
            
            if not row:
                # Нет активной сессии - можно открывать
                return (True, None)
            
            # Парсим время создания сессии
            started_at_str = row[0]
            started_at = datetime.fromisoformat(started_at_str.replace('Z', '').replace('+00:00', ''))
            if started_at.tzinfo is not None:
                started_at = started_at.replace(tzinfo=None)
            
            # Вычисляем разницу во времени
            now = moscow_now().replace(tzinfo=None)
            seconds_passed = (now - started_at).total_seconds()
            
            # Проверяем, прошло ли достаточно времени
            is_valid = seconds_passed >= min_seconds
            return (is_valid, seconds_passed)
    
    async def get_verification_link_by_id(self, link_id: int) -> Optional[Dict]:
        """Получить ссылку по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("""
                SELECT * FROM case_verification_links WHERE id = ?
            """, (link_id,))
            row = await cursor.fetchone()
            return dict(row) if row else None


db = Database()

