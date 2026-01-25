from __future__ import annotations
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto, LabeledPrice, PreCheckoutQuery, SuccessfulPayment
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command
import logging
from typing import Dict, List, Optional, Tuple, Union
import os
import zipfile
import tempfile
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use('Agg')  # Используем backend без GUI
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import NullLocator
from datetime import datetime, timedelta
import asyncio
import io
import aiosqlite
from time_utils import moscow_now, moscow_strftime, moscow_from_str
from keyboards import (
    get_main_menu_keyboard,
    get_business_menu_keyboard,
    get_business_type_keyboard,
    get_numbered_types_keyboard,
    get_unique_businesses_keyboard,
    get_numbered_businesses_keyboard,
    get_back_to_business_type_keyboard,
    get_back_to_business_menu_keyboard,
    get_vehicle_keyboard,
    get_craft_materials_keyboard,
    get_back_to_craft_materials_keyboard,
    get_crafts_menu_keyboard,
    get_back_to_crafts_menu_keyboard,
    get_skins_keyboard,
    get_crafts_keyboard,
    get_servers_online_keyboard,
    get_server_search_keyboard,
    get_server_chart_period_keyboard,
    get_black_pass_keyboard,
    get_black_pass_tasks_keyboard,
    get_back_to_black_pass_keyboard,
    get_misc_menu_keyboard,
    get_commands_menu_keyboard,
    get_back_to_commands_keyboard,
    get_vip_status_keyboard,
    get_cancel_exp_calc_keyboard,
    get_broadcast_type_keyboard,
    get_broadcast_confirm_keyboard,
    get_broadcast_cancel_keyboard,
    get_rotation_cancel_keyboard,
    get_rotation_skip_date_keyboard,
    get_cases_menu_keyboard,
    get_cases_list_keyboard,
    get_case_open_keyboard,
    get_balance_keyboard
)
from states import BusinessStates, VehicleStates, SkinStates, CraftStates, ServerStates, BlackPassStates, CommandStates, ExpCalcStates, BroadcastStates, CaseStates, WithdrawalStates, PromocodeStates, RotationStates
from database import db
from user_stats import update_user_activity
from black_russia_server import BlackRussiaServer
from config import ADMIN_IDS

logger = logging.getLogger(__name__)
router = Router()


# Функции для проверки подписки на каналы
async def check_user_subscription(bot, user_id: int) -> Tuple[bool, List[Dict]]:
    """
    Проверяет, подписан ли пользователь на все обязательные каналы.
    Возвращает (is_subscribed: bool, missing_channels: List[Dict])
    """
    channels = await db.get_required_channels(active_only=True)
    
    logger.info(f"Проверка подписки для пользователя {user_id}. Найдено активных каналов: {len(channels)}")
    
    if not channels:
        return True, []  # Если нет обязательных каналов, пользователь имеет доступ
    
    missing_channels = []
    
    for channel in channels:
        channel_id = channel['channel_id']
        logger.info(f"Проверяю канал: ID={channel_id}, username={channel.get('channel_username')}, title={channel.get('channel_title')}")
        
        try:
            # Если channel_id начинается с @, используем его как username
            # Иначе используем как числовой ID
            chat_id = channel_id
            if channel_id.startswith('@'):
                chat_id = channel_id
            elif channel_id.startswith('-100'):
                # Уже числовой ID канала
                chat_id = int(channel_id)
            elif channel_id.startswith('-'):
                # Числовой ID группы/канала
                chat_id = int(channel_id)
            else:
                # Пытаемся преобразовать в int, если не получается - используем как есть
                try:
                    chat_id = int(channel_id)
                except ValueError:
                    chat_id = channel_id
            
            logger.info(f"Используемый chat_id для проверки: {chat_id}")
            
            # Пытаемся получить информацию о членстве пользователя в канале
            member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
            
            # Проверяем статус подписки
            # member, administrator, creator - подписан
            # left, kicked, restricted - не подписан
            logger.info(f"Проверка подписки: канал {chat_id}, пользователь {user_id}, статус: {member.status}")
            if member.status in ['left', 'kicked']:
                logger.info(f"Пользователь {user_id} не подписан на канал {chat_id} (статус: {member.status})")
                missing_channels.append(channel)
            else:
                logger.info(f"Пользователь {user_id} подписан на канал {chat_id} (статус: {member.status})")
        except Exception as e:
            # Если не удалось проверить (канал не найден, бот не админ и т.д.)
            logger.error(f"Ошибка при проверке подписки на канал {channel_id}: {e}", exc_info=True)
            # Считаем, что пользователь не подписан, если не можем проверить
            missing_channels.append(channel)
    
    logger.info(f"Проверка подписки завершена. Пользователь {user_id} подписан: {len(missing_channels) == 0}, отсутствующих каналов: {len(missing_channels)}")
    return len(missing_channels) == 0, missing_channels


async def check_and_show_subscription_required(message_or_callback, bot, user_id: int) -> bool:
    """
    Проверяет подписку пользователя и показывает сообщение, если не подписан.
    Возвращает True, если пользователь подписан, False - если нет.
    """
    logger.info(f"check_and_show_subscription_required вызвана для пользователя {user_id}")
    
    if user_id in ADMIN_IDS:
        logger.info(f"Пользователь {user_id} является администратором, пропускаем проверку")
        return True
    
    is_subscribed, missing_channels = await check_user_subscription(bot, user_id)
    
    logger.info(f"Результат проверки подписки для пользователя {user_id}: подписан={is_subscribed}, отсутствующих каналов={len(missing_channels)}")
    
    if not is_subscribed:
        from keyboards import get_subscription_keyboard
        text = "⚠️ <b>Требуется подписка</b>\n\n"
        text += "Донат в нашем боте бесплатный, поэтому чтоб немного помочь нам, пожалуйста, подпишись на эти каналы:\n\n"
        
        for channel in missing_channels:
            channel_name = channel.get('channel_title') or channel.get('channel_username') or channel.get('channel_id')
            text += f"📢 {channel_name}\n"
        
        text += "\nПосле подписки нажмите кнопку '✅ Проверить подписки'"
        
        logger.info(f"Показываю сообщение о необходимости подписки пользователю {user_id}")
        
        if isinstance(message_or_callback, Message):
            await message_or_callback.answer(text, parse_mode="HTML", reply_markup=get_subscription_keyboard(missing_channels))
        elif isinstance(message_or_callback, CallbackQuery):
            await message_or_callback.message.answer(text, parse_mode="HTML", reply_markup=get_subscription_keyboard(missing_channels))
            await message_or_callback.answer()
        
        return False
    
    return True


async def require_subscription(handler):
    """Декоратор для проверки подписки перед выполнением обработчика"""
    async def wrapper(message_or_callback, *args, **kwargs):
        # Пропускаем проверку для админов
        user_id = message_or_callback.from_user.id if hasattr(message_or_callback, 'from_user') else message_or_callback.message.from_user.id
        
        if user_id in ADMIN_IDS:
            return await handler(message_or_callback, *args, **kwargs)
        
        # Получаем бота из контекста
        bot = message_or_callback.bot if hasattr(message_or_callback, 'bot') else message_or_callback.message.bot
        
        is_subscribed, missing_channels = await check_user_subscription(bot, user_id)
        
        if not is_subscribed:
            # Показываем сообщение о необходимости подписки
            from keyboards import get_subscription_keyboard
            text = "⚠️ <b>Требуется подписка</b>\n\n"
            text += "Донат в нашем боте бесплатный, поэтому чтоб немного помочь нам, пожалуйста, подпишись на эти каналы:\n\n"
            
            for channel in missing_channels:
                channel_name = channel.get('channel_title') or channel.get('channel_username') or channel.get('channel_id')
                text += f"📢 {channel_name}\n"
            
            text += "\nПосле подписки нажмите кнопку '✅ Проверить подписки'"
            
            if hasattr(message_or_callback, 'answer'):
                await message_or_callback.answer(text, parse_mode="HTML", reply_markup=get_subscription_keyboard(missing_channels))
            else:
                await message_or_callback.message.answer(text, parse_mode="HTML", reply_markup=get_subscription_keyboard(missing_channels))
            return
        
        return await handler(message_or_callback, *args, **kwargs)
    
    return wrapper


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    logger.info(f"Пользователь {message.from_user.id} ({message.from_user.username}) запустил бота")
    
    user_id = message.from_user.id
    
    # Обработка реферальной ссылки
    referrer_id = None
    if message.text and len(message.text.split()) > 1:
        # Есть параметр после /start
        start_param = message.text.split()[1]
        try:
            referrer_id = int(start_param)
            logger.info(f"Пользователь {user_id} перешел по реферальной ссылке от пользователя {referrer_id}")
            
            # Проверяем, что пользователь не приглашает сам себя
            if referrer_id != user_id:
                # Сохраняем временную реферальную ссылку
                await db.save_pending_referral(referrer_id, user_id)
        except ValueError:
            logger.warning(f"Неверный формат реферальной ссылки: {start_param}")
    
    # Пропускаем проверку подписки для админов
    if user_id not in ADMIN_IDS:
        logger.info(f"Пользователь {user_id} НЕ является администратором, проверяю подписку")
        # Проверяем подписку на каналы
        is_subscribed, missing_channels = await check_user_subscription(message.bot, user_id)
        
        logger.info(f"Результат проверки подписки для /start: подписан={is_subscribed}, отсутствующих каналов={len(missing_channels)}")
        
        if not is_subscribed:
            logger.info(f"Пользователь {user_id} не подписан, показываю сообщение о подписке")
            # Показываем сообщение о необходимости подписки
            from keyboards import get_subscription_keyboard
            text = "⚠️ <b>Требуется подписка</b>\n\n"
            text += "Донат в нашем боте бесплатный, поэтому чтоб немного помочь нам, пожалуйста, подпишись на эти каналы:\n\n"
            
            for channel in missing_channels:
                channel_name = channel.get('channel_title') or channel.get('channel_username') or channel.get('channel_id')
                text += f"📢 {channel_name}\n"
            
            text += "\nПосле подписки нажмите кнопку '✅ Проверить подписки'"
            
            await message.answer(text, parse_mode="HTML", reply_markup=get_subscription_keyboard(missing_channels))
            return
    else:
        logger.info(f"Пользователь {user_id} является администратором, пропускаю проверку подписки")
    
    # Обновляем статистику пользователя
    await db.update_user_stats(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        action_type="start"
    )
    
    # Если пользователь уже подписан и пришел по реферальной ссылке, обрабатываем её сразу
    if referrer_id and user_id not in ADMIN_IDS:
        # Проверяем подписку еще раз (на случай если пользователь уже был подписан)
        is_subscribed, _ = await check_user_subscription(message.bot, user_id)
        if is_subscribed:
            # Пользователь уже подписан, создаем реферальную запись сразу
            reward_amount = await db.get_referral_reward_amount()
            success = await db.create_referral(referrer_id, user_id, reward_amount)
            
            if success:
                # Уведомляем реферера о начислении награды
                try:
                    referrer_stats = await db.get_referral_statistics(referrer_id)
                    notification_text = f"🎉 <b>Новый реферал!</b>\n\n"
                    notification_text += f"Пользователь подписался на каналы по вашей реферальной ссылке!\n\n"
                    notification_text += f"💰 Вам начислено: <b>{reward_amount}</b> доната\n"
                    notification_text += f"📊 Всего рефералов: <b>{referrer_stats['total_referrals']}</b>\n"
                    notification_text += f"💵 Всего заработано: <b>{referrer_stats['total_rewards']}</b> доната"
                    
                    await message.bot.send_message(
                        chat_id=referrer_id,
                        text=notification_text,
                        parse_mode="HTML"
                    )
                except Exception as e:
                    logger.error(f"Ошибка при отправке уведомления рефереру {referrer_id}: {e}")
    
    try:
        # Получаем имя пользователя
        user_name = message.from_user.first_name or message.from_user.username or "друг"
        
        # Получаем текущий онлайн серверов
        # Сначала пытаемся получить из БД (быстро)
        total_online = await db.get_latest_total_online()
        
        # Если данных в БД нет, пытаемся получить через API с коротким таймаутом
        if total_online is None:
            try:
                server_api = BlackRussiaServer()
                servers = await server_api.get_all_servers_online()
                if servers:
                    total_online = sum(s.get('online', 0) for s in servers)
            except Exception as e:
                logger.warning(f"Не удалось получить онлайн серверов для приветствия: {e}")
                total_online = None
        
        # Формируем приветственное сообщение
        welcome_text = f"👋 Привет, <b>{user_name}</b>!\n\n"
        welcome_text += "🎮 Добро пожаловать в <b>BLACK HELPER</b>!\n\n"
        welcome_text += "💬 Чем могу тебе помочь сегодня?\n\n"
        
        if total_online is not None:
            welcome_text += f"🖥️ Текущий онлайн серверов <b>BLACK RUSSIA</b> - <b>{total_online:,}</b> 👥"
        else:
            welcome_text += "🖥️ Текущий онлайн серверов <b>BLACK RUSSIA</b> - <i>недоступен</i> ⚠️"
        
        await message.answer(
            welcome_text,
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard()
        )
        logger.info(f"Приветственное сообщение отправлено пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при отправке приветственного сообщения: {e}", exc_info=True)


@router.callback_query(F.data == "check_subscription")
async def check_subscription_callback(callback: CallbackQuery):
    """Обработчик проверки подписки на каналы"""
    user_id = callback.from_user.id
    
    # Пропускаем проверку для админов
    if user_id in ADMIN_IDS:
        await callback.answer("✅ Вы администратор, проверка подписки не требуется", show_alert=False)
        await callback.message.delete()
        return
    
    # Проверяем подписку
    is_subscribed, missing_channels = await check_user_subscription(callback.bot, user_id)
    
    if is_subscribed:
        # Пользователь подписан на все каналы
        await callback.answer("✅ Отлично! Вы подписаны на все каналы", show_alert=True)
        await callback.message.delete()
        
        # Проверяем и обрабатываем реферальную ссылку
        referrer_id = await db.get_pending_referral(user_id)
        if referrer_id:
            # Пользователь пришел по реферальной ссылке
            reward_amount = await db.get_referral_reward_amount()
            success = await db.create_referral(referrer_id, user_id, reward_amount)
            
            if success:
                # Уведомляем реферера о начислении награды
                try:
                    referrer_stats = await db.get_referral_statistics(referrer_id)
                    notification_text = f"🎉 <b>Новый реферал!</b>\n\n"
                    notification_text += f"Пользователь подписался на каналы по вашей реферальной ссылке!\n\n"
                    notification_text += f"💰 Вам начислено: <b>{reward_amount}</b> доната\n"
                    notification_text += f"📊 Всего рефералов: <b>{referrer_stats['total_referrals']}</b>\n"
                    notification_text += f"💵 Всего заработано: <b>{referrer_stats['total_rewards']}</b> доната"
                    
                    await callback.bot.send_message(
                        chat_id=referrer_id,
                        text=notification_text,
                        parse_mode="HTML"
                    )
                except Exception as e:
                    logger.error(f"Ошибка при отправке уведомления рефереру {referrer_id}: {e}")
        
        # Показываем главное меню
        user_name = callback.from_user.first_name or callback.from_user.username or "друг"
        welcome_text = f"👋 Привет, <b>{user_name}</b>!\n\n"
        welcome_text += "🎮 Добро пожаловать в <b>BLACK HELPER</b>!\n\n"
        welcome_text += "💬 Чем могу тебе помочь сегодня?"
        
        await callback.message.answer(
            welcome_text,
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        # Пользователь не подписан на некоторые каналы
        await callback.answer("❌ Вы не подписаны на все каналы", show_alert=True)
        
        # Обновляем сообщение с актуальным списком каналов
        from keyboards import get_subscription_keyboard
        text = "⚠️ <b>Требуется подписка</b>\n\n"
        text += "Для использования бота необходимо подписаться на следующие каналы:\n\n"
        
        for channel in missing_channels:
            channel_name = channel.get('channel_title') or channel.get('channel_username') or channel.get('channel_id')
            text += f"📢 {channel_name}\n"
        
        text += "\nПосле подписки нажмите кнопку '✅ Проверить подписки'"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_subscription_keyboard(missing_channels)
        )


async def check_subscription_before_action(handler, event, data):
    """Middleware для проверки подписки перед обработкой сообщений и callback"""
    # Пропускаем проверку для админов
    user_id = None
    bot = None
    
    if isinstance(event, Message):
        user_id = event.from_user.id
        bot = event.bot
    elif isinstance(event, CallbackQuery):
        user_id = event.from_user.id
        bot = event.bot
    
    if user_id and user_id in ADMIN_IDS:
        return await handler(event, data)
    
    if user_id and bot:
        is_subscribed, missing_channels = await check_user_subscription(bot, user_id)
        
        if not is_subscribed:
            # Показываем сообщение о необходимости подписки
            from keyboards import get_subscription_keyboard
            text = "⚠️ <b>Требуется подписка</b>\n\n"
            text += "Донат в нашем боте бесплатный, поэтому чтоб немного помочь нам, пожалуйста, подпишись на эти каналы:\n\n"
            
            for channel in missing_channels:
                channel_name = channel.get('channel_title') or channel.get('channel_username') or channel.get('channel_id')
                text += f"📢 {channel_name}\n"
            
            text += "\nПосле подписки нажмите кнопку '✅ Проверить подписки'"
            
            if isinstance(event, Message):
                await event.answer(text, parse_mode="HTML", reply_markup=get_subscription_keyboard(missing_channels))
            elif isinstance(event, CallbackQuery):
                await event.message.answer(text, parse_mode="HTML", reply_markup=get_subscription_keyboard(missing_channels))
                await event.answer()
            return
    
    return await handler(event, data)


@router.message(F.text == "🏢 Бизнесы")
async def business_menu_start(message: Message):
    """Обработчик кнопки 'Бизнесы' - показывает подменю"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} выбрал 'Бизнесы'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "business_menu"
    )
    
    try:
        await message.answer(
            "🏢 <b>Бизнесы</b>\n\nВыберите действие:",
            parse_mode="HTML",
            reply_markup=get_business_menu_keyboard()
        )
        logger.info(f"Меню бизнесов отправлено пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при показе меню бизнесов: {e}", exc_info=True)


@router.callback_query(F.data == "business_info_start")
async def business_info_start_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик callback 'Узнать финку бизнеса'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(callback, callback.message.bot, callback.from_user.id):
        return
    
    logger.info(f"Пользователь {callback.from_user.id} выбрал 'Узнать финку бизнеса'")
    
    # Обновляем статистику
    await update_user_activity(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.first_name,
        callback.from_user.last_name,
        "business_info"
    )
    
    try:
        await state.set_state(BusinessStates.choosing_business_type)
        await callback.message.edit_text(
            "Выберите тип бизнеса:",
            reply_markup=get_business_type_keyboard()
        )
        await callback.answer()
        logger.info(f"Меню выбора типа бизнеса отправлено пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при показе меню выбора типа бизнеса: {e}", exc_info=True)
        await callback.answer("❌ Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "business_locations_show")
async def show_business_locations_callback(callback: CallbackQuery):
    """Обработчик callback 'Расположение бизнесов'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(callback, callback.message.bot, callback.from_user.id):
        return
    
    logger.info(f"Пользователь {callback.from_user.id} запросил расположение бизнесов")
    
    # Обновляем статистику
    await update_user_activity(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.first_name,
        callback.from_user.last_name,
        "business_locations"
    )
    
    try:
        locations_text = await db.get_business_locations()
        
        if not locations_text or not locations_text.strip():
            await callback.message.edit_text(
                "📍 <b>Расположение бизнесов</b>\n\n"
                "Информация о расположении бизнесов пока не добавлена.",
                parse_mode="HTML",
                reply_markup=get_back_to_business_menu_keyboard()
            )
        else:
            # Разбиваем длинное сообщение на части, если необходимо
            MAX_MESSAGE_LENGTH = 4000
            if len(locations_text) <= MAX_MESSAGE_LENGTH:
                await callback.message.edit_text(
                    f"📍 <b>Расположение бизнесов</b>\n\n{locations_text}",
                    parse_mode="HTML",
                    reply_markup=get_back_to_business_menu_keyboard()
                )
            else:
                # Разбиваем на части
                parts = []
                current_part = f"📍 <b>Расположение бизнесов</b>\n\n"
                for line in locations_text.split('\n'):
                    if len(current_part) + len(line) + 1 > MAX_MESSAGE_LENGTH:
                        parts.append(current_part)
                        current_part = line + '\n'
                    else:
                        current_part += line + '\n'
                if current_part:
                    parts.append(current_part)
                
                # Отправляем все части
                for i, part in enumerate(parts):
                    if i == 0:
                        # Первая часть - редактируем сообщение
                        await callback.message.edit_text(
                            part, 
                            parse_mode="HTML",
                            reply_markup=get_back_to_business_menu_keyboard() if len(parts) == 1 else None
                        )
                    elif i == len(parts) - 1:
                        # Последняя часть - отправляем новое сообщение с клавиатурой
                        await callback.message.answer(
                            part, 
                            parse_mode="HTML",
                            reply_markup=get_back_to_business_menu_keyboard()
                        )
                    else:
                        # Промежуточные части - отправляем без клавиатуры
                        await callback.message.answer(part, parse_mode="HTML")
        
        await callback.answer()
        logger.info(f"Расположение бизнесов отправлено пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при получении расположения бизнесов: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка при получении информации о расположении бизнесов.",
            reply_markup=get_back_to_business_menu_keyboard()
        )
        await callback.answer("❌ Произошла ошибка", show_alert=True)


@router.message(F.text == "🎁 Розыгрыши")
async def show_giveaways(message: Message):
    """Обработчик кнопки 'Розыгрыши'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} открыл розыгрыши")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "giveaways"
    )
    
    try:
        giveaways = await db.get_active_giveaways()
        
        if not giveaways:
            await message.answer(
                "🎁 <b>Розыгрыши</b>\n\n"
                "Сейчас нет активных розыгрышей.",
                parse_mode="HTML",
                reply_markup=get_main_menu_keyboard()
            )
            return
        
        giveaways_count = len(giveaways)
        
        # Если розыгрыш один - показываем его сразу
        if giveaways_count == 1:
            giveaway = giveaways[0]
            participants_count = giveaway.get('participants_count', 0) or 0
            user_id = message.from_user.id
            
            # Проверяем, участвует ли уже пользователь
            is_participant = await db.is_user_participant(giveaway['id'], user_id)
            
            text = "🎁 <b>Розыгрыш</b>\n\n"
            text += f"<b>{giveaway['title']}</b>\n\n"
            text += f"{giveaway['text']}\n\n"
            text += f"👥 Участников: <b>{participants_count}</b>\n"
            text += f"🏆 Победителей: <b>{giveaway.get('winners_count', 1)}</b>\n"
            
            buttons = []
            if is_participant:
                buttons.append([InlineKeyboardButton(
                    text="✅ Вы участвуете",
                    callback_data=f"giveaway_joined:{giveaway['id']}"
                )])
            else:
                buttons.append([InlineKeyboardButton(
                    text="🥳 Участвовать",
                    callback_data=f"giveaway_join:{giveaway['id']}"
                )])
            
            buttons.append([InlineKeyboardButton(
                text="◀️ Назад в главное меню",
                callback_data="back_to_main"
            )])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
            await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
        
        # Если розыгрышей несколько - показываем список кнопок
        else:
            text = f"🎁 <b>Розыгрыши</b>\n\n"
            text += f"Сейчас проходит <b>{giveaways_count}</b> активных розыгрыша.\n\n"
            text += "Выберите розыгрыш для просмотра:"
            
            buttons = []
            for giveaway in giveaways:
                participants_count = giveaway.get('participants_count', 0) or 0
                # Ограничиваем длину названия для кнопки (максимум 40 символов)
                title = giveaway['title']
                if len(title) > 40:
                    title = title[:37] + "..."
                
                buttons.append([InlineKeyboardButton(
                    text=f"🎁 {title} ({participants_count} чел.)",
                    callback_data=f"giveaway_view:{giveaway['id']}"
                )])
            
            buttons.append([InlineKeyboardButton(
                text="◀️ Назад в главное меню",
                callback_data="back_to_main"
            )])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
            await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
        
        logger.info(f"Розыгрыши отправлены пользователю {message.from_user.id} (количество: {giveaways_count})")
    except Exception as e:
        logger.error(f"Ошибка при получении розыгрышей: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при получении розыгрышей.",
            reply_markup=get_main_menu_keyboard()
        )


@router.callback_query(F.data.startswith("giveaway_view:"))
async def view_giveaway(callback: CallbackQuery):
    """Обработчик просмотра конкретного розыгрыша"""
    try:
        giveaway_id = int(callback.data.split(":")[1])
        user_id = callback.from_user.id
        
        logger.info(f"Пользователь {user_id} просматривает розыгрыш {giveaway_id}")
        
        # Получаем информацию о розыгрыше
        giveaway = await db.get_giveaway_by_id(giveaway_id)
        
        if not giveaway:
            await callback.answer("❌ Розыгрыш не найден!", show_alert=True)
            return
        
        if not giveaway.get('is_active'):
            await callback.answer("❌ Розыгрыш уже завершен!", show_alert=True)
            return
        
        participants_count = giveaway.get('participants_count', 0) or 0
        
        # Проверяем, участвует ли уже пользователь
        is_participant = await db.is_user_participant(giveaway_id, user_id)
        
        text = "🎁 <b>Розыгрыш</b>\n\n"
        text += f"<b>{giveaway['title']}</b>\n\n"
        text += f"{giveaway['text']}\n\n"
        text += f"👥 Участников: <b>{participants_count}</b>\n"
        text += f"🏆 Победителей: <b>{giveaway.get('winners_count', 1)}</b>\n"
        
        if giveaway.get('required_channel_id'):
            channels = await db.get_required_channels(active_only=False)
            channel_name = giveaway['required_channel_id']
            for ch in channels:
                if ch['channel_id'] == giveaway['required_channel_id']:
                    channel_name = ch.get('channel_title') or ch.get('channel_username') or giveaway['required_channel_id']
                    break
            text += f"\n📢 Требуется подписка на канал: <b>{channel_name}</b>"
        
        buttons = []
        if is_participant:
            buttons.append([InlineKeyboardButton(
                text="✅ Вы участвуете",
                callback_data=f"giveaway_joined:{giveaway_id}"
            )])
        else:
            buttons.append([InlineKeyboardButton(
                text="🥳 Участвовать",
                callback_data=f"giveaway_join:{giveaway_id}"
            )])
        
        buttons.append([InlineKeyboardButton(
            text="◀️ Назад к списку розыгрышей",
            callback_data="back_to_giveaways"
        )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        
        try:
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
        except Exception as e:
            logger.warning(f"Не удалось обновить сообщение: {e}")
            await callback.answer()
            await callback.message.answer(text, parse_mode="HTML", reply_markup=keyboard)
        
    except ValueError as e:
        logger.error(f"Ошибка парсинга giveaway_id из callback_data '{callback.data}': {e}")
        await callback.answer("Ошибка данных", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при просмотре розыгрыша: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("giveaway_join:"))
async def join_giveaway(callback: CallbackQuery):
    """Обработчик кнопки 'Участвовать' в розыгрыше"""
    try:
        giveaway_id = int(callback.data.split(":")[1])
        user_id = callback.from_user.id
        
        logger.info(f"Пользователь {user_id} пытается присоединиться к розыгрышу {giveaway_id}")
        
        # Получаем информацию о розыгрыше
        giveaway = await db.get_giveaway_by_id(giveaway_id)
        
        if not giveaway:
            await callback.answer("❌ Розыгрыш не найден!", show_alert=True)
            return
        
        if not giveaway.get('is_active'):
            await callback.answer("❌ Розыгрыш уже завершен!", show_alert=True)
            return
        
        # Проверяем, не участвует ли уже пользователь
        if await db.is_user_participant(giveaway_id, user_id):
            await callback.answer("✅ Вы уже участвуете в этом розыгрыше!", show_alert=True)
            return
        
        # Проверяем подписку на требуемый канал, если он указан
        if giveaway.get('required_channel_id'):
            channel_id = giveaway['required_channel_id']
            logger.info(f"Проверка подписки на канал розыгрыша: {channel_id} для пользователя {user_id}")
            
            # Пытаемся получить информацию о канале из списка обязательных (для отображения названия)
            channels = await db.get_required_channels(active_only=False)
            channel_name = channel_id  # По умолчанию используем ID
            
            for ch in channels:
                if ch['channel_id'] == channel_id:
                    channel_name = ch.get('channel_title') or ch.get('channel_username') or channel_id
                    break
            
            # Проверяем подписку на этот канал (независимо от того, есть ли он в списке обязательных)
            try:
                # Определяем chat_id для проверки
                chat_id = channel_id
                if channel_id.startswith('@'):
                    chat_id = channel_id
                elif channel_id.startswith('-100') or channel_id.startswith('-'):
                    chat_id = int(channel_id)
                else:
                    try:
                        chat_id = int(channel_id)
                    except ValueError:
                        chat_id = channel_id
                
                logger.info(f"Проверяю подписку: chat_id={chat_id}, user_id={user_id}")
                
                # Проверяем подписку
                member = await callback.bot.get_chat_member(chat_id=chat_id, user_id=user_id)
                
                logger.info(f"Статус подписки пользователя {user_id} на канал {chat_id}: {member.status}")
                
                if member.status in ['left', 'kicked']:
                    # Формируем ссылку на канал
                    channel_link = None
                    
                    if channel_id.startswith('@'):
                        # Если это username канала
                        channel_link = f"https://t.me/{channel_id[1:]}"
                    elif channel_id.startswith('-100'):
                        # Для числовых ID каналов формата -1001234567890
                        channel_num = channel_id.replace('-100', '')
                        channel_link = f"https://t.me/c/{channel_num}"
                    elif channel_id.startswith('-'):
                        # Для других отрицательных ID
                        channel_num = channel_id.lstrip('-')
                        channel_link = f"https://t.me/c/{channel_num}"
                    else:
                        # Пытаемся использовать как username
                        channel_link = f"https://t.me/{channel_id}"
                    
                    # Создаем клавиатуру с кнопкой подписки
                    keyboard_buttons = []
                    keyboard_buttons.append([InlineKeyboardButton(
                        text=f"📢 Подписаться на {channel_name}",
                        url=channel_link
                    )])
                    
                    keyboard_buttons.append([InlineKeyboardButton(
                        text="✅ Проверить подписку",
                        callback_data=f"giveaway_check_sub:{giveaway_id}"
                    )])
                    
                    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
                    
                    await callback.answer()  # Закрываем всплывающее окно
                    await callback.message.answer(
                        f"⚠️ <b>Требуется подписка</b>\n\n"
                        f"Для участия в розыгрыше необходимо подписаться на канал: <b>{channel_name}</b>\n\n"
                        f"После подписки нажмите кнопку '✅ Проверить подписку'",
                        parse_mode="HTML",
                        reply_markup=keyboard
                    )
                    return
            except Exception as e:
                logger.error(f"Ошибка при проверке подписки на канал {channel_id}: {e}", exc_info=True)
                # Если не можем проверить (бот не админ, канал не найден и т.д.), блокируем участие
                await callback.answer()  # Закрываем всплывающее окно
                await callback.message.answer(
                    f"⚠️ <b>Ошибка проверки подписки</b>\n\n"
                    f"Не удалось проверить подписку на канал: <b>{channel_name}</b>\n\n"
                    f"Убедитесь, что бот добавлен администратором канала.",
                    parse_mode="HTML"
                )
                return
        
        # Добавляем участника
        success = await db.add_giveaway_participant(giveaway_id, user_id)
        
        if success:
            # Обновляем статистику
            await update_user_activity(
                user_id,
                callback.from_user.username,
                callback.from_user.first_name,
                callback.from_user.last_name,
                "giveaway_join"
            )
            
            await callback.answer("✅ Вы успешно присоединились к розыгрышу!", show_alert=True)
            
            # Обновляем сообщение с новым количеством участников
            giveaway = await db.get_giveaway_by_id(giveaway_id)
            participants_count = giveaway.get('participants_count', 0) or 0
            
            # Проверяем, сколько всего активных розыгрышей
            all_giveaways = await db.get_active_giveaways()
            giveaways_count = len(all_giveaways)
            
            text = "🎁 <b>Розыгрыш</b>\n\n"
            text += f"<b>{giveaway['title']}</b>\n\n"
            text += f"{giveaway['text']}\n\n"
            text += f"👥 Участников: <b>{participants_count}</b>\n"
            text += f"🏆 Победителей: <b>{giveaway.get('winners_count', 1)}</b>\n"
            
            if giveaway.get('required_channel_id'):
                channels = await db.get_required_channels(active_only=False)
                channel_name = giveaway['required_channel_id']
                for ch in channels:
                    if ch['channel_id'] == giveaway['required_channel_id']:
                        channel_name = ch.get('channel_title') or ch.get('channel_username') or giveaway['required_channel_id']
                        break
                text += f"\n📢 Требуется подписка на канал: <b>{channel_name}</b>"
            
            buttons = []
            buttons.append([InlineKeyboardButton(
                text="✅ Вы участвуете",
                callback_data=f"giveaway_joined:{giveaway_id}"
            )])
            
            # Если розыгрышей несколько, показываем кнопку "Назад к списку", иначе "Назад в главное меню"
            if giveaways_count > 1:
                buttons.append([InlineKeyboardButton(
                    text="◀️ Назад к списку розыгрышей",
                    callback_data="back_to_giveaways"
                )])
            else:
                buttons.append([InlineKeyboardButton(
                    text="◀️ Назад в главное меню",
                    callback_data="back_to_main"
                )])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
            
            try:
                await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
            except:
                pass  # Если не удалось обновить, ничего страшного
        else:
            await callback.answer("❌ Ошибка при добавлении в розыгрыш!", show_alert=True)
            
    except ValueError as e:
        logger.error(f"Ошибка парсинга giveaway_id из callback_data '{callback.data}': {e}")
        await callback.answer("Ошибка данных", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при присоединении к розыгрышу: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("giveaway_joined:"))
async def giveaway_joined_callback(callback: CallbackQuery):
    """Обработчик для кнопки 'Вы участвуете'"""
    await callback.answer("✅ Вы уже участвуете в этом розыгрыше!", show_alert=True)


@router.callback_query(F.data.startswith("giveaway_check_sub:"))
async def giveaway_check_subscription(callback: CallbackQuery):
    """Проверка подписки после нажатия кнопки 'Проверить подписку'"""
    try:
        giveaway_id = int(callback.data.split(":")[1])
        user_id = callback.from_user.id
        
        # Получаем информацию о розыгрыше
        giveaway = await db.get_giveaway_by_id(giveaway_id)
        
        if not giveaway:
            await callback.answer("❌ Розыгрыш не найден!", show_alert=True)
            return
        
        if not giveaway.get('is_active'):
            await callback.answer("❌ Розыгрыш уже завершен!", show_alert=True)
            return
        
        # Проверяем подписку на требуемый канал
        if giveaway.get('required_channel_id'):
            channel_id = giveaway['required_channel_id']
            
            # Получаем название канала
            channels = await db.get_required_channels(active_only=False)
            channel_name = channel_id
            for ch in channels:
                if ch['channel_id'] == channel_id:
                    channel_name = ch.get('channel_title') or ch.get('channel_username') or channel_id
                    break
            
            # Проверяем подписку
            try:
                chat_id = channel_id
                if channel_id.startswith('@'):
                    chat_id = channel_id
                elif channel_id.startswith('-100') or channel_id.startswith('-'):
                    chat_id = int(channel_id)
                else:
                    try:
                        chat_id = int(channel_id)
                    except ValueError:
                        chat_id = channel_id
                
                member = await callback.bot.get_chat_member(chat_id=chat_id, user_id=user_id)
                
                if member.status in ['left', 'kicked']:
                    await callback.answer("❌ Вы еще не подписаны на канал!", show_alert=True)
                    return
                
                # Пользователь подписан, добавляем в розыгрыш
                if await db.is_user_participant(giveaway_id, user_id):
                    await callback.answer("✅ Вы уже участвуете в этом розыгрыше!", show_alert=True)
                    return
                
                success = await db.add_giveaway_participant(giveaway_id, user_id)
                
                if success:
                    await update_user_activity(
                        user_id,
                        callback.from_user.username,
                        callback.from_user.first_name,
                        callback.from_user.last_name,
                        "giveaway_join"
                    )
                    
                    await callback.answer("✅ Вы успешно присоединились к розыгрышу!", show_alert=True)
                    
                    # Обновляем сообщение с новым количеством участников
                    giveaway = await db.get_giveaway_by_id(giveaway_id)
                    participants_count = giveaway.get('participants_count', 0) or 0
                    
                    # Проверяем, сколько всего активных розыгрышей
                    all_giveaways = await db.get_active_giveaways()
                    giveaways_count = len(all_giveaways)
                    
                    text = "🎁 <b>Розыгрыш</b>\n\n"
                    text += f"<b>{giveaway['title']}</b>\n\n"
                    text += f"{giveaway['text']}\n\n"
                    text += f"👥 Участников: <b>{participants_count}</b>\n"
                    text += f"🏆 Победителей: <b>{giveaway.get('winners_count', 1)}</b>\n"
                    
                    if giveaway.get('required_channel_id'):
                        channels = await db.get_required_channels(active_only=False)
                        channel_name = giveaway['required_channel_id']
                        for ch in channels:
                            if ch['channel_id'] == giveaway['required_channel_id']:
                                channel_name = ch.get('channel_title') or ch.get('channel_username') or giveaway['required_channel_id']
                                break
                        text += f"\n📢 Требуется подписка на канал: <b>{channel_name}</b>"
                    
                    buttons = []
                    buttons.append([InlineKeyboardButton(
                        text="✅ Вы участвуете",
                        callback_data=f"giveaway_joined:{giveaway_id}"
                    )])
                    
                    # Если розыгрышей несколько, показываем кнопку "Назад к списку", иначе "Назад в главное меню"
                    if giveaways_count > 1:
                        buttons.append([InlineKeyboardButton(
                            text="◀️ Назад к списку розыгрышей",
                            callback_data="back_to_giveaways"
                        )])
                    else:
                        buttons.append([InlineKeyboardButton(
                            text="◀️ Назад в главное меню",
                            callback_data="back_to_main"
                        )])
                    
                    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
                    
                    try:
                        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
                    except:
                        pass
                else:
                    await callback.answer("❌ Ошибка при добавлении в розыгрыш!", show_alert=True)
            except Exception as e:
                logger.error(f"Ошибка при проверке подписки: {e}", exc_info=True)
                await callback.answer("❌ Ошибка при проверке подписки!", show_alert=True)
        else:
            await callback.answer("❌ В этом розыгрыше нет требования подписки!", show_alert=True)
            
    except ValueError as e:
        logger.error(f"Ошибка парсинга giveaway_id: {e}")
        await callback.answer("Ошибка данных", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при проверке подписки для розыгрыша: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.message(F.text == "🔧 Разное")
async def show_misc_menu(message: Message):
    """Обработчик кнопки 'Разное'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} открыл меню 'Разное'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "misc_menu"
    )
    
    try:
        # Проверяем, является ли пользователь админом
        is_admin = message.from_user.id in ADMIN_IDS
        
        await message.answer(
            "🔧 <b>Разное</b>\n\n"
            "Выберите нужную функцию:",
            parse_mode="HTML",
            reply_markup=get_misc_menu_keyboard(is_admin=is_admin)
        )
        logger.info(f"Меню 'Разное' отправлено пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при открытии меню 'Разное': {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при открытии меню.",
            reply_markup=get_main_menu_keyboard()
        )


@router.callback_query(F.data == "misc_commands")
async def show_commands_menu(callback: CallbackQuery, state: FSMContext):
    """Обработчик кнопки 'Команды' в меню Разное - сразу запускает поиск"""
    logger.info(f"Пользователь {callback.from_user.id} открыл меню 'Команды'")
    
    try:
        await state.set_state(CommandStates.waiting_for_command_search)
        await callback.message.edit_text(
            "🔍 <b>Поиск команды</b>\n\n"
            "Введите ключевые слова для поиска команды.\n\n"
            "Например:\n"
            "• помощь\n"
            "• дом\n"
            "• машина\n"
            "• бизнес\n"
            "• телефон\n\n"
            "Или введите название команды целиком: /help",
            parse_mode="HTML",
            reply_markup=get_back_to_commands_keyboard()
        )
        await callback.answer()
        logger.info(f"Поиск команд запущен для пользователя {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при открытии меню 'Команды': {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "command_search_start")
async def start_command_search(callback: CallbackQuery, state: FSMContext):
    """Начать поиск команды"""
    logger.info(f"Пользователь {callback.from_user.id} начал поиск команды")
    
    try:
        await state.set_state(CommandStates.waiting_for_command_search)
        await callback.message.edit_text(
            "🔍 <b>Поиск команды</b>\n\n"
            "Введите ключевые слова для поиска команды.\n\n"
            "Например:\n"
            "• помощь\n"
            "• дом\n"
            "• машина\n"
            "• бизнес\n"
            "• телефон\n\n"
            "Или введите название команды целиком: /help",
            parse_mode="HTML",
            reply_markup=get_back_to_commands_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при запуске поиска команды: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.message(CommandStates.waiting_for_command_search)
async def search_command(message: Message, state: FSMContext):
    """Обработчик поиска команды"""
    logger.info(f"Пользователь {message.from_user.id} ищет команду: {message.text}")
    
    try:
        search_query = message.text.strip()
        
        if not search_query:
            await message.answer(
                "❌ Пожалуйста, введите ключевые слова для поиска.",
                reply_markup=get_back_to_commands_keyboard()
            )
            return
        
        # Выполняем поиск
        results = await db.search_commands(search_query)
        
        if not results:
            await message.answer(
                f"❌ Команды по запросу <b>«{search_query}»</b> не найдены.\n\n"
                "Попробуйте использовать другие ключевые слова или название команды.",
                parse_mode="HTML",
                reply_markup=get_back_to_commands_keyboard()
            )
            return
        
        # Формируем сообщение с результатами
        MAX_MESSAGE_LENGTH = 4000
        current_message = f"🔍 <b>Результаты поиска:</b> «{search_query}»\n\n"
        
        # Группируем результаты по категориям
        categories = {}
        for cmd in results:
            category = cmd.get('category', 'ПРОЧЕЕ')
            if category not in categories:
                categories[category] = []
            categories[category].append(cmd)
        
        messages = [current_message]
        
        for category, commands in categories.items():
            category_text = f"\n📌 <b>{category}</b>\n\n"
            
            for cmd in commands:
                command_text = cmd.get('command', '')
                description = cmd.get('description', '')
                keywords = cmd.get('keywords', '')
                
                cmd_line = f"<code>{command_text}</code>\n"
                cmd_line += f"{description}\n"
                
                if keywords:
                    cmd_line += f"<i>Ключевые слова: {keywords}</i>\n"
                
                cmd_line += "\n"
                
                # Проверяем, поместится ли команда в текущее сообщение
                if len(messages[-1]) + len(category_text) + len(cmd_line) > MAX_MESSAGE_LENGTH:
                    # Если не помещается, создаем новое сообщение
                    messages.append(f"🔍 <b>Результаты поиска:</b> «{search_query}» (продолжение)\n\n")
                    messages[-1] += category_text + cmd_line
                else:
                    # Добавляем категорию, если это первая команда в категории
                    if category_text not in messages[-1]:
                        messages[-1] += category_text
                    messages[-1] += cmd_line
        
        # Отправляем все сообщения
        for i, msg_text in enumerate(messages):
            if i == len(messages) - 1:
                # Последнее сообщение - добавляем клавиатуру
                await message.answer(
                    msg_text,
                    parse_mode="HTML",
                    reply_markup=get_back_to_commands_keyboard()
                )
            else:
                await message.answer(msg_text, parse_mode="HTML")
        
        await state.clear()
        logger.info(f"Найдено команд: {len(results)} для запроса '{search_query}'")
        
    except Exception as e:
        logger.error(f"Ошибка при поиске команды: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при поиске команды.",
            reply_markup=get_back_to_commands_keyboard()
        )


@router.callback_query(F.data == "misc_exp_table")
async def show_exp_table(callback: CallbackQuery):
    """Обработчик кнопки 'Таблица опыта' в меню Разное"""
    logger.info(f"Пользователь {callback.from_user.id} запросил таблицу опыта")
    
    try:
        # Формируем текст таблицы опыта
        exp_text = "📊 <b>Таблица опыта</b>\n\n"
        exp_text += "🎮 Система уровней и опыта в BLACK RUSSIA\n\n"
        
        # Данные уровней
        levels_data = [
            (1, 0, 0, "🌟"),
            (2, 8, 8, "⭐"),
            (3, 12, 20, "⭐"),
            (4, 16, 36, "⭐"),
            (5, 20, 56, "⭐"),
            (6, 24, 80, "⭐"),
            (7, 28, 108, "⭐"),
            (8, 32, 140, "⭐"),
            (9, 36, 176, "⭐"),
            (10, 40, 216, "⭐"),
            (11, 44, 260, "⭐"),
            (12, 48, 308, "⭐"),
            (13, 52, 360, "⭐"),
            (14, 56, 416, "⭐"),
            (15, 60, 476, "⭐"),
            (16, 64, 540, "⭐"),
            (17, 68, 608, "⭐"),
            (18, 72, 680, "⭐"),
            (19, 76, 756, "⭐"),
            (20, 80, 836, "⭐"),
            (21, 84, 920, "💎"),
            (22, 88, 1008, "💎"),
            (23, 92, 1100, "💎"),
            (24, 96, 1196, "💎"),
            (25, 100, 1296, "💎"),
            (26, 104, 1400, "💎"),
            (27, 108, 1508, "💎"),
            (28, 112, 1620, "💎"),
            (29, 116, 1736, "💎"),
            (30, 120, 1856, "💎"),
            (31, 124, 1980, "💎"),
            (32, 128, 2108, "💎"),
            (33, 132, 2240, "💎"),
            (34, 136, 2376, "💎"),
            (35, 140, 2516, "💎"),
            (36, 144, 2660, "💎"),
            (37, 148, 2880, "💎"),
            (38, 152, 2960, "💎"),
            (39, 156, 3116, "💎"),
            (40, 160, 3276, "💎"),
            (41, 164, 3440, "💎"),
            (42, 168, 3608, "💎"),
            (43, 172, 3780, "💎"),
            (44, 176, 3956, "💎"),
            (45, 180, 4136, "💎"),
            (46, 184, 4320, "💎"),
            (47, 188, 4508, "💎"),
            (48, 192, 4700, "💎"),
            (49, 196, 4896, "💎"),
            (50, 200, 5096, "💎"),
            (51, 204, 5300, "💎"),
            (52, 208, 5508, "💎"),
            (53, 212, 5720, "💎"),
            (54, 216, 5936, "💎"),
            (55, 220, 6156, "💎"),
            (56, 224, 6380, "💎"),
            (57, 228, 6608, "💎"),
            (58, 232, 6840, "💎"),
            (59, 236, 7076, "💎"),
            (60, 240, 7316, "💎"),
            (61, 244, 7560, "💎"),
            (62, 248, 7808, "💎"),
            (63, 252, 8060, "💎"),
            (64, 256, 8316, "💎"),
            (65, 260, 8576, "💎"),
            (66, 264, 8840, "💎"),
            (67, 268, 9108, "💎"),
            (68, 272, 9380, "💎"),
            (69, 276, 9656, "💎"),
            (70, 280, 9936, "💎"),
            (71, 284, 10220, "💎"),
        ]
        
        # Формируем строки таблицы
        MAX_MESSAGE_LENGTH = 4000
        messages = [exp_text]
        
        for level, exp_to_level, total_exp, emoji in levels_data:
            if level == 1:
                line = f"{emoji} <b>{level} уровень</b> — получается сразу;\n"
            else:
                line = f"{emoji} <b>{level} уровень</b> — {exp_to_level} exp до получения уровня, {total_exp} всего;\n"
            
            # Проверяем, поместится ли строка в текущее сообщение
            if len(messages[-1]) + len(line) > MAX_MESSAGE_LENGTH:
                messages.append("📊 <b>Таблица опыта</b> (продолжение)\n\n")
            
            messages[-1] += line
        
        # Отправляем все сообщения
        for i, msg_text in enumerate(messages):
            if i == 0:
                # Первое сообщение - редактируем исходное сообщение
                await callback.message.edit_text(
                    msg_text,
                    parse_mode="HTML"
                )
            elif i == len(messages) - 1:
                # Последнее сообщение - добавляем клавиатуру
                await callback.message.answer(
                    msg_text,
                    parse_mode="HTML",
                    reply_markup=get_misc_menu_keyboard()
                )
            else:
                await callback.message.answer(msg_text, parse_mode="HTML")
        
        await callback.answer()
        logger.info(f"Таблица опыта отправлена пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при отправке таблицы опыта: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "misc_rp_terms")
async def show_rp_terms(callback: CallbackQuery):
    """Обработчик кнопки 'РП-Термины' в меню Разное"""
    logger.info(f"Пользователь {callback.from_user.id} запросил РП-термины")
    
    try:
        # Формируем текст с РП-терминами
        terms_text = "📖 <b>РП-Термины</b>\n\n"
        terms_text += "🎭 Основные термины ролевой игры в BLACK RUSSIA\n\n"
        
        # Список терминов
        terms = [
            ("DM [DeathMach]", "Убийство без причины"),
            ("DB [DriveBy]", "Убийство машиной или из машины"),
            ("SK [SpawnKill]", "Спавн килл, т.е при спавне, появлении"),
            ("RP [RolePlay]", "Это тогда когда вы отыгрываете свою роль по РП"),
            ("ЗЗ [GreenZone]", "Зелёная зона"),
            ("БХ [BunnyHop]", "Бег с прыжком"),
            ("УК [UK]", "Уголовный кодекс"),
            ("АК [АК]", "Академический кодекс"),
            ("ГМ [GodMood]", "Режим Бога"),
            ("ПГ [PowerGaming]", "Изображения из себя героя, на пример - 1 без оружия Против 5 людей у которых оно есть"),
            ("MG [MetaGaming]", "Рассказы из реальной жизни в игровой чат"),
            ("TK [TeamKill]", "Убийство своих союзников, Например: вы состоите в в организации ГИБДД и вы убиваете своего напарника/сотрудника"),
            ("Транслит [privet]", "На пример когда человек пишет Русские слова АНГЛ буквами на пример poka privet и.т.д"),
            ("ЦК", "РП убийство [запрещено на сервере]"),
            ("ФР [ФР]", "Баг с быстрой перезарядкой"),
            ("ФМ [ФМ]", "Баг с быстрым перемещением"),
            ("ФФ [Френдли Фаер]", "Нанесение урона по своим"),
            ("СХ [SpeedHack]", "Чит на быстрое передвижение"),
            ("ПК [PlayerKill]", "Смерть игрока"),
            ("ТП [Teleport]", "Телепортация"),
            ("УРП", "Уход от рп"),
            ("ТДМ [MassDm]", "Массовый ДМ, убийство большое количество игроков без РП причины"),
            ("ФК [FastConnect]", "Фаст Коннект"),
            ("ЕПП [Езда по полям]", "Езда по полям"),
            ("ФЦК", "Фракционное РП убийство"),
        ]
        
        # РК термины (в трех видах)
        rk_terms = [
            ("РК [RK] [1]", "Возвращение на место где тебя убили"),
            ("RK [RevengeKill] [2]", "Убийство игрока за то что он убил тебя"),
            ("RK [RepeatKill] [3]", "Убийство одного и того же игрока 2+ раза"),
        ]
        
        # Формируем строки
        MAX_MESSAGE_LENGTH = 4000
        messages = [terms_text]
        
        # Добавляем основные термины
        for i, (term, description) in enumerate(terms, 1):
            line = f"<b>{i}.</b> <code>{term}</code> — {description}\n\n"
            
            # Проверяем, поместится ли строка в текущее сообщение
            if len(messages[-1]) + len(line) > MAX_MESSAGE_LENGTH:
                messages.append("📖 <b>РП-Термины</b> (продолжение)\n\n")
            
            messages[-1] += line
        
        # Добавляем РК термины
        rk_section = "\n<b>РП Термины RK [в трёх видах]</b>\n\n"
        if len(messages[-1]) + len(rk_section) > MAX_MESSAGE_LENGTH:
            messages.append("📖 <b>РП-Термины</b> (продолжение)\n\n")
        messages[-1] += rk_section
        
        for i, (term, description) in enumerate(rk_terms, 1):
            line = f"<b>{i}.</b> <code>{term}</code> — {description}\n\n"
            
            if len(messages[-1]) + len(line) > MAX_MESSAGE_LENGTH:
                messages.append("📖 <b>РП-Термины</b> (продолжение)\n\n")
            
            messages[-1] += line
        
        # Отправляем все сообщения
        for i, msg_text in enumerate(messages):
            if i == 0:
                # Первое сообщение - редактируем исходное сообщение
                await callback.message.edit_text(
                    msg_text,
                    parse_mode="HTML"
                )
            elif i == len(messages) - 1:
                # Последнее сообщение - добавляем клавиатуру
                await callback.message.answer(
                    msg_text,
                    parse_mode="HTML",
                    reply_markup=get_misc_menu_keyboard()
                )
            else:
                await callback.message.answer(msg_text, parse_mode="HTML")
        
        await callback.answer()
        logger.info(f"РП-термины отправлены пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при отправке РП-терминов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


def get_total_exp_for_level(level: int) -> int:
    """Получить общее количество опыта для достижения уровня"""
    # Данные из таблицы опыта
    levels_data = {
        1: 0, 2: 8, 3: 20, 4: 36, 5: 56, 6: 80, 7: 108, 8: 140, 9: 176, 10: 216,
        11: 260, 12: 308, 13: 360, 14: 416, 15: 476, 16: 540, 17: 608, 18: 680, 19: 756, 20: 836,
        21: 920, 22: 1008, 23: 1100, 24: 1196, 25: 1296, 26: 1400, 27: 1508, 28: 1620, 29: 1736, 30: 1856,
        31: 1980, 32: 2108, 33: 2240, 34: 2376, 35: 2516, 36: 2660, 37: 2880, 38: 2960, 39: 3116, 40: 3276,
        41: 3440, 42: 3608, 43: 3780, 44: 3956, 45: 4136, 46: 4320, 47: 4508, 48: 4700, 49: 4896, 50: 5096,
        51: 5300, 52: 5508, 53: 5720, 54: 5936, 55: 6156, 56: 6380, 57: 6608, 58: 6840, 59: 7076, 60: 7316,
        61: 7560, 62: 7808, 63: 8060, 64: 8316, 65: 8576, 66: 8840, 67: 9108, 68: 9380, 69: 9656, 70: 9936,
        71: 10220
    }
    return levels_data.get(level, 0)


@router.callback_query(F.data == "misc_exp_calc")
async def start_exp_calc(callback: CallbackQuery, state: FSMContext):
    """Начать подсчет опыта"""
    logger.info(f"Пользователь {callback.from_user.id} начал подсчет опыта")
    
    try:
        await state.set_state(ExpCalcStates.waiting_for_current_level)
        await callback.message.edit_text(
            "🧮 <b>Подсчет опыта</b>\n\n"
            "Введите ваш текущий уровень (от 1 до 71):",
            parse_mode="HTML",
            reply_markup=get_cancel_exp_calc_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при запуске подсчета опыта: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.message(ExpCalcStates.waiting_for_current_level)
async def process_current_level(message: Message, state: FSMContext):
    """Обработка ввода текущего уровня"""
    try:
        level = int(message.text.strip())
        
        if level < 1 or level > 71:
            await message.answer(
                "❌ Уровень должен быть от 1 до 71. Введите корректное значение:",
                reply_markup=get_cancel_exp_calc_keyboard()
            )
            return
        
        await state.update_data(current_level=level)
        await state.set_state(ExpCalcStates.waiting_for_current_exp)
        
        await message.answer(
            f"✅ Текущий уровень: <b>{level}</b>\n\n"
            "Теперь введите ваше текущее количество опыта:",
            parse_mode="HTML",
            reply_markup=get_cancel_exp_calc_keyboard()
        )
    except ValueError:
        await message.answer(
            "❌ Пожалуйста, введите число от 1 до 71:",
            reply_markup=get_cancel_exp_calc_keyboard()
        )


@router.message(ExpCalcStates.waiting_for_current_exp)
async def process_current_exp(message: Message, state: FSMContext):
    """Обработка ввода текущего опыта"""
    try:
        exp = int(message.text.strip())
        
        if exp < 0:
            await message.answer(
                "❌ Опыт не может быть отрицательным. Введите корректное значение:",
                reply_markup=get_cancel_exp_calc_keyboard()
            )
            return
        
        data = await state.get_data()
        current_level = data.get('current_level')
        
        # Проверяем, не превышает ли опыт максимальный для текущего уровня
        max_exp_for_level = get_total_exp_for_level(current_level)
        if exp > max_exp_for_level:
            await message.answer(
                f"⚠️ Внимание: указанный опыт ({exp}) превышает максимальный для уровня {current_level} ({max_exp_for_level}).\n\n"
                "Продолжить с этим значением? Введите опыт еще раз для подтверждения:",
                reply_markup=get_cancel_exp_calc_keyboard()
            )
            return
        
        await state.update_data(current_exp=exp)
        await state.set_state(ExpCalcStates.waiting_for_target_level)
        
        await message.answer(
            f"✅ Текущий опыт: <b>{exp}</b>\n\n"
            "Теперь введите целевой уровень (от 1 до 71):",
            parse_mode="HTML",
            reply_markup=get_cancel_exp_calc_keyboard()
        )
    except ValueError:
        await message.answer(
            "❌ Пожалуйста, введите число:",
            reply_markup=get_cancel_exp_calc_keyboard()
        )


@router.message(ExpCalcStates.waiting_for_target_level)
async def process_target_level(message: Message, state: FSMContext):
    """Обработка ввода целевого уровня"""
    try:
        target_level = int(message.text.strip())
        
        if target_level < 1 or target_level > 71:
            await message.answer(
                "❌ Уровень должен быть от 1 до 71. Введите корректное значение:",
                reply_markup=get_cancel_exp_calc_keyboard()
            )
            return
        
        data = await state.get_data()
        current_level = data.get('current_level')
        
        if target_level <= current_level:
            await message.answer(
                f"❌ Целевой уровень должен быть больше текущего ({current_level}). Введите корректное значение:",
                reply_markup=get_cancel_exp_calc_keyboard()
            )
            return
        
        await state.update_data(target_level=target_level)
        await state.set_state(ExpCalcStates.waiting_for_vip_status)
        
        await message.answer(
            f"✅ Целевой уровень: <b>{target_level}</b>\n\n"
            "Выберите ваш VIP статус:",
            parse_mode="HTML",
            reply_markup=get_vip_status_keyboard()
        )
    except ValueError:
        await message.answer(
            "❌ Пожалуйста, введите число от 1 до 71:",
            reply_markup=get_cancel_exp_calc_keyboard()
        )


@router.callback_query(F.data.startswith("vip_status:"))
async def process_vip_status(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора VIP статуса и расчет"""
    logger.info(f"Пользователь {callback.from_user.id} выбрал VIP статус")
    
    try:
        vip_status = callback.data.split(":")[1]
        data = await state.get_data()
        
        current_level = data.get('current_level')
        current_exp = data.get('current_exp')
        target_level = data.get('target_level')
        
        # Рассчитываем необходимое количество опыта
        total_exp_current = get_total_exp_for_level(current_level) + current_exp
        total_exp_target = get_total_exp_for_level(target_level)
        exp_needed = total_exp_target - total_exp_current
        
        if exp_needed <= 0:
            is_admin = callback.from_user.id in ADMIN_IDS
            await callback.message.edit_text(
                "❌ Ошибка расчета. Проверьте введенные данные.",
                reply_markup=get_misc_menu_keyboard(is_admin=is_admin)
            )
            await callback.answer()
            await state.clear()
            return
        
        # Определяем exp за пейдей в зависимости от VIP статуса
        vip_info = {
            "none": ("❌ Без VIP", 1),
            "gold": ("🥇 VIP GOLD", 2),
            "platinum": ("💎 VIP PLATINUM", 3)
        }
        
        vip_name, exp_per_payday = vip_info.get(vip_status, ("❌ Без VIP", 1))
        
        # Рассчитываем количество пейдеев
        paydays_needed = (exp_needed + exp_per_payday - 1) // exp_per_payday  # Округление вверх
        
        # Формируем результат
        result_text = f"🧮 <b>Результат подсчета</b>\n\n"
        result_text += f"📊 <b>Текущие данные:</b>\n"
        result_text += f"• Уровень: <b>{current_level}</b>\n"
        result_text += f"• Опыт: <b>{current_exp}</b>\n"
        result_text += f"• Всего опыта: <b>{total_exp_current}</b>\n\n"
        result_text += f"🎯 <b>Целевой уровень:</b> <b>{target_level}</b>\n"
        result_text += f"• Всего опыта для уровня: <b>{total_exp_target}</b>\n\n"
        result_text += f"📈 <b>Необходимо получить:</b>\n"
        result_text += f"• Опыта: <b>{exp_needed}</b>\n\n"
        result_text += f"💎 <b>VIP статус:</b> {vip_name}\n"
        result_text += f"• Опыта за пейдей: <b>{exp_per_payday}</b>\n\n"
        result_text += f"⏰ <b>Результат:</b>\n"
        result_text += f"• Пейдеев (часов) нужно отыграть: <b>{paydays_needed}</b>\n"
        
        if paydays_needed > 0:
            days = paydays_needed / 24
            result_text += f"• Примерно дней: <b>{days:.1f}</b>\n"
        
        is_admin = callback.from_user.id in ADMIN_IDS
        await callback.message.edit_text(
            result_text,
            parse_mode="HTML",
            reply_markup=get_misc_menu_keyboard(is_admin=is_admin)
        )
        await callback.answer()
        await state.clear()
        logger.info(f"Подсчет опыта завершен для пользователя {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при расчете опыта: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)
        await state.clear()


@router.callback_query(F.data == "cancel_exp_calc")
async def cancel_exp_calc(callback: CallbackQuery, state: FSMContext):
    """Отмена подсчета опыта"""
    logger.info(f"Пользователь {callback.from_user.id} отменил подсчет опыта")
    try:
        await state.clear()
        is_admin = callback.from_user.id in ADMIN_IDS
        await callback.message.edit_text(
            "🔧 <b>Разное</b>\n\n"
            "Выберите нужную функцию:",
            parse_mode="HTML",
            reply_markup=get_misc_menu_keyboard(is_admin=is_admin)
        )
        await callback.answer("Подсчет опыта отменен")
    except Exception as e:
        logger.error(f"Ошибка при отмене подсчета опыта: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_misc_menu")
async def back_to_misc_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в меню Разное"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся в меню 'Разное'")
    try:
        await state.clear()
        is_admin = callback.from_user.id in ADMIN_IDS
        await callback.message.edit_text(
            "🔧 <b>Разное</b>\n\n"
            "Выберите нужную функцию:",
            parse_mode="HTML",
            reply_markup=get_misc_menu_keyboard(is_admin=is_admin)
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате в меню 'Разное': {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_commands")
async def back_to_commands(callback: CallbackQuery, state: FSMContext):
    """Возврат к поиску команд - сразу запускает поиск"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся к поиску команд")
    try:
        await state.set_state(CommandStates.waiting_for_command_search)
        await callback.message.edit_text(
            "🔍 <b>Поиск команды</b>\n\n"
            "Введите ключевые слова для поиска команды.\n\n"
            "Например:\n"
            "• помощь\n"
            "• дом\n"
            "• машина\n"
            "• бизнес\n"
            "• телефон\n\n"
            "Или введите название команды целиком: /help",
            parse_mode="HTML",
            reply_markup=get_back_to_commands_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате к поиску команд: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_giveaways")
async def back_to_giveaways(callback: CallbackQuery):
    """Обработчик возврата к списку розыгрышей"""
    try:
        user_id = callback.from_user.id
        logger.info(f"Пользователь {user_id} вернулся к списку розыгрышей")
        
        giveaways = await db.get_active_giveaways()
        
        if not giveaways:
            await callback.answer("Сейчас нет активных розыгрышей", show_alert=True)
            return
        
        giveaways_count = len(giveaways)
        
        # Если розыгрыш один - показываем его сразу
        if giveaways_count == 1:
            giveaway = giveaways[0]
            participants_count = giveaway.get('participants_count', 0) or 0
            is_participant = await db.is_user_participant(giveaway['id'], user_id)
            
            text = "🎁 <b>Розыгрыш</b>\n\n"
            text += f"<b>{giveaway['title']}</b>\n\n"
            text += f"{giveaway['text']}\n\n"
            text += f"👥 Участников: <b>{participants_count}</b>\n"
            text += f"🏆 Победителей: <b>{giveaway.get('winners_count', 1)}</b>\n"
            
            buttons = []
            if is_participant:
                buttons.append([InlineKeyboardButton(
                    text="✅ Вы участвуете",
                    callback_data=f"giveaway_joined:{giveaway['id']}"
                )])
            else:
                buttons.append([InlineKeyboardButton(
                    text="🥳 Участвовать",
                    callback_data=f"giveaway_join:{giveaway['id']}"
                )])
            
            buttons.append([InlineKeyboardButton(
                text="◀️ Назад в главное меню",
                callback_data="back_to_main"
            )])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        else:
            # Если розыгрышей несколько - показываем список кнопок
            text = f"🎁 <b>Розыгрыши</b>\n\n"
            text += f"Сейчас проходит <b>{giveaways_count}</b> активных розыгрыша.\n\n"
            text += "Выберите розыгрыш для просмотра:"
            
            buttons = []
            for giveaway in giveaways:
                participants_count = giveaway.get('participants_count', 0) or 0
                title = giveaway['title']
                if len(title) > 40:
                    title = title[:37] + "..."
                
                buttons.append([InlineKeyboardButton(
                    text=f"🎁 {title} ({participants_count} чел.)",
                    callback_data=f"giveaway_view:{giveaway['id']}"
                )])
            
            buttons.append([InlineKeyboardButton(
                text="◀️ Назад в главное меню",
                callback_data="back_to_main"
            )])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        
        try:
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
        except Exception as e:
            logger.warning(f"Не удалось обновить сообщение: {e}")
            await callback.answer()
            await callback.message.answer(text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Ошибка при возврате к списку розыгрышей: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся в главное меню")
    try:
        await state.clear()
        try:
            await callback.message.delete()
        except:
            pass
        await callback.message.answer(
            "👋 Добро пожаловать в бот-помощник для BLACK RUSSIA!\n\n"
            "Выберите нужную функцию из меню:",
            reply_markup=get_main_menu_keyboard()
        )
        await callback.answer()
        logger.info(f"Главное меню отправлено пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при возврате в главное меню: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "business_type:unique")
async def choose_unique_business(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора уникального бизнеса"""
    logger.info(f"Пользователь {callback.from_user.id} выбрал уникальный бизнес")
    try:
        await state.set_state(BusinessStates.choosing_unique_business)
        businesses = await db.get_unique_businesses()
        logger.info(f"Найдено уникальных бизнесов: {len(businesses)}")
        
        if not businesses:
            logger.warning("Уникальные бизнесы не найдены в базе данных")
            await callback.message.edit_text(
                "❌ Уникальные бизнесы не найдены в базе данных.",
                reply_markup=get_back_to_business_type_keyboard()
            )
            await callback.answer()
            return
        
        await callback.message.edit_text(
            "Выберите уникальный бизнес:",
            reply_markup=get_unique_businesses_keyboard(businesses)
        )
        await callback.answer()
        logger.info(f"Список уникальных бизнесов отправлен пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при выборе уникального бизнеса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "business_type:numbered")
async def choose_numbered_type(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора номерного бизнеса"""
    logger.info(f"Пользователь {callback.from_user.id} выбрал номерной бизнес")
    try:
        await state.set_state(BusinessStates.choosing_numbered_type)
        types = await db.get_business_types()
        logger.info(f"Найдено типов номерных бизнесов: {len(types)}")
        
        if not types:
            logger.warning("Типы номерных бизнесов не найдены в базе данных")
            await callback.message.edit_text(
                "❌ Типы номерных бизнесов не найдены в базе данных.",
                reply_markup=get_back_to_business_type_keyboard()
            )
            await callback.answer()
            return
        
        await callback.message.edit_text(
            "Выберите тип номерного бизнеса:",
            reply_markup=get_numbered_types_keyboard(types)
        )
        await callback.answer()
        logger.info(f"Список типов номерных бизнесов отправлен пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при выборе номерного бизнеса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("numbered_type:"))
async def choose_numbered_business(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора конкретного номерного бизнеса"""
    try:
        type_id = int(callback.data.split(":")[1])
        logger.info(f"Пользователь {callback.from_user.id} выбрал тип номерного бизнеса с ID: {type_id}")
        
        await state.set_state(BusinessStates.choosing_numbered_business)
        await state.update_data(selected_type_id=type_id)
        
        businesses = await db.get_businesses_by_type(type_id)
        logger.info(f"Найдено бизнесов типа {type_id}: {len(businesses)}")
        
        if not businesses:
            logger.warning(f"Бизнесы типа {type_id} не найдены в базе данных")
            await callback.message.edit_text(
                "❌ Бизнесы данного типа не найдены в базе данных.",
                reply_markup=get_back_to_business_type_keyboard()
            )
            await callback.answer()
            return
        
        type_info = await db.get_business_type_by_id(type_id)
        type_name = type_info['name'] if type_info else "Неизвестный тип"
        await callback.message.edit_text(
            f"Выберите бизнес типа '{type_name}':",
            reply_markup=get_numbered_businesses_keyboard(businesses)
        )
        await callback.answer()
        logger.info(f"Список бизнесов типа '{type_name}' отправлен пользователю {callback.from_user.id}")
    except ValueError as e:
        logger.error(f"Ошибка парсинга type_id из callback_data '{callback.data}': {e}")
        await callback.answer("Ошибка данных", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при выборе номерного бизнеса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("business:"))
async def show_business_info(callback: CallbackQuery, state: FSMContext):
    """Показать информацию о выбранном бизнесе"""
    try:
        business_id = int(callback.data.split(":")[1])
        logger.info(f"Пользователь {callback.from_user.id} запросил информацию о бизнесе ID: {business_id}")
        
        business_info = await db.get_business_info(business_id)
        
        if not business_info:
            logger.warning(f"Бизнес с ID {business_id} не найден")
            await callback.answer("❌ Бизнес не найден!", show_alert=True)
            return
        
        # Формируем текст сообщения
        if business_info['is_unique']:
            text = f"🏢 <b>{business_info['name']}</b>\n\n"
        else:
            text = f"🏢 <b>{business_info['name']} #{business_info['number']}</b>\n"
            if business_info['type_name']:
                text += f"Тип: {business_info['type_name']}\n"
            text += "\n"
        
        text += f"📋 <b>Информация:</b>\n{business_info['info']}"
        
        # Если есть изображение, отправляем его с подписью
        if business_info.get('image_path'):
            image_path = business_info['image_path']
            
            # Проверяем, является ли это URL
            is_url = image_path.startswith('http://') or image_path.startswith('https://')
            
            if is_url:
                # Отправляем изображение по URL
                try:
                    await callback.message.answer_photo(
                        photo=image_path,
                        caption=text,
                        parse_mode="HTML",
                        reply_markup=get_back_to_business_type_keyboard()
                    )
                    await callback.message.delete()
                    await callback.answer()
                    logger.info(f"Изображение бизнеса {business_id} успешно отправлено по URL пользователю {callback.from_user.id}")
                    return
                except Exception as e:
                    logger.error(f"Ошибка при отправке изображения по URL {image_path}: {e}", exc_info=True)
                    # Если не удалось отправить фото, отправляем текст
            else:
                # Локальный файл
                local_path = os.path.join("uploads", image_path)
                logger.info(f"Попытка отправить изображение: {local_path}")
                if os.path.exists(local_path):
                    try:
                        photo = FSInputFile(local_path)
                        await callback.message.answer_photo(
                            photo=photo,
                            caption=text,
                            parse_mode="HTML",
                            reply_markup=get_back_to_business_type_keyboard()
                        )
                        await callback.message.delete()
                        await callback.answer()
                        logger.info(f"Изображение бизнеса {business_id} успешно отправлено пользователю {callback.from_user.id}")
                        return
                    except Exception as e:
                        logger.error(f"Ошибка при отправке изображения {local_path}: {e}", exc_info=True)
                        # Если не удалось отправить фото, отправляем текст
                else:
                    logger.warning(f"Файл изображения не найден: {local_path}")
        
        # Если изображения нет или не удалось отправить, отправляем текст
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_back_to_business_type_keyboard()
        )
        await callback.answer()
        logger.info(f"Информация о бизнесе {business_id} отправлена пользователю {callback.from_user.id}")
    except ValueError as e:
        logger.error(f"Ошибка парсинга business_id из callback_data '{callback.data}': {e}")
        await callback.answer("Ошибка данных", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при показе информации о бизнесе: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_business_type")
async def back_to_business_type(callback: CallbackQuery, state: FSMContext):
    """Возврат к выбору типа бизнеса"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся к выбору типа бизнеса")
    try:
        await state.set_state(BusinessStates.choosing_business_type)
        
        try:
            # Пытаемся отредактировать сообщение
            await callback.message.edit_text(
                "Выберите тип бизнеса:",
                reply_markup=get_business_type_keyboard()
            )
            logger.info(f"Сообщение отредактировано для пользователя {callback.from_user.id}")
        except Exception as e:
            # Если не удалось отредактировать (например, это фото), отправляем новое сообщение
            logger.debug(f"Не удалось отредактировать сообщение: {e}, отправляем новое")
            try:
                await callback.message.delete()
            except:
                pass
            await callback.message.answer(
                "Выберите тип бизнеса:",
                reply_markup=get_business_type_keyboard()
            )
            logger.info(f"Новое сообщение отправлено пользователю {callback.from_user.id}")
        
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате к выбору типа бизнеса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_business_menu")
async def back_to_business_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в меню бизнесов"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся в меню бизнесов")
    try:
        await state.clear()
        
        try:
            # Пытаемся отредактировать сообщение
            await callback.message.edit_text(
                "🏢 <b>Бизнесы</b>\n\nВыберите действие:",
                parse_mode="HTML",
                reply_markup=get_business_menu_keyboard()
            )
            logger.info(f"Сообщение отредактировано для пользователя {callback.from_user.id}")
        except Exception as e:
            # Если не удалось отредактировать (например, это фото), отправляем новое сообщение
            logger.debug(f"Не удалось отредактировать сообщение: {e}, отправляем новое")
            try:
                await callback.message.delete()
            except:
                pass
            await callback.message.answer(
                "🏢 <b>Бизнесы</b>\n\nВыберите действие:",
                parse_mode="HTML",
                reply_markup=get_business_menu_keyboard()
            )
            logger.info(f"Новое сообщение отправлено пользователю {callback.from_user.id}")
        
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате в меню бизнесов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_numbered_types")
async def back_to_numbered_types(callback: CallbackQuery, state: FSMContext):
    """Возврат к выбору типа номерного бизнеса"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся к выбору типа номерного бизнеса")
    try:
        await state.set_state(BusinessStates.choosing_numbered_type)
        types = await db.get_business_types()
        
        if not types:
            logger.warning("Типы номерных бизнесов не найдены при возврате")
            await callback.message.edit_text(
                "❌ Типы номерных бизнесов не найдены в базе данных.",
                reply_markup=get_back_to_business_type_keyboard()
            )
            await callback.answer()
            return
        
        await callback.message.edit_text(
            "Выберите тип номерного бизнеса:",
            reply_markup=get_numbered_types_keyboard(types)
        )
        await callback.answer()
        logger.info(f"Список типов номерных бизнесов отправлен пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при возврате к выбору типа номерного бизнеса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


# Обработчики для автомобилей
@router.message(F.text == "🚗 Характеристики автомобилей")
async def vehicle_search_start(message: Message, state: FSMContext):
    """Обработчик кнопки 'Характеристики автомобилей'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} выбрал 'Характеристики автомобилей'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "vehicle_search"
    )
    
    try:
        # Получаем статистику по автомобилям
        stats = await db.get_vehicles_stats()
        
        await state.set_state(VehicleStates.waiting_for_vehicle_name)
        text = f"🚗 <b>Характеристики автомобилей</b>\n\n"
        text += f"Всего в базе - {stats['total']} автомобилей\n"
        text += f"Из них - {stats['with_images']} с картинками\n\n"
        text += "🔍 Для поиска введите название автомобиля:\n\n"
        text += "Например: BMW, Mercedes, VAZ и т.д."
        
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=get_vehicle_keyboard()
        )
        logger.info(f"Запрос на ввод названия автомобиля отправлен пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при запуске поиска автомобилей: {e}", exc_info=True)


@router.callback_query(F.data == "back_to_main", VehicleStates.waiting_for_vehicle_name)
async def back_to_main_from_vehicle_search(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню из режима поиска автомобилей"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся в главное меню из поиска автомобилей")
    await back_to_main(callback, state)


@router.callback_query(F.data == "vehicles_new")
async def show_new_vehicles(callback: CallbackQuery, state: FSMContext):
    """Показать список новых автомобилей (первая страница)"""
    await show_new_vehicles_page(callback, state, page=1)

@router.callback_query(F.data.startswith("vehicles_new_page:"))
async def show_new_vehicles_page_handler(callback: CallbackQuery, state: FSMContext):
    """Обработчик пагинации новых автомобилей"""
    try:
        page = int(callback.data.split(":")[1])
        await show_new_vehicles_page(callback, state, page)
    except (ValueError, IndexError):
        await callback.answer("Ошибка пагинации", show_alert=True)

async def show_new_vehicles_page(callback: CallbackQuery, state: FSMContext, page: int = 1):
    """Показать список новых автомобилей с пагинацией"""
    try:
        logger.info(f"Пользователь {callback.from_user.id} запросил список новых автомобилей, страница {page}")
        
        new_vehicles = await db.get_new_vehicles()
        
        if not new_vehicles:
            await callback.message.edit_text(
                "🆕 <b>Новые автомобили</b>\n\n"
                "Новых автомобилей пока нет.",
                parse_mode="HTML",
                reply_markup=get_vehicle_keyboard()
            )
            await callback.answer()
            return
        
        # Пагинация
        items_per_page = 15
        total_items = len(new_vehicles)
        total_pages = (total_items + items_per_page - 1) // items_per_page
        page = max(1, min(page, total_pages))
        
        start_idx = (page - 1) * items_per_page
        end_idx = start_idx + items_per_page
        vehicles_page = new_vehicles[start_idx:end_idx]
        
        text = f"🆕 <b>Новые автомобили</b>\n\n"
        text += f"Найдено: {total_items} | Страница {page}/{total_pages}\n\n"
        text += "Выберите автомобиль из списка:\n\n"
        
        buttons = []
        for vehicle in vehicles_page:
            display_name = vehicle.get('market_name') or vehicle.get('name')
            buttons.append([InlineKeyboardButton(
                text=display_name,
                callback_data=f"vehicle:{vehicle['id']}"
            )])
        
        # Кнопки пагинации
        nav_buttons = []
        if page > 1:
            nav_buttons.append(InlineKeyboardButton(
                text="◀️ Назад",
                callback_data=f"vehicles_new_page:{page - 1}"
            ))
        if page < total_pages:
            nav_buttons.append(InlineKeyboardButton(
                text="Вперед ▶️",
                callback_data=f"vehicles_new_page:{page + 1}"
            ))
        if nav_buttons:
            buttons.append(nav_buttons)
        
        buttons.append([InlineKeyboardButton(
            text="◀️ Назад к поиску",
            callback_data="back_to_vehicle_search"
        )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
        await callback.answer()
        logger.info(f"Список новых автомобилей (страница {page}/{total_pages}) отправлен пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при показе новых автомобилей: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_vehicle_search")
async def back_to_vehicle_search(callback: CallbackQuery, state: FSMContext):
    """Вернуться к поиску автомобилей"""
    try:
        await state.set_state(VehicleStates.waiting_for_vehicle_name)
        await callback.message.edit_text(
            "🔍 Введите название автомобиля для поиска:\n\n"
            "Например: BMW, Mercedes, VAZ и т.д.",
            reply_markup=get_vehicle_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате к поиску автомобилей: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


# Обработчики для скинов
@router.message(F.text == "👕 Скины")
async def skin_search_start(message: Message, state: FSMContext):
    """Обработчик кнопки 'Скины'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} выбрал 'Скины'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "skins_menu"
    )
    
    try:
        # Получаем статистику по скинам
        stats = await db.get_skins_stats()
        
        await state.set_state(SkinStates.waiting_for_skin_name)
        text = f"👕 <b>Скины</b>\n\n"
        text += f"Всего в базе - {stats['total']} скинов\n"
        text += f"Из них - {stats['with_images']} с картинками\n\n"
        text += "👕 Для поиска введите название скина или ID:\n\n"
        text += "Например: Одежда, Костюм, 409 и т.д."
        
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=get_skins_keyboard()
        )
        logger.info(f"Запрос на ввод названия скина отправлен пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при запуске поиска скинов: {e}", exc_info=True)


@router.message(SkinStates.waiting_for_skin_name)
async def search_skin(message: Message, state: FSMContext):
    """Поиск скина по названию или ID"""
    query = message.text.strip()
    logger.info(f"Пользователь {message.from_user.id} ищет скин: '{query}'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "skin_search"
    )
    
    if not query or len(query) < 1:
        await message.answer(
            "❌ Введите название скина или ID для поиска.",
            reply_markup=get_skins_keyboard()
        )
        return
    
    try:
        skins = await db.search_skins(query, limit=10)
        logger.info(f"Найдено скинов для запроса '{query}': {len(skins)}")
        
        if not skins:
            await message.answer(
                f"❌ Скины по запросу '{query}' не найдены.\n\n"
                "Попробуйте ввести другое название или ID.",
                reply_markup=get_skins_keyboard()
            )
            return
        
        if len(skins) == 1:
            # Если найден один скин, показываем его информацию
            await show_skin_info(message, skins[0], state)
        else:
            # Если найдено несколько, показываем список
            text = f"👕 Найдено скинов: {len(skins)}\n\n"
            text += "Выберите скин из списка:\n\n"
            
            buttons = []
            for skin in skins[:10]:  # Максимум 10 результатов
                display_name = skin['name']
                # Добавляем ID в скобках для удобства
                display_name += f" (ID: {skin['internal_id']})"
                buttons.append([InlineKeyboardButton(
                    text=display_name,
                    callback_data=f"skin:{skin['internal_id']}"
                )])
            
            buttons.append([InlineKeyboardButton(
                text="◀️ Назад в главное меню",
                callback_data="back_to_main"
            )])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
            
            await message.answer(text, reply_markup=keyboard)
            await state.clear()
            logger.info(f"Список из {len(skins)} скинов отправлен пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при поиске скинов: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при поиске. Попробуйте позже.",
            reply_markup=get_skins_keyboard()
        )


@router.callback_query(F.data == "skins_new")
async def show_new_skins(callback: CallbackQuery, state: FSMContext):
    """Показать список новых скинов (первая страница)"""
    await show_new_skins_page(callback, state, page=1)

@router.callback_query(F.data.startswith("skins_new_page:"))
async def show_new_skins_page_handler(callback: CallbackQuery, state: FSMContext):
    """Обработчик пагинации новых скинов"""
    try:
        page = int(callback.data.split(":")[1])
        await show_new_skins_page(callback, state, page)
    except (ValueError, IndexError):
        await callback.answer("Ошибка пагинации", show_alert=True)

async def show_new_skins_page(callback: CallbackQuery, state: FSMContext, page: int = 1):
    """Показать список новых скинов с пагинацией"""
    try:
        logger.info(f"Пользователь {callback.from_user.id} запросил список новых скинов, страница {page}")
        
        new_skins = await db.get_new_skins()
        
        if not new_skins:
            await callback.message.edit_text(
                "🆕 <b>Новые скины</b>\n\n"
                "Новых скинов пока нет.",
                parse_mode="HTML",
                reply_markup=get_skins_keyboard()
            )
            await callback.answer()
            return
        
        # Пагинация
        items_per_page = 15
        total_items = len(new_skins)
        total_pages = (total_items + items_per_page - 1) // items_per_page
        page = max(1, min(page, total_pages))
        
        start_idx = (page - 1) * items_per_page
        end_idx = start_idx + items_per_page
        skins_page = new_skins[start_idx:end_idx]
        
        text = f"🆕 <b>Новые скины</b>\n\n"
        text += f"Найдено: {total_items} | Страница {page}/{total_pages}\n\n"
        text += "Выберите скин из списка:\n\n"
        
        buttons = []
        for skin in skins_page:
            display_name = skin['name']
            display_name += f" (ID: {skin['internal_id']})"
            buttons.append([InlineKeyboardButton(
                text=display_name,
                callback_data=f"skin:{skin['internal_id']}"
            )])
        
        # Кнопки пагинации
        nav_buttons = []
        if page > 1:
            nav_buttons.append(InlineKeyboardButton(
                text="◀️ Назад",
                callback_data=f"skins_new_page:{page - 1}"
            ))
        if page < total_pages:
            nav_buttons.append(InlineKeyboardButton(
                text="Вперед ▶️",
                callback_data=f"skins_new_page:{page + 1}"
            ))
        if nav_buttons:
            buttons.append(nav_buttons)
        
        buttons.append([InlineKeyboardButton(
            text="◀️ Назад к поиску",
            callback_data="back_to_skin_search"
        )])
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
        
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
        await callback.answer()
        logger.info(f"Список новых скинов (страница {page}/{total_pages}) отправлен пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при показе новых скинов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_skin_search")
async def back_to_skin_search(callback: CallbackQuery, state: FSMContext):
    """Вернуться к поиску скинов"""
    try:
        await state.set_state(SkinStates.waiting_for_skin_name)
        await callback.message.edit_text(
            "👕 Введите название скина или ID для поиска:\n\n"
            "Например: Одежда, Костюм, 409 и т.д.",
            reply_markup=get_skins_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате к поиску скинов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("skin:"))
async def show_skin_by_id(callback: CallbackQuery, state: FSMContext):
    """Показать информацию о скине по ID"""
    try:
        internal_id = int(callback.data.split(":")[1])
        logger.info(f"Пользователь {callback.from_user.id} запросил скин ID: {internal_id}")
        
        skin = await db.get_skin_by_id(internal_id)
        
        if not skin:
            logger.warning(f"Скин с ID {internal_id} не найден")
            await callback.answer("❌ Скин не найден!", show_alert=True)
            return
        
        await show_skin_info(callback.message, skin, state, is_callback=True)
        await callback.answer()
    except ValueError as e:
        logger.error(f"Ошибка парсинга skin_id из callback_data '{callback.data}': {e}")
        await callback.answer("Ошибка данных", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при показе информации о скине: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


def get_vehicle_image_path(image_name: str) -> Optional[str]:
    """Получить путь к изображению автомобиля из архива с водяным знаком"""
    if not image_name:
        return None
    
    # Путь к архиву (имя архива = имя изображения с расширением .zip)
    archive_name = image_name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
    archive_path = os.path.join('images', 'vehicles', archive_name)
    
    # Если архив не найден с таким именем, пробуем варианты с префиксом img_
    if not os.path.exists(archive_path):
        # Пробуем найти архив с префиксом img_
        base_name = archive_name.replace('.zip', '')
        img_archive_name = f"img_{base_name}.zip"
        img_archive_path = os.path.join('images', 'vehicles', img_archive_name)
        if os.path.exists(img_archive_path):
            archive_path = img_archive_path
            archive_name = img_archive_name
        else:
            logger.warning(f"Архив не найден: {archive_path} и {img_archive_path}")
            return None
    
    # Создаем директории для распаковки и водяных знаков
    temp_dir = os.path.join('images', 'vehicles', '_temp')
    watermarked_dir = os.path.join('images', 'vehicles', '_watermarked')
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(watermarked_dir, exist_ok=True)
    
    # Путь к распакованному изображению
    extracted_path = os.path.join(temp_dir, image_name)
    # Путь к изображению с водяным знаком
    watermarked_path = os.path.join(watermarked_dir, image_name)
    
    # Если изображение с водяным знаком уже существует, возвращаем его
    if os.path.exists(watermarked_path):
        return watermarked_path
    
    # Распаковываем архив, если нужно
    if not os.path.exists(extracted_path):
        try:
            with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                # Ищем файл с нужным именем в архиве
                found_file = None
                for file_info in zip_ref.namelist():
                    # Проверяем точное совпадение или совпадение по имени файла
                    if file_info == image_name or file_info.endswith('/' + image_name):
                        found_file = file_info
                        break
                    # Также проверяем варианты без расширения или с другими расширениями
                    file_base = os.path.splitext(os.path.basename(file_info))[0]
                    image_base = os.path.splitext(image_name)[0]
                    if file_base == image_base or file_base == image_base.replace('img_', ''):
                        found_file = file_info
                        break
                
                if found_file:
                    zip_ref.extract(found_file, temp_dir)
                    # Переименовываем, если нужно
                    extracted_file = os.path.join(temp_dir, found_file)
                    if extracted_file != extracted_path:
                        if os.path.exists(extracted_path):
                            os.remove(extracted_path)
                        os.rename(extracted_file, extracted_path)
                else:
                    # Если не нашли точное совпадение, берем первый файл изображения из архива
                    image_files = [f for f in zip_ref.namelist() if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
                    if image_files:
                        found_file = image_files[0]
                        zip_ref.extract(found_file, temp_dir)
                        extracted_file = os.path.join(temp_dir, found_file)
                        if extracted_file != extracted_path:
                            if os.path.exists(extracted_path):
                                os.remove(extracted_path)
                            os.rename(extracted_file, extracted_path)
                    else:
                        logger.warning(f"Не найдено изображений в архиве {archive_path}")
                        return None
        except Exception as e:
            logger.error(f"Ошибка при распаковке архива {archive_path}: {e}", exc_info=True)
            return None
    
    if not os.path.exists(extracted_path):
        logger.warning(f"Изображение {image_name} не найдено в архиве {archive_path}")
        return None
    
    # Добавляем водяной знак
    try:
        # Открываем изображение
        img = Image.open(extracted_path)
        
        # Конвертируем в RGBA, если нужно (для поддержки прозрачности)
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        # Создаем копию для добавления водяного знака
        img_with_watermark = img.copy()
        
        # Получаем размеры изображения
        width, height = img_with_watermark.size
        
        # Создаем объект для рисования
        draw = ImageDraw.Draw(img_with_watermark)
        
        # Текст водяного знака
        watermark_text = "@br_blackhelper_bot"
        
        # Пытаемся использовать системный шрифт, если не получается - используем дефолтный
        try:
            # Пробуем найти подходящий шрифт
            font_size = max(int(width * 0.05), 20)  # 5% от ширины, минимум 20
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
            except:
                try:
                    font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", font_size)
                except:
                    font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # Получаем размеры текста
        bbox = draw.textbbox((0, 0), watermark_text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Позиция водяного знака (правый нижний угол с отступом)
        padding = 10
        x = width - text_width - padding
        y = height - text_height - padding
        
        # Рисуем полупрозрачный фон для текста (для лучшей читаемости)
        bg_padding = 5
        draw.rectangle(
            [x - bg_padding, y - bg_padding, x + text_width + bg_padding, y + text_height + bg_padding],
            fill=(0, 0, 0, 128)  # Черный полупрозрачный фон
        )
        
        # Рисуем текст водяного знака (белый цвет)
        draw.text((x, y), watermark_text, fill=(255, 255, 255, 200), font=font)
        
        # Сохраняем изображение с водяным знаком
        img_with_watermark.save(watermarked_path, quality=95)
        
        logger.info(f"Водяной знак добавлен на изображение автомобиля: {watermarked_path}")
        return watermarked_path
        
    except Exception as e:
        logger.error(f"Ошибка при добавлении водяного знака на изображение {extracted_path}: {e}", exc_info=True)
        # В случае ошибки возвращаем оригинальное изображение без водяного знака
        return extracted_path


def get_skin_image_path(image_name: str) -> Optional[str]:
    """Получить путь к изображению скина из архива с водяным знаком"""
    if not image_name:
        return None
    
    # Путь к архиву (имя архива = имя изображения с расширением .zip)
    archive_name = image_name.replace('.png', '.zip').replace('.jpg', '.zip').replace('.jpeg', '.zip')
    archive_path = os.path.join('images', 'skins', archive_name)
    
    if not os.path.exists(archive_path):
        logger.warning(f"Архив не найден: {archive_path}")
        return None
    
    # Создаем директории для распаковки и водяных знаков
    temp_dir = os.path.join('images', 'skins', '_temp')
    watermarked_dir = os.path.join('images', 'skins', '_watermarked')
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(watermarked_dir, exist_ok=True)
    
    # Путь к распакованному изображению
    extracted_path = os.path.join(temp_dir, image_name)
    # Путь к изображению с водяным знаком
    watermarked_path = os.path.join(watermarked_dir, image_name)
    
    # Если изображение с водяным знаком уже существует, возвращаем его
    if os.path.exists(watermarked_path):
        return watermarked_path
    
    # Распаковываем архив, если нужно
    if not os.path.exists(extracted_path):
        try:
            with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                # Ищем файл с нужным именем в архиве
                for file_info in zip_ref.namelist():
                    if file_info == image_name or file_info.endswith('/' + image_name):
                        zip_ref.extract(file_info, temp_dir)
                        # Переименовываем, если нужно
                        extracted_file = os.path.join(temp_dir, file_info)
                        if extracted_file != extracted_path:
                            if os.path.exists(extracted_path):
                                os.remove(extracted_path)
                            os.rename(extracted_file, extracted_path)
                        break
        except Exception as e:
            logger.error(f"Ошибка при распаковке архива {archive_path}: {e}", exc_info=True)
            return None
    
    if not os.path.exists(extracted_path):
        logger.warning(f"Изображение {image_name} не найдено в архиве {archive_path}")
        return None
    
    # Добавляем водяной знак
    try:
        # Открываем изображение
        img = Image.open(extracted_path)
        
        # Создаем копию для добавления водяного знака
        img_with_watermark = img.copy()
        
        # Получаем размеры изображения
        width, height = img_with_watermark.size
        
        # Создаем объект для рисования
        draw = ImageDraw.Draw(img_with_watermark)
        
        # Текст водяного знака
        watermark_text = "@br_blackhelper_bot"
        
        # Пытаемся использовать системный шрифт, если не получается - используем дефолтный
        try:
            # Пробуем найти подходящий шрифт
            font_size = max(int(width * 0.05), 20)  # 5% от ширины, минимум 20
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
            except:
                try:
                    font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", font_size)
                except:
                    font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # Получаем размеры текста
        bbox = draw.textbbox((0, 0), watermark_text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Позиция водяного знака (правый нижний угол с отступом)
        padding = 10
        x = width - text_width - padding
        y = height - text_height - padding
        
        # Рисуем полупрозрачный фон для текста (для лучшей читаемости)
        bg_padding = 5
        draw.rectangle(
            [x - bg_padding, y - bg_padding, x + text_width + bg_padding, y + text_height + bg_padding],
            fill=(0, 0, 0, 128)  # Черный полупрозрачный фон
        )
        
        # Рисуем текст водяного знака (белый цвет)
        draw.text((x, y), watermark_text, fill=(255, 255, 255, 200), font=font)
        
        # Сохраняем изображение с водяным знаком
        img_with_watermark.save(watermarked_path, quality=95)
        
        logger.info(f"Водяной знак добавлен на изображение: {watermarked_path}")
        return watermarked_path
        
    except Exception as e:
        logger.error(f"Ошибка при добавлении водяного знака на изображение {extracted_path}: {e}", exc_info=True)
        # В случае ошибки возвращаем оригинальное изображение без водяного знака
        return extracted_path


async def show_skin_info(message: Message, skin: Dict, state: FSMContext, is_callback: bool = False):
    """Показать информацию о скине"""
    try:
        text = f"👕 <b>{skin['name']}</b>\n\n"
        
        text += "─" * 30 + "\n\n"
        text += f"📋 <b>Информация:</b>\n"
        text += f"├ ID: <code>{skin['internal_id']}</code>\n"
        text += f"├ ID модели: <code>{skin.get('model_id', 'N/A')}</code>\n"
        
        if skin.get('description'):
            text += f"├ Описание: {skin['description']}\n"
        
        rarity = skin.get('rarity', 0) or 0
        rarity_stars = "⭐" * rarity if rarity > 0 else "Нет"
        text += f"├ Редкость: {rarity_stars} ({rarity})\n"
        
        trade_max_price = skin.get('trade_max_price') or 0
        if trade_max_price and trade_max_price > 0:
            text += f"└ 💰 Макс. цена продажи: <b>{trade_max_price:,} ₽</b>\n"
        else:
            text += f"└ 💰 Макс. цена продажи: <b>Не указана</b>\n"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ])
        
        # Проверяем наличие изображения
        image_path = None
        if skin.get('image_name'):
            image_path = get_skin_image_path(skin['image_name'])
        
        if is_callback:
            try:
                if image_path and os.path.exists(image_path):
                    # Отправляем фото с текстом
                    photo = FSInputFile(image_path)
                    await message.delete()
                    await message.answer_photo(photo, caption=text, parse_mode="HTML", reply_markup=keyboard)
                else:
                    await message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
            except Exception as e:
                logger.error(f"Ошибка при отправке сообщения: {e}", exc_info=True)
                await message.delete()
                if image_path and os.path.exists(image_path):
                    photo = FSInputFile(image_path)
                    await message.answer_photo(photo, caption=text, parse_mode="HTML", reply_markup=keyboard)
                else:
                    await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
        else:
            if image_path and os.path.exists(image_path):
                # Отправляем фото с текстом
                photo = FSInputFile(image_path)
                await message.answer_photo(photo, caption=text, parse_mode="HTML", reply_markup=keyboard)
            else:
                await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
            await state.clear()
        
        logger.info(f"Информация о скине {skin['internal_id']} отправлена пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при формировании информации о скине: {e}", exc_info=True)
        await message.answer("❌ Произошла ошибка при отображении информации.", reply_markup=get_skins_keyboard())


@router.message(VehicleStates.waiting_for_vehicle_name)
async def search_vehicle(message: Message, state: FSMContext):
    """Поиск автомобиля по названию"""
    query = message.text.strip()
    logger.info(f"Пользователь {message.from_user.id} ищет автомобиль: '{query}'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "vehicle_search_query"
    )
    
    if not query or len(query) < 2:
        await message.answer(
            "❌ Слишком короткий запрос. Введите минимум 2 символа.",
            reply_markup=get_vehicle_keyboard()
        )
        return
    
    try:
        vehicles = await db.search_vehicles(query, limit=10)
        logger.info(f"Найдено автомобилей для запроса '{query}': {len(vehicles)}")
        
        if not vehicles:
            await message.answer(
                f"❌ Автомобили по запросу '{query}' не найдены.\n\n"
                "Попробуйте ввести другое название.",
                reply_markup=get_vehicle_keyboard()
            )
            return
        
        if len(vehicles) == 1:
            # Если найден один автомобиль, показываем его характеристики
            await show_vehicle_info(message, vehicles[0], state)
        else:
            # Если найдено несколько, показываем список
            text = f"🔍 Найдено автомобилей: {len(vehicles)}\n\n"
            text += "Выберите автомобиль из списка:\n\n"
            
            buttons = []
            for vehicle in vehicles[:10]:  # Максимум 10 результатов
                display_name = vehicle['name']
                if vehicle.get('market_name') and vehicle['market_name'] != vehicle['name']:
                    display_name += f" ({vehicle['market_name']})"
                buttons.append([InlineKeyboardButton(
                    text=display_name,
                    callback_data=f"vehicle:{vehicle['id']}"
                )])
            
            buttons.append([InlineKeyboardButton(
                text="◀️ Назад в главное меню",
                callback_data="back_to_main"
            )])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
            
            await message.answer(text, reply_markup=keyboard)
            await state.clear()
            logger.info(f"Список из {len(vehicles)} автомобилей отправлен пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при поиске автомобилей: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при поиске. Попробуйте позже.",
            reply_markup=get_vehicle_keyboard()
        )


@router.callback_query(F.data.startswith("vehicle:"))
async def show_vehicle_by_id(callback: CallbackQuery, state: FSMContext):
    """Показать информацию об автомобиле по ID"""
    try:
        vehicle_id = int(callback.data.split(":")[1])
        logger.info(f"Пользователь {callback.from_user.id} запросил автомобиль ID: {vehicle_id}")
        
        vehicle = await db.get_vehicle_by_id(vehicle_id)
        
        if not vehicle:
            logger.warning(f"Автомобиль с ID {vehicle_id} не найден")
            await callback.answer("❌ Автомобиль не найден!", show_alert=True)
            return
        
        await show_vehicle_info(callback.message, vehicle, state, is_callback=True)
        await callback.answer()
    except ValueError as e:
        logger.error(f"Ошибка парсинга vehicle_id из callback_data '{callback.data}': {e}")
        await callback.answer("Ошибка данных", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при показе информации об автомобиле: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


async def show_vehicle_info(message: Message, vehicle: Dict, state: FSMContext, is_callback: bool = False):
    """Показать информацию об автомобиле с улучшенным форматированием"""
    try:
        text = f"🚗 <b>{vehicle['name']}</b>\n"
        
        if vehicle.get('market_name') and vehicle['market_name'] != vehicle['name']:
            text += f"📱 <i>{vehicle['market_name']}</i>\n"
        
        text += "\n" + "─" * 30 + "\n\n"
        text += f"📊 <b>Основные характеристики:</b>\n"
        text += f"├ ID: <code>{vehicle['id']}</code>\n"
        text += f"├ Модель ID: <code>{vehicle.get('modelid', 'N/A')}</code>\n"
        text += f"├ 💰 Цена: <b>{vehicle.get('cost', 0):,} ₽</b>\n"
        text += f"├ ⚡ Скорость: <b>{vehicle.get('speed', 0)}</b> км/ч\n"
        text += f"├ 🏁 Разгон 0-100: <b>{vehicle.get('acceleration', 0)}</b> сек\n"
        text += f"├ 📦 Багажник: <b>{vehicle.get('weight', 0)}</b> кг\n"
        
        epp = vehicle.get('epp', 0)
        text += f"└ 🌾 Поля: {'✅ Разрешена' if epp else '❌ Запрещена'}\n"
        
        text += "\n⚙️ <b>Прошивки:</b>\n"
        
        # Используем словарь для более читаемого кода
        handling_types = {
            'handling_stock': '📌 Stock',
            'handling_comfort': '🛋️ Comfort',
            'handling_sport': '🏎️ Sport',
            'handling_drift': '💨 Drift',
            'handling_sport_plus': '🔥 Sport Plus'
        }
        
        for field, label in handling_types.items():
            if vehicle.get(field):
                handling = vehicle[field]
                if isinstance(handling, list) and len(handling) >= 2:
                    text += f"{label}: <b>{handling[0]}</b> км/ч\n"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ])
        
        # Проверяем наличие изображения
        image_path = None
        if vehicle.get('image_name'):
            image_path = get_vehicle_image_path(vehicle['image_name'])
        
        if is_callback:
            try:
                if image_path and os.path.exists(image_path):
                    # Отправляем фото с текстом
                    photo = FSInputFile(image_path)
                    await message.delete()
                    await message.answer_photo(photo, caption=text, parse_mode="HTML", reply_markup=keyboard)
                else:
                    await message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
            except Exception as e:
                logger.error(f"Ошибка при отправке сообщения: {e}", exc_info=True)
                await message.delete()
                if image_path and os.path.exists(image_path):
                    photo = FSInputFile(image_path)
                    await message.answer_photo(photo, caption=text, parse_mode="HTML", reply_markup=keyboard)
                else:
                    await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
        else:
            if image_path and os.path.exists(image_path):
                # Отправляем фото с текстом
                photo = FSInputFile(image_path)
                await message.answer_photo(photo, caption=text, parse_mode="HTML", reply_markup=keyboard)
            else:
                await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
            await state.clear()
        
        logger.info(f"Информация об автомобиле {vehicle['id']} отправлена пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при формировании информации об автомобиле: {e}", exc_info=True)
        await message.answer("❌ Произошла ошибка при отображении информации.", reply_markup=get_vehicle_keyboard())


# Обработчики для промокодов
@router.message(F.text == "🎁 Промокоды")
async def show_promocodes(message: Message):
    """Показать список промокодов"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} запросил список промокодов")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "promocodes"
    )
    
    try:
        # Используем старый метод для промокодов BLACK RUSSIA
        promocodes = await db.get_active_promocodes()
        logger.info(f"Найдено активных промокодов: {len(promocodes)}")
        
        if not promocodes:
            await message.answer(
                "📋 <b>Промокоды</b>\n\n"
                "❌ Активных промокодов пока нет.",
                parse_mode="HTML",
                reply_markup=get_main_menu_keyboard()
            )
            return
        
        text = "🎁 <b>Активные промокоды BLACK RUSSIA:</b>\n\n"
        
        for i, promo in enumerate(promocodes, 1):
            text += f"<b>{i}. {promo['code']}</b>\n"
            if promo.get('description'):
                text += f"   {promo['description']}\n"
            if promo.get('reward'):
                text += f"   🎁 Награда: {promo['reward']}\n"
            text += "\n"
        
        text += "\n💡 Эти промокоды нужно вводить на сайте BLACK RUSSIA, а не в боте!"
        
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard()
        )
        logger.info(f"Список промокодов отправлен пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при показе промокодов: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при загрузке промокодов.",
            reply_markup=get_main_menu_keyboard()
        )


@router.callback_query(F.data == "craft_materials_show")
async def show_craft_materials_callback(callback: CallbackQuery):
    """Обработчик callback 'Материалы для крафта'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(callback, callback.message.bot, callback.from_user.id):
        return
    
    logger.info(f"Пользователь {callback.from_user.id} запросил материалы для крафта")
    
    # Обновляем статистику
    await update_user_activity(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.first_name,
        callback.from_user.last_name,
        "craft_materials"
    )
    
    try:
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(
                    text="🔗 Открыть форум",
                    url="https://forum.blackrussia.online/threads/black-russia-Локации-и-местоположения-компонентов-для-крафта-Система-спавна-компонентов.13246804/"
                )],
                [InlineKeyboardButton(text="◀️ Назад в меню крафтов", callback_data="back_to_crafts_menu")]
            ]
        )
        
        await callback.message.edit_text(
            "🔨 <b>Материалы для крафта</b>\n\n"
            "📋 Информация о локациях и местоположениях компонентов для крафта находится на форуме.\n\n"
            "Нажмите на кнопку ниже, чтобы перейти на форум:",
            parse_mode="HTML",
            reply_markup=keyboard
        )
        await callback.answer()
        logger.info(f"Ссылка на форум отправлена пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при показе материалов для крафта: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка.",
            reply_markup=get_back_to_crafts_menu_keyboard()
        )
        await callback.answer("❌ Произошла ошибка", show_alert=True)


# Обработчики для крафтов
@router.message(F.text == "⚙️ Крафты")
async def crafts_menu_start(message: Message):
    """Обработчик кнопки 'Крафты' - показывает подменю"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} выбрал 'Крафты'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "crafts_menu"
    )
    
    try:
        await message.answer(
            "⚙️ <b>Крафты</b>\n\nВыберите действие:",
            parse_mode="HTML",
            reply_markup=get_crafts_menu_keyboard()
        )
        logger.info(f"Меню крафтов отправлено пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при показе меню крафтов: {e}", exc_info=True)


@router.callback_query(F.data == "crafts_search_start")
async def craft_search_start_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик callback 'Крафты'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(callback, callback.message.bot, callback.from_user.id):
        return
    
    logger.info(f"Пользователь {callback.from_user.id} выбрал 'Крафты'")
    
    # Обновляем статистику
    await update_user_activity(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.first_name,
        callback.from_user.last_name,
        "crafts_search"
    )
    
    try:
        await state.set_state(CraftStates.waiting_for_craft_name)
        await callback.message.edit_text(
            "⚙️ Введите название предмета для поиска рецепта крафта:\n\n"
            "Например: Балалайка, Алюминий, Двигатель и т.д.",
            reply_markup=get_crafts_keyboard()
        )
        await callback.answer()
        logger.info(f"Запрос на ввод названия крафта отправлен пользователю {callback.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при запуске поиска крафтов: {e}", exc_info=True)
        await callback.answer("❌ Произошла ошибка", show_alert=True)


@router.message(CraftStates.waiting_for_craft_name)
async def search_craft(message: Message, state: FSMContext):
    """Поиск крафта по названию"""
    query = message.text.strip()
    logger.info(f"Пользователь {message.from_user.id} ищет крафт: '{query}'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "craft_search"
    )
    
    if not query or len(query) < 2:
        await message.answer(
            "❌ Слишком короткий запрос. Введите минимум 2 символа.",
            reply_markup=get_crafts_keyboard()
        )
        return
    
    try:
        crafts = await db.search_crafts(query, limit=10)
        logger.info(f"Найдено крафтов для запроса '{query}': {len(crafts)}")
        
        if not crafts:
            await message.answer(
                f"❌ Крафты по запросу '{query}' не найдены.\n\n"
                "Попробуйте ввести другое название.",
                reply_markup=get_crafts_keyboard()
            )
            return
        
        if len(crafts) == 1:
            # Если найден один крафт, показываем его информацию
            await show_craft_info(message, crafts[0], state)
        else:
            # Если найдено несколько, показываем список
            text = f"🔍 Найдено крафтов: {len(crafts)}\n\n"
            text += "Выберите нужный предмет:\n\n"
            
            buttons = []
            for craft in crafts:
                display_name = craft['item_name']
                if len(display_name) > 50:
                    display_name = display_name[:47] + "..."
            buttons.append([InlineKeyboardButton(
                text=display_name,
                callback_data=f"craft:{craft['internal_id']}"
            )])
            
            buttons.append([InlineKeyboardButton(
                text="◀️ Назад",
                callback_data="back_to_crafts_menu"
            )])
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
            
            await message.answer(text, reply_markup=keyboard)
            await state.clear()
            logger.info(f"Список из {len(crafts)} крафтов отправлен пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при поиске крафтов: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при поиске. Попробуйте позже.",
            reply_markup=get_crafts_keyboard()
        )


@router.callback_query(F.data.startswith("craft:"))
async def show_craft_by_id(callback: CallbackQuery, state: FSMContext):
    """Показать информацию о крафте по ID"""
    try:
        internal_id = int(callback.data.split(":")[1])
        logger.info(f"Пользователь {callback.from_user.id} запросил крафт ID: {internal_id}")
        
        craft = await db.get_craft_by_id(internal_id)
        
        if not craft:
            logger.warning(f"Крафт с ID {internal_id} не найден")
            await callback.answer("❌ Крафт не найден!", show_alert=True)
            return
        
        await show_craft_info(callback.message, craft, state, is_callback=True)
        await callback.answer()
    except ValueError as e:
        logger.error(f"Ошибка парсинга craft_id из callback_data '{callback.data}': {e}")
        await callback.answer("Ошибка данных", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при показе информации о крафте: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


async def show_craft_info(message: Message, craft: Dict, state: FSMContext, is_callback: bool = False):
    """Показать информацию о крафте"""
    try:
        text = f"⚙️ <b>{craft['item_name']}</b>\n\n"
        
        if craft.get('item_description'):
            text += f"📋 <b>Описание:</b>\n{craft['item_description']}\n\n"
        
        text += "─" * 30 + "\n\n"
        text += f"🔧 <b>Рецепт крафта:</b>\n\n"
        
        components = craft.get('components', [])
        if components:
            for i, component in enumerate(components, 1):
                component_name = component.get('name', 'Неизвестно')
                quantity = component.get('quantity', 0)
                text += f"{i}. {component_name} × {quantity}\n"
        else:
            text += "Компоненты не указаны\n"
        
        text += "\n" + "─" * 30 + "\n\n"
        text += f"💰 <b>Стоимость:</b> {craft.get('crafting_cost', 0):,} ₽\n"
        text += f"⭐ <b>Опыт:</b> {craft.get('crafting_exp', 0):,}\n"
        
        time_sec = craft.get('crafting_time_sec', 0)
        if time_sec > 0:
            minutes = time_sec // 60
            seconds = time_sec % 60
            if minutes > 0:
                text += f"⏱ <b>Время:</b> {minutes} мин {seconds} сек\n"
            else:
                text += f"⏱ <b>Время:</b> {seconds} сек\n"
        
        chance = craft.get('crafting_chance_percent', 0)
        if chance > 0:
            chance_percent = int(chance * 100)
            text += f"🎲 <b>Шанс успеха:</b> {chance_percent}%\n"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_crafts_menu")]
        ])
        
        if is_callback:
            try:
                await message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
            except:
                await message.delete()
                await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
        else:
            await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
            await state.clear()
        
        logger.info(f"Информация о крафте {craft['internal_id']} отправлена пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при формировании информации о крафте: {e}", exc_info=True)
        await message.answer("❌ Произошла ошибка при отображении информации.", reply_markup=get_crafts_keyboard())


@router.callback_query(F.data == "back_to_crafts_menu")
async def back_to_crafts_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в меню крафтов"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся в меню крафтов")
    try:
        await state.clear()
        
        try:
            # Пытаемся отредактировать сообщение
            await callback.message.edit_text(
                "⚙️ <b>Крафты</b>\n\nВыберите действие:",
                parse_mode="HTML",
                reply_markup=get_crafts_menu_keyboard()
            )
            logger.info(f"Сообщение отредактировано для пользователя {callback.from_user.id}")
        except Exception as e:
            # Если не удалось отредактировать (например, это фото), отправляем новое сообщение
            logger.debug(f"Не удалось отредактировать сообщение: {e}, отправляем новое")
            try:
                await callback.message.delete()
            except:
                pass
            await callback.message.answer(
                "⚙️ <b>Крафты</b>\n\nВыберите действие:",
                parse_mode="HTML",
                reply_markup=get_crafts_menu_keyboard()
            )
            logger.info(f"Новое сообщение отправлено пользователю {callback.from_user.id}")
        
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате в меню крафтов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_main", CraftStates.waiting_for_craft_name)
async def back_to_main_from_craft_search(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню из режима поиска крафтов"""
    logger.info(f"Пользователь {callback.from_user.id} вернулся в главное меню из поиска крафтов")
    await back_to_main(callback, state)


# Обработчики для онлайн серверов
@router.message(F.text == "🖥️ Онлайн серверов")
async def show_servers_menu(message: Message):
    """Показать меню выбора действия с онлайн серверов"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} открыл меню онлайн серверов")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "servers_online_menu"
    )
    
    text = "🖥️ <b>Онлайн серверов Black Russia</b>\n\n"
    text += "Чтобы показать онлайн определенного сервера введите его номер или название на Английском\n\n"
    text += "─" * 30 + "\n\n"
    text += "Выберите действие:"
    
    await message.answer(text, parse_mode="HTML", reply_markup=get_servers_online_keyboard())


@router.callback_query(F.data == "back_to_servers_menu")
async def back_to_servers_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в меню онлайн серверов"""
    await state.clear()
    text = "🖥️ <b>Онлайн серверов Black Russia</b>\n\n"
    text += "Чтобы показать онлайн определенного сервера введите его номер или название на Английском\n\n"
    text += "─" * 30 + "\n\n"
    text += "Выберите действие:"
    
    try:
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_servers_online_keyboard())
    except:
        await callback.message.answer(text, parse_mode="HTML", reply_markup=get_servers_online_keyboard())
    await callback.answer()


@router.callback_query(F.data == "server_search_start")
async def server_search_start(callback: CallbackQuery, state: FSMContext):
    """Начать поиск сервера"""
    logger.info(f"Пользователь {callback.from_user.id} начал поиск сервера")
    
    await state.set_state(ServerStates.waiting_for_server_search)
    
    text = "🔍 <b>Поиск сервера</b>\n\n"
    text += "Введите номер сервера (например: 43) или название на английском (например: RED, GREEN, BLUE).\n\n"
    text += "─" * 30
    
    try:
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_server_search_keyboard())
    except:
        await callback.message.answer(text, parse_mode="HTML", reply_markup=get_server_search_keyboard())
    await callback.answer()


@router.callback_query(F.data == "servers_top10")
async def show_top10_servers(callback: CallbackQuery):
    """Показать топ 10 лучших серверов"""
    logger.info(f"Пользователь {callback.from_user.id} запросил топ 10 лучших серверов")
    
    try:
        server_api = BlackRussiaServer()
        servers = await server_api.get_all_servers_online()
        
        if not servers:
            await callback.answer("❌ Не удалось получить информацию об онлайне серверов", show_alert=True)
            return
        
        # Сортируем по онлайну (от большего к меньшему)
        servers_sorted = sorted(servers, key=lambda x: x.get('online', 0), reverse=True)
        
        text = "🏆 <b>Топ 10 лучших серверов</b>\n\n"
        text += "─" * 30 + "\n\n"
        
        for i, server in enumerate(servers_sorted[:10], 1):
            name = server.get('name', 'N/A')
            online = server.get('online', 0)
            max_online = server.get('max_online', 0)
            server_id = server.get('id', 0)
            
            # Эмодзи в зависимости от заполненности
            if online >= max_online:
                emoji = "🔴"
            elif online >= max_online * 0.9:
                emoji = "🟠"
            elif online >= max_online * 0.7:
                emoji = "🟡"
            else:
                emoji = "🟢"
            
            percent = int((online / max_online * 100)) if max_online > 0 else 0
            
            if online > max_online:
                queue = online - max_online
                text += f"{i}. {emoji} <b>{name}</b> (ID: {server_id})\n"
                text += f"   👥 Онлайн: <b>{max_online:,}/{max_online:,}</b> ({percent}%)\n"
                text += f"   ⏳ В очереди: <b>{queue:,}</b> игроков\n\n"
            else:
                text += f"{i}. {emoji} <b>{name}</b> (ID: {server_id})\n"
                text += f"   👥 Онлайн: <b>{online:,}/{max_online:,}</b> ({percent}%)\n\n"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_servers_menu")]
        ])
        
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка при получении топ 10 серверов: {e}", exc_info=True)
        await callback.answer("❌ Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "servers_bottom10")
async def show_bottom10_servers(callback: CallbackQuery):
    """Показать топ 10 худших серверов"""
    logger.info(f"Пользователь {callback.from_user.id} запросил топ 10 худших серверов")
    
    try:
        server_api = BlackRussiaServer()
        servers = await server_api.get_all_servers_online()
        
        if not servers:
            await callback.answer("❌ Не удалось получить информацию об онлайне серверов", show_alert=True)
            return
        
        # Сортируем по онлайну (от меньшего к большему)
        servers_sorted = sorted(servers, key=lambda x: x.get('online', 0))
        
        text = "📉 <b>Топ 10 худших серверов</b>\n\n"
        text += "─" * 30 + "\n\n"
        
        for i, server in enumerate(servers_sorted[:10], 1):
            name = server.get('name', 'N/A')
            online = server.get('online', 0)
            max_online = server.get('max_online', 0)
            server_id = server.get('id', 0)
            
            # Эмодзи в зависимости от заполненности
            if online >= max_online:
                emoji = "🔴"
            elif online >= max_online * 0.9:
                emoji = "🟠"
            elif online >= max_online * 0.7:
                emoji = "🟡"
            else:
                emoji = "🟢"
            
            percent = int((online / max_online * 100)) if max_online > 0 else 0
            
            if online > max_online:
                queue = online - max_online
                text += f"{i}. {emoji} <b>{name}</b> (ID: {server_id})\n"
                text += f"   👥 Онлайн: <b>{max_online:,}/{max_online:,}</b> ({percent}%)\n"
                text += f"   ⏳ В очереди: <b>{queue:,}</b> игроков\n\n"
            else:
                text += f"{i}. {emoji} <b>{name}</b> (ID: {server_id})\n"
                text += f"   👥 Онлайн: <b>{online:,}/{max_online:,}</b> ({percent}%)\n\n"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_servers_menu")]
        ])
        
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Ошибка при получении топ 10 худших серверов: {e}", exc_info=True)
        await callback.answer("❌ Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "servers_all")
async def show_all_servers(callback: CallbackQuery):
    """Показать онлайн всех серверов"""
    logger.info(f"Пользователь {callback.from_user.id} запросил онлайн всех серверов")
    
    try:
        server_api = BlackRussiaServer()
        servers = await server_api.get_all_servers_online()
        
        if not servers:
            await callback.answer("❌ Не удалось получить информацию об онлайне серверов", show_alert=True)
            return
        
        # Сортируем по ID (от 1 до конца)
        servers_sorted = sorted(servers, key=lambda x: x.get('id', 0))
        
        total_online = sum(s.get('online', 0) for s in servers_sorted)
        total_max = sum(s.get('max_online', 0) for s in servers_sorted)
        
        # Сначала отправляем общий онлайн
        header_text = "🖥️ <b>Онлайн серверов Black Russia</b>\n\n"
        header_text += "─" * 30 + "\n\n"
        header_text += f"📊 <b>Общий онлайн:</b> <b>{total_online:,}/{total_max:,}</b> игроков\n\n"
        header_text += "─" * 30 + "\n\n"
        
        await callback.message.edit_text(header_text, parse_mode="HTML")
        
        # Затем отправляем серверы частями (лимит Telegram - 4096 символов)
        MAX_MESSAGE_LENGTH = 3500  # Оставляем запас
        current_text = ""
        message_count = 0
        
        for server in servers_sorted:
            name = server.get('name', 'N/A')
            online = server.get('online', 0)
            max_online = server.get('max_online', 0)
            server_id = server.get('id', 0)
            
            # Эмодзи в зависимости от заполненности
            if online >= max_online:
                emoji = "🔴"  # Полный + очередь
            elif online >= max_online * 0.9:
                emoji = "🟠"  # Почти полный
            elif online >= max_online * 0.7:
                emoji = "🟡"  # Средний
            else:
                emoji = "🟢"  # Много места
            
            # Процент заполненности
            percent = int((online / max_online * 100)) if max_online > 0 else 0
            
            # Формируем строку с онлайном
            if online > max_online:
                # Если онлайн больше максимума, значит есть очередь
                queue = online - max_online
                server_text = f"{emoji} <b>{name}</b> (ID: {server_id})\n"
                server_text += f"   👥 Онлайн: <b>{max_online:,}/{max_online:,}</b> ({percent}%)\n"
                server_text += f"   ⏳ В очереди: <b>{queue:,}</b> игроков\n\n"
            else:
                server_text = f"{emoji} <b>{name}</b> (ID: {server_id})\n"
                server_text += f"   👥 Онлайн: <b>{online:,}/{max_online:,}</b> ({percent}%)\n\n"
            
            # Проверяем, не превысит ли добавление этого сервера лимит
            if len(current_text) + len(server_text) > MAX_MESSAGE_LENGTH:
                # Отправляем текущую часть
                if current_text:
                    await callback.message.answer(current_text, parse_mode="HTML")
                    message_count += 1
                current_text = server_text
            else:
                current_text += server_text
        
        # Отправляем оставшуюся часть
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_servers_menu")]
        ])
        
        if current_text:
            await callback.message.answer(current_text, parse_mode="HTML", reply_markup=keyboard)
        
        await callback.answer()
        logger.info(f"Информация об онлайне всех серверов отправлена пользователю {callback.from_user.id} ({message_count + 1} сообщений)")
        
    except Exception as e:
        logger.error(f"Ошибка при получении онлайна всех серверов: {e}", exc_info=True)
        await callback.answer("❌ Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "server_chart_period")
async def server_chart_period_select(callback: CallbackQuery):
    """Выбор периода для графика онлайна"""
    logger.info(f"Пользователь {callback.from_user.id} выбрал график онлайна")
    
    text = "📊 <b>График онлайна серверов</b>\n\n"
    text += "Выберите период для отображения графика:"
    
    try:
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_server_chart_period_keyboard())
    except:
        await callback.message.answer(text, parse_mode="HTML", reply_markup=get_server_chart_period_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("chart_period:"))
async def generate_server_chart(callback: CallbackQuery):
    """Генерация и отправка графика онлайна"""
    period = callback.data.split(":")[1]  # day, week, month
    logger.info(f"Пользователь {callback.from_user.id} запросил график за период: {period}")
    
    try:
        # Получаем данные из базы
        hours = 24 if period == 'day' else (168 if period == 'week' else 720)
        history = await db.get_total_online_history(hours=hours)
        
        if not history or len(history) < 2:
            await callback.answer("❌ Недостаточно данных для построения графика", show_alert=True)
            return
        
        # Генерируем график
        chart_path = generate_online_chart(history, period)
        
        if not chart_path:
            await callback.answer("❌ Ошибка при создании графика", show_alert=True)
            return
        
        # Отправляем график
        period_names = {
            'day': 'день',
            'week': 'неделю',
            'month': 'месяц'
        }
        
        caption = f"📊 <b>График онлайна серверов за {period_names.get(period, period)}</b>\n\n"
        caption += f"Период: последние {hours} часов\n"
        caption += f"Точек данных: {len(history)}"
        
        photo = FSInputFile(chart_path)
        await callback.message.answer_photo(
            photo=photo,
            caption=caption,
            parse_mode="HTML",
            reply_markup=get_server_chart_period_keyboard()
        )
        
        # Удаляем временный файл
        try:
            os.remove(chart_path)
        except:
            pass
        
        await callback.answer()
        logger.info(f"График онлайна отправлен пользователю {callback.from_user.id}")
        
    except Exception as e:
        logger.error(f"Ошибка при генерации графика: {e}", exc_info=True)
        await callback.answer("❌ Произошла ошибка при создании графика", show_alert=True)


def generate_online_chart(history: list, period: str) -> str:
    """
    Генерация графика онлайна с равномерно распределенными метками по оси X.
    Метки распределяются равномерно независимо от реального времени данных (как на сайте).
    """
    try:
        # Подготовка данных
        timestamps = []
        online_values = []
        
        for item in history:
            timestamp_str = item['timestamp']
            try:
                # Парсим timestamp как московское время
                ts = moscow_from_str(timestamp_str).replace(tzinfo=None)
                timestamps.append(ts)
                online_values.append(float(item['total_online']))
            except Exception as e:
                logger.warning(f"Ошибка парсинга timestamp '{timestamp_str}': {e}")
                continue
        
        if not timestamps or not online_values:
            logger.error("Нет валидных данных для построения графика")
            return None
        
        # Создание графика
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # КЛЮЧЕВАЯ ИДЕЯ: Используем индексы данных для равномерного распределения по оси X
        # Это аналогично тому, как Chart.js работает на сайте - равномерное распределение независимо от времени
        data_indices = list(range(len(timestamps)))
        
        # Построение графика по индексам (равномерное распределение)
        ax.plot(data_indices, online_values, linewidth=2, color='#4CAF50', marker='o', markersize=3)
        ax.fill_between(data_indices, online_values, alpha=0.3, color='#4CAF50')
        
        # Настройка графика
        ax.set_title('Онлайн серверов BLACK RUSSIA', fontsize=16, fontweight='bold', pad=20)
        ax.set_xlabel('Время', fontsize=12)
        ax.set_ylabel('Онлайн игроков', fontsize=12)
        ax.grid(True, alpha=0.3, linestyle='--')
        
        # Устанавливаем границы оси X
        if len(data_indices) > 0:
            x_min = 0
            x_max = len(data_indices) - 1
            ax.set_xlim(x_min - 0.5, x_max + 0.5)
        
        # Определяем количество меток и формат в зависимости от периода
        if period == 'day':
            num_ticks = 7
            date_format = '%H:%M'
        elif period == 'week':
            num_ticks = 7
            date_format = '%d.%m'
        elif period == 'month':
            num_ticks = 8
            date_format = '%d.%m'
        else:
            num_ticks = 7
            date_format = '%H:%M'
        
        # Создаем равномерно распределенные метки по индексам данных
        # Метки будут равномерно распределены по всей длине оси X
        tick_indices = []
        tick_labels = []
        
        if len(data_indices) > 1:
            # Равномерно распределяем метки по индексам
            step = (len(data_indices) - 1) / (num_ticks - 1) if num_ticks > 1 else 0
            
            for i in range(num_ticks):
                # Вычисляем индекс данных для метки
                idx = int(round(i * step))
                if idx >= len(data_indices):
                    idx = len(data_indices) - 1
                
                tick_indices.append(idx)
                # Берем реальное время из данных для подписи метки
                tick_labels.append(timestamps[idx].strftime(date_format))
        else:
            # Fallback для одного значения
            tick_indices = [0]
            tick_labels = [timestamps[0].strftime(date_format)]
        
        # Устанавливаем метки на оси X
        ax.set_xticks(tick_indices)
        ax.set_xticklabels(tick_labels, rotation=45, ha='right')
        ax.tick_params(axis='x', labelsize=9)
        
        # Настройка размера меток для оси Y
        ax.tick_params(axis='y', labelsize=9)
        
        # Увеличиваем отступ снизу для меток времени, чтобы они не обрезались
        plt.subplots_adjust(bottom=0.15)
        
        # Важно: применяем изменения перед сохранением
        plt.draw()
        
        # Добавление подписей
        if online_values:
            max_online = max(online_values)
            min_online = min(online_values)
            avg_online = sum(online_values) / len(online_values)
            
            ax.text(0.02, 0.98, 
                    f'Макс: {max_online:,}\nМин: {min_online:,}\nСред: {int(avg_online):,}',
                    transform=ax.transAxes,
                    fontsize=10,
                    verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        # Добавление водяного знака по центру графика
        ax.text(0.5, 0.5,
                '@br_blackhelper_bot',
                transform=ax.transAxes,
                fontsize=48,
                fontweight='bold',
                horizontalalignment='center',
                verticalalignment='center',
                alpha=0.15,
                color='gray',
                style='italic',
                rotation=0)
        
        plt.tight_layout()
        
        # Сохранение в файл
        chart_dir = "charts"
        os.makedirs(chart_dir, exist_ok=True)
        
        filename = f"online_chart_{period}_{moscow_strftime(moscow_now(), '%Y%m%d_%H%M%S')}.png"
        chart_path = os.path.join(chart_dir, filename)
        
        plt.savefig(chart_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        return chart_path
        
    except Exception as e:
        logger.error(f"Ошибка при генерации графика: {e}", exc_info=True)
        return None


@router.message(ServerStates.waiting_for_server_search)
async def search_server(message: Message, state: FSMContext):
    """Поиск конкретного сервера по номеру или названию"""
    query = message.text.strip()
    logger.info(f"Пользователь {message.from_user.id} ищет сервер: '{query}'")
    
    try:
        server_api = BlackRussiaServer()
        servers = await server_api.get_all_servers_online()
        
        if not servers:
            await message.answer(
                "❌ Не удалось получить информацию об онлайне серверов.\n"
                "Попробуйте позже.",
                reply_markup=get_server_search_keyboard()
            )
            return
        
        # Пробуем найти по ID
        found_server = None
        try:
            server_id = int(query)
            for server in servers:
                if server.get('id') == server_id:
                    found_server = server
                    break
        except ValueError:
            # Если не число, ищем по названию
            query_lower = query.lower()
            for server in servers:
                name = server.get('name', '').lower()
                if name == query_lower or query_lower in name:
                    found_server = server
                    break
        
        if not found_server:
            await message.answer(
                f"❌ Сервер '{query}' не найден.\n\n"
                "Попробуйте ввести номер сервера (например: 43) или название на английском (например: RED).",
                reply_markup=get_server_search_keyboard()
            )
            return
        
        # Формируем информацию о сервере
        name = found_server.get('name', 'N/A')
        online = found_server.get('online', 0)
        max_online = found_server.get('max_online', 0)
        server_id = found_server.get('id', 0)
        
        # Эмодзи в зависимости от заполненности
        if online >= max_online:
            emoji = "🔴"
        elif online >= max_online * 0.9:
            emoji = "🟠"
        elif online >= max_online * 0.7:
            emoji = "🟡"
        else:
            emoji = "🟢"
        
        percent = int((online / max_online * 100)) if max_online > 0 else 0
        
        text = f"🖥️ <b>Информация о сервере</b>\n\n"
        text += "─" * 30 + "\n\n"
        text += f"{emoji} <b>{name}</b> (ID: {server_id})\n\n"
        
        if online > max_online:
            queue = online - max_online
            text += f"👥 <b>Онлайн:</b> <b>{max_online:,}/{max_online:,}</b> ({percent}%)\n"
            text += f"⏳ <b>В очереди:</b> <b>{queue:,}</b> игроков\n"
        else:
            text += f"👥 <b>Онлайн:</b> <b>{online:,}/{max_online:,}</b> ({percent}%)\n"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_servers_menu")]
        ])
        
        await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
        await state.clear()
        logger.info(f"Информация о сервере {server_id} отправлена пользователю {message.from_user.id}")
        
    except Exception as e:
        logger.error(f"Ошибка при поиске сервера: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при поиске сервера.\n"
            "Попробуйте позже.",
            reply_markup=get_server_search_keyboard()
        )


# Обработчики для BLACK PASS
@router.message(F.text == "🎫 BLACK PASS")
async def black_pass_start(message: Message):
    """Обработчик кнопки 'BLACK PASS'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} выбрал 'BLACK PASS'")
    
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "black_pass"
    )
    
    text = "🎫 <b>BLACK PASS</b>\n\n"
    text += "Выберите раздел:"
    
    await message.answer(text, parse_mode="HTML", reply_markup=get_black_pass_keyboard())


@router.callback_query(F.data == "back_to_black_pass")
async def back_to_black_pass(callback: CallbackQuery):
    """Возврат к меню BLACK PASS"""
    await callback.answer()
    text = "🎫 <b>BLACK PASS</b>\n\n"
    text += "Выберите раздел:"
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_black_pass_keyboard())


@router.callback_query(F.data == "bp_season_info")
async def show_season_info(callback: CallbackQuery):
    """Показать информацию о текущем сезоне"""
    await callback.answer()
    
    try:
        season = await db.get_current_black_pass_season()
        if not season:
            await callback.message.edit_text(
                "❌ Информация о сезоне не найдена.",
                reply_markup=get_back_to_black_pass_keyboard()
            )
            return
        
        text = f"📊 <b>Информация о сезоне BLACK PASS</b>\n\n"
        text += f"🎯 <b>Сезон #{season['season_number']}</b>\n"
        text += f"📛 Название: <b>{season['season_name']}</b>\n"
        text += f"⏱ Длительность: <b>{season['season_days']}</b> дней\n\n"
        text += f"📅 <b>Ежедневные задачи:</b>\n"
        text += f"   • Премиум: {season['daily_tasks_premium_amount']}\n"
        text += f"   • Обычные: {season['daily_tasks_amount']}\n"
        text += f"   • Награда: {season['daily_tasks_reward']:,} опыта\n\n"
        text += f"📆 <b>Еженедельные задачи:</b>\n"
        text += f"   • Премиум: {season['weekly_tasks_premium_amount']}\n"
        text += f"   • Обычные: {season['weekly_tasks_amount']}\n"
        text += f"   • Награда: {season['weekly_tasks_reward']:,} опыта\n\n"
        text += f"⚡ Опыт за уровень: <b>{season['level_exp']:,}</b>\n"
        text += f"💰 Стоимость уровня: <b>{season['level_price']:,}</b> BC"
        
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_back_to_black_pass_keyboard())
    except Exception as e:
        logger.error(f"Ошибка при получении информации о сезоне: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка при получении информации о сезоне.",
            reply_markup=get_back_to_black_pass_keyboard()
        )


@router.callback_query(F.data == "bp_deluxe_rewards")
async def show_deluxe_rewards(callback: CallbackQuery):
    """Показать делюкс награды"""
    await callback.answer()
    
    try:
        rewards = await db.get_black_pass_deluxe_rewards()
        if not rewards:
            await callback.message.edit_text(
                "❌ Делюкс награды не найдены.",
                reply_markup=get_back_to_black_pass_keyboard()
            )
            return
        
        text = "⭐ <b>Делюкс награды BLACK PASS</b>\n\n"
        
        for reward in rewards:
            text += f"🎁 <b>{reward['name']}</b>\n"
            if reward.get('name_store'):
                text += f"   Магазин: {reward['name_store']}\n"
            if reward.get('count', 0) > 0:
                text += f"   Количество: {reward['count']}\n"
            if reward.get('subcount', 0) > 0:
                text += f"   Дополнительно: {reward['subcount']}\n"
            text += "\n"
        
        # Разбиваем сообщение, если оно слишком длинное
        if len(text) > 4000:
            parts = text.split("\n\n")
            current_part = ""
            for part in parts:
                if len(current_part) + len(part) > 4000:
                    await callback.message.answer(current_part, parse_mode="HTML")
                    current_part = part + "\n\n"
                else:
                    current_part += part + "\n\n"
            if current_part:
                await callback.message.answer(current_part, parse_mode="HTML", reply_markup=get_back_to_black_pass_keyboard())
        else:
            await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_back_to_black_pass_keyboard())
    except Exception as e:
        logger.error(f"Ошибка при получении делюкс наград: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка при получении делюкс наград.",
            reply_markup=get_back_to_black_pass_keyboard()
        )


@router.callback_query(F.data == "bp_premium_levels")
async def show_premium_levels(callback: CallbackQuery):
    """Показать премиум уровни"""
    await callback.answer()
    
    try:
        levels = await db.get_black_pass_premium_levels()
        if not levels:
            await callback.message.edit_text(
                "❌ Премиум уровни не найдены.",
                reply_markup=get_back_to_black_pass_keyboard()
            )
            return
        
        MAX_MESSAGE_LENGTH = 3500  # Оставляем запас для HTML тегов
        
        # Формируем уровни частями
        header = f"💎 <b>Премиум уровни BLACK PASS</b>\n\n"
        header += f"Всего уровней: <b>{len(levels)}</b>\n\n"
        current_text = header
        message_count = 0
        
        for level in levels:
            rarity_emoji = "⭐" * min(level.get('rarity', 0), 5)
            level_text = f"<b>Уровень {level['level_number']}</b> {rarity_emoji}\n"
            level_text += f"   {level['name']}\n"
            if level.get('description') and level['description'] != level['name']:
                level_text += f"   {level['description']}\n"
            if level.get('count', 0) > 0:
                level_text += f"   Количество: {level['count']}\n"
            level_text += "\n"
            
            # Проверяем, не превысит ли добавление этого уровня лимит
            if len(current_text) + len(level_text) > MAX_MESSAGE_LENGTH:
                # Отправляем текущую часть
                if message_count == 0:
                    await callback.message.edit_text(current_text, parse_mode="HTML")
                else:
                    await callback.message.answer(current_text, parse_mode="HTML")
                message_count += 1
                current_text = level_text
            else:
                current_text += level_text
        
        # Отправляем оставшуюся часть с клавиатурой
        if current_text:
            if message_count == 0:
                await callback.message.edit_text(current_text, parse_mode="HTML", reply_markup=get_back_to_black_pass_keyboard())
            else:
                await callback.message.answer(current_text, parse_mode="HTML", reply_markup=get_back_to_black_pass_keyboard())
    except Exception as e:
        logger.error(f"Ошибка при получении премиум уровней: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка при получении премиум уровней.",
            reply_markup=get_back_to_black_pass_keyboard()
        )


@router.callback_query(F.data == "bp_standard_levels")
async def show_standard_levels(callback: CallbackQuery):
    """Показать стандартные уровни"""
    await callback.answer()
    
    try:
        levels = await db.get_black_pass_standard_levels()
        if not levels:
            await callback.message.edit_text(
                "❌ Стандартные уровни не найдены.",
                reply_markup=get_back_to_black_pass_keyboard()
            )
            return
        
        MAX_MESSAGE_LENGTH = 3500  # Оставляем запас для HTML тегов
        
        # Формируем уровни частями
        header = f"📋 <b>Стандартные уровни BLACK PASS</b>\n\n"
        header += f"Всего уровней: <b>{len(levels)}</b>\n\n"
        current_text = header
        message_count = 0
        
        for level in levels:
            rarity_emoji = "⭐" * min(level.get('rarity', 0), 5)
            level_text = f"<b>Уровень {level['level_number']}</b> {rarity_emoji}\n"
            level_text += f"   {level['name']}\n"
            if level.get('description') and level['description'] != level['name']:
                level_text += f"   {level['description']}\n"
            if level.get('count', 0) > 0:
                level_text += f"   Количество: {level['count']}\n"
            level_text += "\n"
            
            # Проверяем, не превысит ли добавление этого уровня лимит
            if len(current_text) + len(level_text) > MAX_MESSAGE_LENGTH:
                # Отправляем текущую часть
                if message_count == 0:
                    await callback.message.edit_text(current_text, parse_mode="HTML")
                else:
                    await callback.message.answer(current_text, parse_mode="HTML")
                message_count += 1
                current_text = level_text
            else:
                current_text += level_text
        
        # Отправляем оставшуюся часть с клавиатурой
        if current_text:
            if message_count == 0:
                await callback.message.edit_text(current_text, parse_mode="HTML", reply_markup=get_back_to_black_pass_keyboard())
            else:
                await callback.message.answer(current_text, parse_mode="HTML", reply_markup=get_back_to_black_pass_keyboard())
    except Exception as e:
        logger.error(f"Ошибка при получении стандартных уровней: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка при получении стандартных уровней.",
            reply_markup=get_back_to_black_pass_keyboard()
        )


@router.callback_query(F.data == "bp_tasks")
async def show_tasks_menu(callback: CallbackQuery):
    """Показать меню задач"""
    await callback.answer()
    text = "✅ <b>Задачи BLACK PASS</b>\n\n"
    text += "Выберите тип задач:"
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_black_pass_tasks_keyboard())


@router.callback_query(F.data == "bp_tasks_daily")
async def show_daily_tasks(callback: CallbackQuery):
    """Показать ежедневные задачи"""
    await callback.answer()
    
    try:
        # Получаем текущий сезон
        season = await db.get_current_black_pass_season()
        if not season:
            await callback.message.edit_text(
                "❌ Информация о сезоне не найдена.",
                reply_markup=get_black_pass_tasks_keyboard()
            )
            return
        
        season_number = season['season_number']
        
        # Получаем все ежедневные задачи для текущего сезона
        all_daily_types = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
        all_tasks = []
        for task_type in all_daily_types:
            tasks_by_type = await db.get_black_pass_tasks(season_number=season_number, task_type=task_type)
            all_tasks.extend(tasks_by_type)
        
        if not all_tasks:
            await callback.message.edit_text(
                "❌ Ежедневные задачи не найдены.",
                reply_markup=get_black_pass_tasks_keyboard()
            )
            return
        
        MAX_MESSAGE_LENGTH = 3500  # Оставляем запас для HTML тегов
        
        # Формируем задачи частями
        header = "📅 <b>Ежедневные задачи</b>\n\n"
        current_text = header
        message_count = 0
        
        for task in all_tasks:
            task_text = f"✅ <b>{task['description']}</b>\n"
            if task.get('requirement_description'):
                task_text += f"   {task['requirement_description']} {task.get('count', 0)}\n"
            task_text += f"   Награда: <b>{task.get('award', 0):,}</b> опыта\n\n"
            
            # Проверяем, не превысит ли добавление этой задачи лимит
            if len(current_text) + len(task_text) > MAX_MESSAGE_LENGTH:
                # Отправляем текущую часть
                if message_count == 0:
                    await callback.message.edit_text(current_text, parse_mode="HTML")
                else:
                    await callback.message.answer(current_text, parse_mode="HTML")
                message_count += 1
                current_text = task_text
            else:
                current_text += task_text
        
        # Отправляем оставшуюся часть с клавиатурой
        if current_text:
            if message_count == 0:
                await callback.message.edit_text(current_text, parse_mode="HTML", reply_markup=get_black_pass_tasks_keyboard())
            else:
                await callback.message.answer(current_text, parse_mode="HTML", reply_markup=get_black_pass_tasks_keyboard())
    except Exception as e:
        logger.error(f"Ошибка при получении ежедневных задач: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка при получении ежедневных задач.",
            reply_markup=get_black_pass_tasks_keyboard()
        )


@router.callback_query(F.data == "bp_tasks_weekly")
async def show_weekly_tasks(callback: CallbackQuery):
    """Показать еженедельные задачи"""
    await callback.answer()
    
    try:
        # Получаем текущий сезон
        season = await db.get_current_black_pass_season()
        if not season:
            await callback.message.edit_text(
                "❌ Информация о сезоне не найдена.",
                reply_markup=get_black_pass_tasks_keyboard()
            )
            return
        
        season_number = season['season_number']
        tasks = await db.get_black_pass_tasks(season_number=season_number, task_type=3)  # typeId 3 = еженедельные
        
        if not tasks:
            await callback.message.edit_text(
                "❌ Еженедельные задачи не найдены.",
                reply_markup=get_black_pass_tasks_keyboard()
            )
            return
        
        MAX_MESSAGE_LENGTH = 3500  # Оставляем запас для HTML тегов
        
        # Формируем задачи частями
        header = "📆 <b>Еженедельные задачи</b>\n\n"
        current_text = header
        message_count = 0
        
        for task in tasks:
            task_text = f"✅ <b>{task['description']}</b>\n"
            if task.get('requirement_description'):
                task_text += f"   {task['requirement_description']} {task.get('count', 0)}\n"
            task_text += f"   Награда: <b>{task.get('award', 0):,}</b> опыта\n\n"
            
            # Проверяем, не превысит ли добавление этой задачи лимит
            if len(current_text) + len(task_text) > MAX_MESSAGE_LENGTH:
                # Отправляем текущую часть
                if message_count == 0:
                    await callback.message.edit_text(current_text, parse_mode="HTML")
                else:
                    await callback.message.answer(current_text, parse_mode="HTML")
                message_count += 1
                current_text = task_text
            else:
                current_text += task_text
        
        # Отправляем оставшуюся часть с клавиатурой
        if current_text:
            if message_count == 0:
                await callback.message.edit_text(current_text, parse_mode="HTML", reply_markup=get_black_pass_tasks_keyboard())
            else:
                await callback.message.answer(current_text, parse_mode="HTML", reply_markup=get_black_pass_tasks_keyboard())
    except Exception as e:
        logger.error(f"Ошибка при получении еженедельных задач: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка при получении еженедельных задач.",
            reply_markup=get_black_pass_tasks_keyboard()
        )


@router.callback_query(F.data == "bp_tasks_all")
async def show_all_tasks(callback: CallbackQuery):
    """Показать все задачи"""
    await callback.answer()
    
    try:
        # Получаем текущий сезон
        season = await db.get_current_black_pass_season()
        if not season:
            await callback.message.edit_text(
                "❌ Информация о сезоне не найдена.",
                reply_markup=get_black_pass_tasks_keyboard()
            )
            return
        
        season_number = season['season_number']
        tasks = await db.get_black_pass_tasks(season_number=season_number)
        
        if not tasks:
            await callback.message.edit_text(
                "❌ Задачи не найдены.",
                reply_markup=get_black_pass_tasks_keyboard()
            )
            return
        
        # Группируем по типам
        daily_tasks = [t for t in tasks if t['type_id'] in [4, 5, 6, 7, 8, 9, 10, 11, 12, 13]]
        weekly_tasks = [t for t in tasks if t['type_id'] == 3]
        
        text = "📋 <b>Все задачи BLACK PASS</b>\n\n"
        text += f"📅 Ежедневные: <b>{len(daily_tasks)}</b>\n"
        text += f"📆 Еженедельные: <b>{len(weekly_tasks)}</b>\n\n"
        text += "Используйте кнопки выше для просмотра задач по типам."
        
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_black_pass_tasks_keyboard())
    except Exception as e:
        logger.error(f"Ошибка при получении всех задач: {e}", exc_info=True)
        await callback.message.edit_text(
            "❌ Произошла ошибка при получении задач.",
            reply_markup=get_black_pass_tasks_keyboard()
        )


@router.callback_query(F.data == "bp_search_level")
async def start_level_search(callback: CallbackQuery, state: FSMContext):
    """Начать поиск награды"""
    await callback.answer()
    await state.set_state(BlackPassStates.waiting_for_level_search)
    
    text = "🔍 <b>Поиск награды</b>\n\n"
    text += "Введите название награды для поиска:"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Отмена", callback_data="cancel_level_search")]
    ])
    
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)


@router.callback_query(F.data == "cancel_level_search")
async def cancel_level_search(callback: CallbackQuery, state: FSMContext):
    """Отмена поиска награды"""
    await callback.answer()
    await state.clear()
    text = "🎫 <b>BLACK PASS</b>\n\n"
    text += "Выберите раздел:"
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=get_black_pass_keyboard())


@router.message(BlackPassStates.waiting_for_level_search)
async def search_level(message: Message, state: FSMContext):
    """Поиск награды по названию"""
    query = message.text.strip()
    
    if not query:
        await message.answer("Пожалуйста, введите название награды для поиска.")
        return
    
    try:
        results = await db.search_black_pass_levels(query)
        
        if not results:
            await message.answer(
                f"❌ Награды по запросу '<b>{query}</b>' не найдены.\n\n"
                "Попробуйте другой запрос.",
                parse_mode="HTML",
                reply_markup=get_back_to_black_pass_keyboard()
            )
            await state.clear()
            return
        
        text = f"🔍 <b>Результаты поиска: '{query}'</b>\n\n"
        text += f"Найдено: <b>{len(results)}</b> наград\n\n"
        
        for result in results[:15]:  # Показываем первые 15 результатов
            text += f"<b>Уровень {result['level_number']}</b>\n"
            text += f"   {result['name']}\n"
            if result.get('description') and result['description'] != result['name']:
                text += f"   {result['description']}\n"
            if result.get('count', 0) > 0:
                text += f"   Количество: {result['count']}\n"
            text += "\n"
        
        if len(results) > 15:
            text += f"\n... и еще {len(results) - 15} результатов"
        
        await message.answer(text, parse_mode="HTML", reply_markup=get_back_to_black_pass_keyboard())
        await state.clear()
        logger.info(f"Поиск награды '{query}' выполнен пользователем {message.from_user.id}, найдено {len(results)} результатов")
    except Exception as e:
        logger.error(f"Ошибка при поиске награды: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при поиске награды.\n"
            "Попробуйте позже.",
            reply_markup=get_back_to_black_pass_keyboard()
        )
        await state.clear()


# Обработчики для рассылки (только для админов)
def is_admin(user_id: int) -> bool:
    """Проверка, является ли пользователь администратором"""
    return user_id in ADMIN_IDS


@router.callback_query(F.data == "misc_broadcast")
async def start_broadcast(callback: CallbackQuery, state: FSMContext):
    """Начать создание рассылки"""
    # Проверка прав доступа
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет прав доступа", show_alert=True)
        return
    
    logger.info(f"Админ {callback.from_user.id} начал создание рассылки")
    
    try:
        await state.set_state(BroadcastStates.choosing_broadcast_type)
        await callback.message.edit_text(
            "📢 <b>Рассылка сообщений</b>\n\n"
            "Выберите способ создания рассылки:",
            parse_mode="HTML",
            reply_markup=get_broadcast_type_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при запуске создания рассылки: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "broadcast_type:create")
async def broadcast_type_create(callback: CallbackQuery, state: FSMContext):
    """Выбрано создание нового сообщения"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет прав доступа", show_alert=True)
        return
    
    try:
        await state.set_state(BroadcastStates.waiting_for_message_text)
        await callback.message.edit_text(
            "✍️ <b>Создание сообщения</b>\n\n"
            "Введите текст сообщения для рассылки:",
            parse_mode="HTML",
            reply_markup=get_broadcast_cancel_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при выборе типа рассылки: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "broadcast_type:forward")
async def broadcast_type_forward(callback: CallbackQuery, state: FSMContext):
    """Выбрана пересылка сообщения"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет прав доступа", show_alert=True)
        return
    
    try:
        await state.set_state(BroadcastStates.waiting_for_forward_message)
        await callback.message.edit_text(
            "📤 <b>Пересылка сообщения</b>\n\n"
            "Перешлите сообщение из канала или чата, которое хотите разослать:",
            parse_mode="HTML",
            reply_markup=get_broadcast_cancel_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при выборе типа рассылки: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.message(BroadcastStates.waiting_for_message_text)
async def process_message_text(message: Message, state: FSMContext):
    """Обработка ввода текста сообщения"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав доступа")
        await state.clear()
        return
    
    try:
        await state.update_data(message_text=message.text)
        await state.set_state(BroadcastStates.waiting_for_message_image)
        
        await message.answer(
            "✅ Текст сообщения сохранен.\n\n"
            "Теперь отправьте изображение (если нужно) или нажмите /skip чтобы пропустить:",
            reply_markup=get_broadcast_cancel_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке текста сообщения: {e}", exc_info=True)
        await message.answer("Произошла ошибка", reply_markup=get_broadcast_cancel_keyboard())


@router.message(BroadcastStates.waiting_for_message_image)
async def process_message_image(message: Message, state: FSMContext):
    """Обработка загрузки изображения"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав доступа")
        await state.clear()
        return
    
    try:
        # Проверяем команду /skip
        if message.text and message.text.strip() == "/skip":
            await state.set_state(BroadcastStates.confirming_broadcast)
            await confirm_broadcast(message, state)
            return
        
        # Проверяем наличие фото
        if not message.photo:
            await message.answer(
                "❌ Пожалуйста, отправьте изображение или используйте /skip чтобы пропустить:",
                reply_markup=get_broadcast_cancel_keyboard()
            )
            return
        
        # Сохраняем информацию об изображении
        photo = message.photo[-1]  # Берем самое большое изображение
        file_id = photo.file_id
        
        await state.update_data(image_file_id=file_id)
        await state.set_state(BroadcastStates.confirming_broadcast)
        await confirm_broadcast(message, state)
        
    except Exception as e:
        logger.error(f"Ошибка при обработке изображения: {e}", exc_info=True)
        await message.answer("Произошла ошибка", reply_markup=get_broadcast_cancel_keyboard())


@router.message(BroadcastStates.waiting_for_forward_message)
async def process_forward_message(message: Message, state: FSMContext):
    """Обработка пересылки сообщения"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав доступа")
        await state.clear()
        return
    
    try:
        if not message.forward_from_chat and not message.forward_from:
            await message.answer(
                "❌ Пожалуйста, перешлите сообщение из канала или чата:",
                reply_markup=get_broadcast_cancel_keyboard()
            )
            return
        
        # Сохраняем информацию о пересланном сообщении
        forwarded_from_chat_id = None
        forwarded_from_message_id = None
        
        if message.forward_from_chat:
            forwarded_from_chat_id = message.forward_from_chat.id
            # Для пересланных сообщений используем оригинальный message_id
            # Если есть forward_origin, берем оттуда, иначе используем текущий message_id
            forwarded_from_message_id = message.message_id
        elif message.forward_from:
            # Если переслано от пользователя, сохраняем его ID
            forwarded_from_chat_id = message.forward_from.id
            forwarded_from_message_id = message.message_id
        
        await state.update_data(
            forwarded_from_chat_id=forwarded_from_chat_id,
            forwarded_from_message_id=forwarded_from_message_id,
            forward_message=message
        )
        
        await state.set_state(BroadcastStates.confirming_broadcast)
        await confirm_broadcast(message, state)
        
    except Exception as e:
        logger.error(f"Ошибка при обработке пересылки: {e}", exc_info=True)
        await message.answer("Произошла ошибка", reply_markup=get_broadcast_cancel_keyboard())


async def confirm_broadcast(message: Message, state: FSMContext):
    """Подтверждение рассылки"""
    data = await state.get_data()
    
    preview_text = "📢 <b>Предпросмотр рассылки</b>\n\n"
    
    if data.get('forward_message'):
        preview_text += "📤 Пересланное сообщение\n\n"
        preview_text += "Готово к отправке всем пользователям бота."
    else:
        if data.get('message_text'):
            preview_text += f"<b>Текст:</b>\n{data['message_text']}\n\n"
        if data.get('image_file_id'):
            preview_text += "📷 Изображение прикреплено\n\n"
        preview_text += "Готово к отправке всем пользователям бота."
    
    # Получаем количество пользователей
    users = await db.get_all_users_for_broadcast()
    user_count = len(users)
    
    preview_text += f"\n\n👥 Получателей: <b>{user_count}</b>"
    
    await message.answer(
        preview_text,
        parse_mode="HTML",
        reply_markup=get_broadcast_confirm_keyboard()
    )


@router.callback_query(F.data == "broadcast_confirm:yes")
async def send_broadcast(callback: CallbackQuery, state: FSMContext):
    """Отправка рассылки"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет прав доступа", show_alert=True)
        return
    
    try:
        bot = callback.bot
        data = await state.get_data()
        
        # Получаем всех пользователей
        users = await db.get_all_users_for_broadcast()
        total_users = len(users)
        
        if total_users == 0:
            await callback.answer("❌ Нет пользователей для рассылки", show_alert=True)
            await state.clear()
            return
        
        # Создаем запись о рассылке
        broadcast_id = await db.create_broadcast(
            message_text=data.get('message_text'),
            message_type='forward' if data.get('forward_message') else 'text',
            image_path=data.get('image_file_id'),
            forwarded_from_chat_id=data.get('forwarded_from_chat_id'),
            forwarded_from_message_id=data.get('forwarded_from_message_id'),
            created_by_user_id=callback.from_user.id
        )
        
        # Обновляем статус рассылки
        await db.update_broadcast_status(broadcast_id, 'sending', total_users=total_users)
        
        # Создаем записи о статусе для каждого пользователя
        for user in users:
            await db.add_broadcast_status(broadcast_id, user['user_id'], 'pending')
        
        await callback.message.edit_text(
            f"📢 <b>Рассылка запущена</b>\n\n"
            f"👥 Всего получателей: {total_users}\n"
            f"⏳ Отправка началась...\n\n"
            f"Статистику можно посмотреть в админ-панели.",
            parse_mode="HTML"
        )
        
        # Запускаем отправку рассылки в фоновой задаче
        # Важно: используем asyncio.create_task() который автоматически привязывает задачу к текущему event loop
        try:
            task = asyncio.create_task(send_broadcast_task(bot, broadcast_id, users, data))
            logger.info(f"Фоновая задача для рассылки {broadcast_id} создана: {task}, получателей: {total_users}")
            logger.info(f"Задача выполняется: {not task.done()}")
        except Exception as task_error:
            logger.error(f"Ошибка при создании фоновой задачи для рассылки {broadcast_id}: {task_error}", exc_info=True)
            # Если не удалось создать задачу, пробуем запустить напрямую (но это заблокирует обработчик)
            logger.warning(f"Попытка запустить рассылку {broadcast_id} напрямую (может заблокировать бота)")
            asyncio.ensure_future(send_broadcast_task(bot, broadcast_id, users, data))
        
        await callback.answer("Рассылка запущена в фоне")
        await state.clear()
        logger.info(f"Рассылка {broadcast_id} запущена админом {callback.from_user.id}, получателей: {total_users}")
        
    except Exception as e:
        logger.error(f"Ошибка при запуске рассылки: {e}", exc_info=True)
        await callback.answer("Произошла ошибка при запуске рассылки", show_alert=True)
        await state.clear()


async def send_broadcast_task(bot, broadcast_id: int, users: List[Dict], data: Dict):
    """Фоновая задача для отправки рассылки"""
    logger.info(f"=== НАЧАЛО ОТПРАВКИ РАССЫЛКИ {broadcast_id} ===")
    logger.info(f"Пользователей для отправки: {len(users)}")
    logger.info(f"Данные рассылки: message_text={bool(data.get('message_text'))}, image={bool(data.get('image_file_id'))}, forward={bool(data.get('forward_message') or (data.get('forwarded_from_chat_id') and data.get('forwarded_from_message_id')))}")
    
    sent_count = 0
    failed_count = 0
    
    try:
        logger.info(f"Рассылка {broadcast_id}: начало цикла отправки для {len(users)} пользователей")
        for idx, user in enumerate(users, 1):
            try:
                # Проверяем, нужно ли пересылать сообщение
                if data.get('forwarded_from_chat_id') and data.get('forwarded_from_message_id'):
                    # Пересылаем сообщение
                    await bot.forward_message(
                        chat_id=user['user_id'],
                        from_chat_id=data['forwarded_from_chat_id'],
                        message_id=data['forwarded_from_message_id']
                    )
                elif data.get('forward_message'):
                    # Пересылаем сообщение (старый способ)
                    forward_msg = data['forward_message']
                    await bot.forward_message(
                        chat_id=user['user_id'],
                        from_chat_id=forward_msg.chat.id if forward_msg.chat else forward_msg.from_user.id,
                        message_id=forward_msg.message_id
                    )
                else:
                    # Отправляем новое сообщение
                    message_text = data.get('message_text') or ''
                    image_file_id = data.get('image_file_id')
                    
                    if image_file_id:
                        # С изображением
                        if message_text:
                            await bot.send_photo(
                                chat_id=user['user_id'],
                                photo=image_file_id,
                                caption=message_text,
                                parse_mode="HTML"
                            )
                        else:
                            # Изображение без подписи
                            await bot.send_photo(
                                chat_id=user['user_id'],
                                photo=image_file_id
                            )
                    else:
                        # Только текст - проверяем, что текст не пустой
                        if message_text:
                            await bot.send_message(
                                chat_id=user['user_id'],
                                text=message_text,
                                parse_mode="HTML"
                            )
                        else:
                            # Если нет ни текста, ни изображения - пропускаем
                            logger.warning(f"Пропуск пользователя {user['user_id']}: нет текста и изображения")
                            await db.add_broadcast_status(broadcast_id, user['user_id'], 'failed', 'Нет текста и изображения')
                            failed_count += 1
                            continue
                
                await db.add_broadcast_status(broadcast_id, user['user_id'], 'sent')
                sent_count += 1
                
                # Логируем прогресс каждые 100 сообщений
                if sent_count % 100 == 0:
                    logger.info(f"Рассылка {broadcast_id}: отправлено {sent_count}/{len(users)}")
                
                # Добавляем небольшую задержку, чтобы не превышать лимиты Telegram API
                if sent_count % 30 == 0:  # Каждые 30 сообщений
                    await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Ошибка при отправке рассылки пользователю {user['user_id']}: {e}")
                await db.add_broadcast_status(broadcast_id, user['user_id'], 'failed', str(e))
                failed_count += 1
        
        # Обновляем финальный статус рассылки
        await db.update_broadcast_status(
            broadcast_id, 
            'sent',
            sent_users=sent_count,
            failed_users=failed_count
        )
        
        logger.info(f"Рассылка {broadcast_id} завершена. Отправлено: {sent_count}, Ошибок: {failed_count}")
        
    except Exception as e:
        logger.error(f"Критическая ошибка при отправке рассылки {broadcast_id}: {e}", exc_info=True)
        import traceback
        logger.error(f"Трассировка ошибки: {traceback.format_exc()}")
        # Обновляем статус на failed, если произошла критическая ошибка
        try:
            await db.update_broadcast_status(broadcast_id, 'failed')
        except Exception as update_error:
            logger.error(f"Ошибка при обновлении статуса рассылки: {update_error}")


@router.callback_query(F.data == "cancel_broadcast")
async def cancel_broadcast(callback: CallbackQuery, state: FSMContext):
    """Отмена рассылки"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет прав доступа", show_alert=True)
        return
    
    logger.info(f"Админ {callback.from_user.id} отменил рассылку")
    try:
        await state.clear()
        is_admin_flag = callback.from_user.id in ADMIN_IDS
        await callback.message.edit_text(
            "🔧 <b>Разное</b>\n\n"
            "Выберите нужную функцию:",
            parse_mode="HTML",
            reply_markup=get_misc_menu_keyboard(is_admin=is_admin_flag)
        )
        await callback.answer("Рассылка отменена")
    except Exception as e:
        logger.error(f"Ошибка при отмене рассылки: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


# Обработчики для ротации ссылок (только для админов)
@router.callback_query(F.data == "misc_rotation")
async def start_rotation(callback: CallbackQuery, state: FSMContext):
    """Начать добавление ссылки для ротации"""
    # Проверка прав доступа
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет прав доступа", show_alert=True)
        return
    
    logger.info(f"Админ {callback.from_user.id} начал добавление ссылки ротации")
    
    try:
        await state.set_state(RotationStates.waiting_for_url)
        await callback.message.edit_text(
            "🔄 <b>Добавление ссылки для ротации</b>\n\n"
            "Введите URL ссылки, которую нужно добавить в ротацию:\n\n"
            "Пример: https://ya.cc/t/wT_6XdS_8Zb7R4/",
            parse_mode="HTML",
            reply_markup=get_rotation_cancel_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при запуске добавления ссылки ротации: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.message(RotationStates.waiting_for_url)
async def process_rotation_url(message: Message, state: FSMContext):
    """Обработка ввода URL ссылки"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав доступа")
        await state.clear()
        return
    
    try:
        url = message.text.strip()
        
        # Простая проверка URL
        if not url.startswith(('http://', 'https://')):
            await message.answer(
                "❌ Неверный формат URL. Ссылка должна начинаться с http:// или https://\n\n"
                "Попробуйте еще раз:",
                reply_markup=get_rotation_cancel_keyboard()
            )
            return
        
        await state.update_data(url=url)
        await state.set_state(RotationStates.waiting_for_order)
        
        await message.answer(
            "✅ URL сохранен.\n\n"
            "Теперь введите порядок отображения (число, по умолчанию 0):\n\n"
            "Ссылки с меньшим порядком отображаются первыми.",
            reply_markup=get_rotation_cancel_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке URL ссылки ротации: {e}", exc_info=True)
        await message.answer("Произошла ошибка", reply_markup=get_rotation_cancel_keyboard())


@router.message(RotationStates.waiting_for_order)
async def process_rotation_order(message: Message, state: FSMContext):
    """Обработка ввода порядка отображения"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав доступа")
        await state.clear()
        return
    
    try:
        try:
            display_order = int(message.text.strip())
        except ValueError:
            await message.answer(
                "❌ Неверный формат. Введите число (например: 0, 1, 2):",
                reply_markup=get_rotation_cancel_keyboard()
            )
            return
        
        await state.update_data(display_order=display_order)
        await state.set_state(RotationStates.waiting_for_post_date)
        
        await message.answer(
            "✅ Порядок сохранен.\n\n"
            "Теперь введите дату поста (опционально):\n\n"
            "Формат: YYYY-MM-DD HH:MM (например: 2026-01-19 09:34)\n"
            "Или нажмите кнопку ниже, чтобы пропустить:",
            reply_markup=get_rotation_skip_date_keyboard()
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке порядка ссылки ротации: {e}", exc_info=True)
        await message.answer("Произошла ошибка", reply_markup=get_rotation_cancel_keyboard())


@router.callback_query(F.data == "rotation_skip_date")
async def skip_rotation_post_date(callback: CallbackQuery, state: FSMContext):
    """Пропустить ввод даты поста"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет прав доступа", show_alert=True)
        return
    
    try:
        data = await state.get_data()
        url = data.get('url')
        display_order = data.get('display_order', 0)
        
        # Добавляем ссылку в базу
        link_id = await db.add_verification_link(url, display_order, post_date=None)
        
        await callback.message.edit_text(
            f"✅ <b>Ссылка добавлена в ротацию</b>\n\n"
            f"🔗 URL: {url}\n"
            f"📊 Порядок: {display_order}\n"
            f"📅 Дата поста: не указана\n\n"
            f"ID ссылки: {link_id}\n\n"
            f"Ссылка будет отображаться в админ-панели и использоваться в ротации.",
            parse_mode="HTML"
        )
        await callback.answer("Ссылка добавлена")
        await state.clear()
        logger.info(f"Админ {callback.from_user.id} добавил ссылку ротации: {url}, порядок: {display_order}")
    except Exception as e:
        logger.error(f"Ошибка при добавлении ссылки ротации: {e}", exc_info=True)
        await callback.answer("Произошла ошибка при добавлении ссылки", show_alert=True)
        await state.clear()


@router.message(RotationStates.waiting_for_post_date)
async def process_rotation_post_date(message: Message, state: FSMContext):
    """Обработка ввода даты поста"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ У вас нет прав доступа")
        await state.clear()
        return
    
    try:
        post_date_str = message.text.strip()
        
        # Пробуем разные форматы даты
        from datetime import datetime
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M',
            '%Y-%m-%d',
        ]
        
        post_date = None
        for fmt in formats:
            try:
                post_date = datetime.strptime(post_date_str, fmt)
                break
            except ValueError:
                continue
        
        if post_date is None:
            await message.answer(
                "❌ Неверный формат даты. Используйте формат: YYYY-MM-DD HH:MM\n\n"
                "Примеры:\n"
                "• 2026-01-19 09:34\n"
                "• 2026-01-19T09:34\n"
                "• 2026-01-19\n\n"
                "Или нажмите кнопку ниже, чтобы пропустить:",
                reply_markup=get_rotation_skip_date_keyboard()
            )
            return
        
        # Форматируем дату для базы данных
        post_date_formatted = post_date.strftime('%Y-%m-%d %H:%M:%S')
        
        data = await state.get_data()
        url = data.get('url')
        display_order = data.get('display_order', 0)
        
        # Добавляем ссылку в базу
        link_id = await db.add_verification_link(url, display_order, post_date=post_date_formatted)
        
        await message.answer(
            f"✅ <b>Ссылка добавлена в ротацию</b>\n\n"
            f"🔗 URL: {url}\n"
            f"📊 Порядок: {display_order}\n"
            f"📅 Дата поста: {post_date_formatted}\n\n"
            f"ID ссылки: {link_id}\n\n"
            f"Ссылка будет отображаться в админ-панели и использоваться в ротации.",
            parse_mode="HTML"
        )
        await state.clear()
        logger.info(f"Админ {message.from_user.id} добавил ссылку ротации: {url}, порядок: {display_order}, дата: {post_date_formatted}")
    except Exception as e:
        logger.error(f"Ошибка при обработке даты поста ссылки ротации: {e}", exc_info=True)
        await message.answer("Произошла ошибка", reply_markup=get_rotation_cancel_keyboard())


@router.callback_query(F.data == "cancel_rotation")
async def cancel_rotation(callback: CallbackQuery, state: FSMContext):
    """Отмена добавления ссылки ротации"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ У вас нет прав доступа", show_alert=True)
        return
    
    try:
        await state.clear()
        is_admin_flag = callback.from_user.id in ADMIN_IDS
        await callback.message.edit_text(
            "🔧 <b>Разное</b>\n\n"
            "Выберите нужную функцию:",
            parse_mode="HTML",
            reply_markup=get_misc_menu_keyboard(is_admin=is_admin_flag)
        )
        await callback.answer("Добавление ссылки отменено")
    except Exception as e:
        logger.error(f"Ошибка при отмене добавления ссылки ротации: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


# Обработчики для кейсов
@router.message(F.text == "📦 Кейсы")
async def show_cases_menu(message: Message):
    """Обработчик кнопки 'Кейсы'"""
    # Проверяем подписку
    if not await check_and_show_subscription_required(message, message.bot, message.from_user.id):
        return
    
    logger.info(f"Пользователь {message.from_user.id} открыл меню 'Кейсы'")
    
    # Обновляем статистику
    await update_user_activity(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name,
        "cases_menu"
    )
    
    try:
        cases = await db.get_all_cases(active_only=True)
        
        if not cases:
            await message.answer(
                "📦 <b>Кейсы</b>\n\n"
                "К сожалению, сейчас нет доступных кейсов.\n"
                "Попробуйте позже!",
                parse_mode="HTML",
                reply_markup=get_cases_menu_keyboard()
            )
            return
        
        await message.answer(
            "📦 <b>Кейсы</b>\n\n"
            "Выберите действие:",
            parse_mode="HTML",
            reply_markup=get_cases_menu_keyboard()
        )
        logger.info(f"Меню кейсов отправлено пользователю {message.from_user.id}")
    except Exception as e:
        logger.error(f"Ошибка при открытии меню кейсов: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при открытии меню кейсов.",
            reply_markup=get_main_menu_keyboard()
        )


@router.callback_query(F.data == "back_to_cases_menu")
async def back_to_cases_menu(callback: CallbackQuery):
    """Вернуться в меню кейсов"""
    try:
        await callback.message.edit_text(
            "📦 <b>Кейсы</b>\n\n"
            "Выберите действие:",
            parse_mode="HTML",
            reply_markup=get_cases_menu_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате в меню кейсов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "show_cases_list")
async def show_cases_list(callback: CallbackQuery):
    """Показать список кейсов"""
    try:
        cases = await db.get_all_cases(active_only=True)
        
        if not cases:
            await callback.message.edit_text(
                "📦 <b>Кейсы</b>\n\n"
                "К сожалению, сейчас нет доступных кейсов.\n"
                "Попробуйте позже!",
                parse_mode="HTML",
                reply_markup=get_cases_menu_keyboard()
            )
            await callback.answer()
            return
        
        cases_text = "\n".join([f"• {case['name']}" for case in cases])
        
        await callback.message.edit_text(
            f"📦 <b>Кейсы</b>\n\n"
            f"Доступные кейсы:\n{cases_text}\n\n"
            f"Вы можете открыть один кейс в день!",
            parse_mode="HTML",
            reply_markup=get_cases_list_keyboard(cases)
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при показе списка кейсов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "back_to_cases_list")
async def back_to_cases_list(callback: CallbackQuery):
    """Вернуться к списку кейсов"""
    try:
        cases = await db.get_all_cases(active_only=True)
        
        if not cases:
            await callback.message.edit_text(
                "📦 <b>Кейсы</b>\n\n"
                "К сожалению, сейчас нет доступных кейсов.\n"
                "Попробуйте позже!",
                parse_mode="HTML",
                reply_markup=get_cases_list_keyboard(cases)
            )
            await callback.answer()
            return
        
        cases_text = "\n".join([f"• {case['name']}" for case in cases])
        
        await callback.message.edit_text(
            f"📦 <b>Кейсы</b>\n\n"
            f"Доступные кейсы:\n{cases_text}\n\n"
            f"Вы можете открыть один кейс в день!",
            parse_mode="HTML",
            reply_markup=get_cases_list_keyboard(cases)
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при возврате к списку кейсов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("case_open:"))
async def show_case_info(callback: CallbackQuery):
    """Показать информацию о кейсе"""
    try:
        case_id = int(callback.data.split(":")[1])
        case = await db.get_case(case_id)
        
        if not case:
            await callback.answer("Кейс не найден", show_alert=True)
            return
        
        prizes = await db.get_case_prizes(case_id, active_only=True)
        
        if not prizes:
            await callback.answer("В этом кейсе нет призов", show_alert=True)
            return
        
        # Проверяем, может ли пользователь открыть кейс сегодня
        can_open = await db.can_user_open_case(callback.from_user.id, case_id)
        
        # Получаем количество бесплатных прокруток
        free_spins = await db.get_free_case_spins(callback.from_user.id, case_id)
        
        # Получаем время последнего открытия для таймера
        status_text = "✅ Доступен для открытия"
        if not can_open:
            next_open_time = await db.get_next_case_open_time(callback.from_user.id, case_id)
            if next_open_time:
                try:
                    now = moscow_now().replace(tzinfo=None)
                    if next_open_time.tzinfo is not None:
                        next_open_time = next_open_time.replace(tzinfo=None)
                    
                    if next_open_time > now:
                        time_left = next_open_time - now
                        hours = int(time_left.total_seconds() // 3600)
                        minutes = int((time_left.total_seconds() % 3600) // 60)
                        status_text = f"⏰ Вы уже открывали этот кейс\n⏳ Следующее открытие через: {hours}ч {minutes}м"
                    else:
                        status_text = "✅ Доступен для открытия"
                except Exception as e:
                    logger.error(f"Ошибка при вычислении времени: {e}, next_open_time={next_open_time}")
                    status_text = "⏰ Вы уже открывали этот кейс"
        
        # Проверяем, является ли кейс Stars кейсом
        is_stars_case = case.get('is_stars_case', False)
        stars_price = case.get('stars_price', 0)
        
        # Для Stars кейсов не проверяем ограничения по времени
        if is_stars_case:
            status_text = f"⭐ Кейс за Telegram Stars\n💰 Цена: <b>{stars_price} Stars</b>"
        else:
            # Добавляем информацию о бесплатных прокрутках только для обычных кейсов
            if free_spins > 0:
                status_text += f"\n\n🎁 У вас есть {free_spins} бесплатная прокрутка!"
        
        # Формируем текст с информацией о призах
        # Для Stars кейсов не показываем проценты
        if is_stars_case:
            prizes_text = "\n".join([
                f"• {prize['prize_name']} - {prize['donate_amount']} доната"
                for prize in prizes
            ])
        else:
            prizes_text = "\n".join([
                f"• {prize['prize_name']} - {prize['donate_amount']} доната (шанс: {prize['drop_chance']}%)"
                for prize in prizes
            ])
        
        text = (
            f"📦 <b>{case['name']}</b>\n\n"
            f"{case.get('description', '')}\n\n"
            f"<b>Призы:</b>\n{prizes_text}\n\n"
            f"{status_text}"
        )
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_case_open_keyboard(case_id, can_open, free_spins, is_stars_case, stars_price)
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при показе информации о кейсе: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("case_boost_chances:"))
async def show_boost_chances(callback: CallbackQuery):
    """Показать информацию о повышении шансов"""
    try:
        parts = callback.data.split(":")
        case_id = int(parts[1]) if len(parts) > 1 and parts[1] != "0" else None
        user_id = callback.from_user.id
        
        logger.info(f"Пользователь {user_id} запросил информацию о повышении шансов")
        
        # Красивый текст с эмодзи
        text = (
            "✨ <b>Повысь свои шансы!</b> ✨\n\n"
            "🎯 Чтобы повысить шансы на выпадение более крутого доната, "
            "просто отправляй посты в предложку моих каналов:\n\n"
            "🌾 <a href=\"https://t.me/blackfarmi\">Фарми и Хвастайся - BLACK RUSSIA</a>\n"
            "💰 <a href=\"https://t.me/br_perekup\">ПЕРЕКУП на БЛЕК РАША - BLACK RUSSIA</a>\n"
            "👕 <a href=\"https://t.me/set_blackrussia\">ЗАЦЕНИ СЕТ на БЛЕК РАША - BLACK RUSSIA</a>\n\n"
            "💡 Также просмотр постов, реакции и комментарии очень сильно бустят твои шансы "
            "на получение <b>100 BC</b> в кейсе!\n\n"
            "🚀 Это новая система и она реально работает! Дерзай, жду твой пост!"
        )
        
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        from keyboards import get_cases_list_keyboard
        
        # Если вызвано из списка кейсов (case_id=0 или None), возвращаемся к списку
        if case_id is None or case_id == 0:
            # Получаем список кейсов для кнопки "Назад"
            cases = await db.get_all_cases(active_only=True)
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="◀️ Назад к кейсам", callback_data="back_to_cases_list")]
            ])
        else:
            # Если вызвано из конкретного кейса, возвращаемся к нему
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="◀️ Назад к кейсу", callback_data=f"case_open:{case_id}")]
            ])
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=keyboard,
            disable_web_page_preview=False
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при показе информации о повышении шансов: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data.startswith("case_open_confirm:"))
async def open_case(callback: CallbackQuery):
    """Открыть кейс с анимацией"""
    try:
        case_id = int(callback.data.split(":")[1])
        user_id = callback.from_user.id
        
        # Получаем информацию о кейсе
        case = await db.get_case(case_id)
        if not case:
            await callback.answer("Кейс не найден", show_alert=True)
            return
        
        # Проверяем, является ли кейс Stars кейсом
        if case.get('is_stars_case'):
            await callback.answer("Этот кейс можно открыть только за Telegram Stars. Используйте кнопку оплаты.", show_alert=True)
            return
        
        # Проверяем, может ли пользователь открыть кейс
        can_open = await db.can_user_open_case(user_id, case_id)
        if not can_open:
            await callback.answer("Вы уже открывали этот кейс сегодня. Попробуйте завтра!", show_alert=True)
            return
        
        # Проверяем систему проверки ссылок
        settings = await db.get_verification_settings()
        if settings.get('is_enabled'):
            # Проверяем, есть ли у пользователя валидная проверка
            has_verification = await db.has_valid_verification(user_id, case_id)
            if not has_verification:
                # Проверяем, есть ли уже активная сессия
                active_session = await db.get_active_session(user_id, case_id)
                
                if active_session:
                    # Есть активная сессия - проверяем время
                    is_valid_time, seconds_passed = await db.check_session_time_since_creation(user_id, case_id, min_seconds=5)
                    
                    if not is_valid_time:
                        # Прошло меньше 5 секунд
                        remaining_seconds = int(5 - seconds_passed) + 1
                        await callback.answer(
                            f"⏳ Пожалуйста, сначала посмотрите рекламу. Подождите еще {remaining_seconds} секунд перед открытием кейса.",
                            show_alert=True
                        )
                        return
                    
                    # Прошло достаточно времени - используем существующую сессию
                    session_token = active_session['session_token']
                    current_link = await db.get_verification_link_by_id(active_session['link_id'])
                    
                    # Если ссылка была удалена, получаем текущую ссылку
                    if not current_link:
                        current_link = await db.get_current_verification_link()
                        if not current_link:
                            await callback.answer("Система проверки включена, но ссылки не настроены. Обратитесь к администратору.", show_alert=True)
                            return
                else:
                    # Нет активной сессии - создаем новую
                    # Получаем текущую ссылку
                    current_link = await db.get_current_verification_link()
                    if not current_link:
                        await callback.answer("Система проверки включена, но ссылки не настроены. Обратитесь к администратору.", show_alert=True)
                        return
                    
                    # Создаем сессию проверки
                    session_token = await db.create_verification_session(user_id, case_id, current_link['id'])
                
                # Записываем клик
                await db.record_link_click(current_link['id'])
                
                # Формируем URL для проверки
                from config import WEBAPP_URL
                verify_url = f"{WEBAPP_URL}/case-verify/{session_token}?user_id={user_id}"
                
                from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="🔗 Перейти на сайт", url=current_link['url'])],
                    [InlineKeyboardButton(text="✅ Проверить выполнение", callback_data=f"case_verify_check:{session_token}:{case_id}")],
                    [InlineKeyboardButton(text="◀️ Назад", callback_data=f"case_open:{case_id}")]
                ])
                
                await callback.message.edit_text(
                    f"🔐 <b>Требуется проверка</b>\n\n"
                    f"Для открытия кейса необходимо:\n"
                    f"1. Перейти по ссылке ниже\n"
                    f"2. Провести на сайте минимум <b>10 секунд</b>\n"
                    f"3. Вернуться в бот и нажать кнопку <b>\"Проверить выполнение\"</b>\n\n"
                    f"<a href=\"{current_link['url']}\">🔗 {current_link['url']}</a>",
                    parse_mode="HTML",
                    reply_markup=keyboard,
                    disable_web_page_preview=False
                )
                await callback.answer("Сначала необходимо пройти проверку", show_alert=True)
                return
        
        # Анимация открытия кейса
        animation_messages = [
            "🎁 Открываем кейс...",
            "✨ Ищем приз...",
            "🎰 Крутим барабан...",
            "🎯 Определяем награду...",
            "🎉 Почти готово..."
        ]
        
        # Отправляем анимацию
        msg = await callback.message.edit_text(
            f"📦 <b>{case['name']}</b>\n\n{animation_messages[0]}",
            parse_mode="HTML"
        )
        
        for anim_text in animation_messages[1:]:
            await asyncio.sleep(0.5)
            await msg.edit_text(
                f"📦 <b>{case['name']}</b>\n\n{anim_text}",
                parse_mode="HTML"
            )
        
        await asyncio.sleep(0.5)
        
        # Выбираем случайный приз
        prize = await db.select_random_prize(case_id)
        if not prize:
            await callback.answer("Ошибка: в кейсе нет призов", show_alert=True)
            return
        
        # Записываем открытие кейса
        await db.open_case(user_id, case_id, prize['id'])
        
        # Добавляем донат на баланс пользователя
        if prize['donate_amount'] > 0:
            await db.add_to_user_balance(
                user_id,
                prize['donate_amount'],
                source="case_prize",
                description=f"Приз из кейса: {prize['prize_name']}"
            )
        
        # Формируем сообщение о выигрыше
        text = (
            f"🎉 <b>Поздравляем!</b>\n\n"
            f"Вы выиграли:\n"
            f"<b>{prize['prize_name']}</b>\n"
        )
        
        if prize.get('prize_description'):
            text += f"\n{prize['prize_description']}\n"
        
        if prize['donate_amount'] > 0:
            balance = await db.get_user_balance(user_id)
            text += (
                f"\n💰 Вам начислено: <b>{prize['donate_amount']} доната</b>\n"
                f"💵 Ваш баланс: <b>{balance} доната</b>"
            )
        
        await msg.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_case_open_keyboard(case_id, False, await db.get_free_case_spins(user_id, case_id))
        )
        await callback.answer("🎉 Кейс открыт!")
        
        logger.info(f"Пользователь {user_id} открыл кейс {case_id} и выиграл приз {prize['id']}")
    except Exception as e:
        logger.error(f"Ошибка при открытии кейса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка при открытии кейса", show_alert=True)


@router.callback_query(F.data.startswith("case_verify_check:"))
async def check_case_verification(callback: CallbackQuery):
    """Проверить выполнение требования для открытия кейса"""
    try:
        parts = callback.data.split(":")
        session_token = parts[1]
        case_id = int(parts[2])
        user_id = callback.from_user.id
        
        # Проверяем, прошло ли минимум 5 секунд с момента создания сессии
        is_valid_time, seconds_passed = await db.check_session_time_since_creation(user_id, case_id, min_seconds=5)
        
        if seconds_passed is not None and not is_valid_time:
            # Прошло меньше 5 секунд
            remaining_seconds = int(5 - seconds_passed) + 1
            await callback.answer(
                f"⏳ Пожалуйста, сначала посмотрите рекламу. Подождите еще {remaining_seconds} секунд перед проверкой.",
                show_alert=True
            )
            return
        
        # Проверяем сессию
        verified = await db.verify_session(session_token, user_id)
        
        if verified:
            # Если проверка пройдена, открываем кейс напрямую
            await callback.answer("✅ Проверка пройдена! Открываем кейс...", show_alert=False)
            
            # Проверяем, может ли пользователь открыть кейс
            can_open = await db.can_user_open_case(user_id, case_id)
            if not can_open:
                await callback.answer("Вы уже открывали этот кейс сегодня. Попробуйте завтра!", show_alert=True)
                return
            
            # Получаем информацию о кейсе
            case = await db.get_case(case_id)
            if not case:
                await callback.answer("Кейс не найден", show_alert=True)
                return
            
            # Анимация открытия кейса
            animation_messages = [
                "🎁 Открываем кейс...",
                "✨ Ищем приз...",
                "🎰 Крутим барабан...",
                "🎯 Определяем награду...",
                "🎉 Почти готово..."
            ]
            
            # Отправляем анимацию
            msg = await callback.message.edit_text(
                f"📦 <b>{case['name']}</b>\n\n{animation_messages[0]}",
                parse_mode="HTML"
            )
            
            for anim_text in animation_messages[1:]:
                await asyncio.sleep(0.5)
                await msg.edit_text(
                    f"📦 <b>{case['name']}</b>\n\n{anim_text}",
                    parse_mode="HTML"
                )
            
            await asyncio.sleep(0.5)
            
            # Выбираем случайный приз
            prize = await db.select_random_prize(case_id)
            if not prize:
                await callback.answer("Ошибка: в кейсе нет призов", show_alert=True)
                return
            
            # Записываем открытие кейса
            await db.open_case(user_id, case_id, prize['id'])
            
            # Добавляем донат на баланс пользователя
            if prize['donate_amount'] > 0:
                await db.add_to_user_balance(
                    user_id,
                    prize['donate_amount'],
                    source="case_prize",
                    description=f"Приз из кейса: {prize['prize_name']}"
                )
            
            # Формируем сообщение о выигрыше
            text = (
                f"🎉 <b>Поздравляем!</b>\n\n"
                f"Вы выиграли:\n"
                f"<b>{prize['prize_name']}</b>\n"
            )
            
            if prize.get('prize_description'):
                text += f"\n{prize['prize_description']}\n"
            
            if prize['donate_amount'] > 0:
                balance = await db.get_user_balance(user_id)
                text += (
                    f"\n💰 Вам начислено: <b>{prize['donate_amount']} доната</b>\n"
                    f"💵 Ваш баланс: <b>{balance} доната</b>"
                )
            
            from keyboards import get_case_open_keyboard
            # Получаем информацию о кейсе для клавиатуры
            is_stars_case = case.get('is_stars_case', False)
            stars_price = case.get('stars_price', 0)
            
            await msg.edit_text(
                text,
                parse_mode="HTML",
                reply_markup=get_case_open_keyboard(
                    case_id, 
                    False, 
                    await db.get_free_case_spins(user_id, case_id),
                    is_stars_case,
                    stars_price
                )
            )
            await callback.answer("🎉 Кейс открыт!")
            
            logger.info(f"Пользователь {user_id} открыл кейс {case_id} после проверки и выиграл приз {prize['id']}")
        else:
            await callback.answer("❌ Необходимо провести на сайте минимум 10 секунд. Перейдите по ссылке и подождите.", show_alert=True)
    except Exception as e:
        logger.error(f"Ошибка при проверке верификации кейса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка при проверке", show_alert=True)


@router.callback_query(F.data.startswith("case_open_free:"))
async def open_case_with_free_spin(callback: CallbackQuery):
    """Открыть кейс за бесплатную прокрутку"""
    try:
        case_id = int(callback.data.split(":")[1])
        user_id = callback.from_user.id
        
        # Проверяем наличие бесплатных прокруток
        free_spins = await db.get_free_case_spins(user_id, case_id)
        if free_spins <= 0:
            await callback.answer("У вас нет бесплатных прокруток для этого кейса", show_alert=True)
            return
        
        # Получаем информацию о кейсе
        case = await db.get_case(case_id)
        if not case:
            await callback.answer("Кейс не найден", show_alert=True)
            return
        
        # Анимация открытия кейса
        animation_messages = [
            "🎁 Открываем кейс за промо...",
            "✨ Ищем приз...",
            "🎰 Крутим барабан...",
            "🎯 Определяем награду...",
            "🎉 Почти готово..."
        ]
        
        # Отправляем анимацию
        msg = await callback.message.edit_text(
            f"📦 <b>{case['name']}</b>\n\n{animation_messages[0]}",
            parse_mode="HTML"
        )
        
        for anim_text in animation_messages[1:]:
            await asyncio.sleep(0.5)
            await msg.edit_text(
                f"📦 <b>{case['name']}</b>\n\n{anim_text}",
                parse_mode="HTML"
            )
        
        await asyncio.sleep(0.5)
        
        # Выбираем случайный приз
        prize = await db.select_random_prize(case_id)
        if not prize:
            await callback.answer("Ошибка: в кейсе нет призов", show_alert=True)
            return
        
        # Используем бесплатную прокрутку
        spin_used = await db.use_free_case_spin(user_id, case_id)
        if not spin_used:
            await callback.answer("Ошибка: не удалось использовать бесплатную прокрутку", show_alert=True)
            return
        
        # Записываем открытие кейса (без блокировки на 24 часа)
        await db.open_case_with_free_spin(user_id, case_id, prize['id'])
        
        # Добавляем донат на баланс пользователя
        if prize['donate_amount'] > 0:
            await db.add_to_user_balance(
                user_id,
                prize['donate_amount'],
                source="case_prize",
                description=f"Приз из кейса (промо): {prize['prize_name']}"
            )
        
        # Получаем оставшееся количество бесплатных прокруток
        remaining_spins = await db.get_free_case_spins(user_id, case_id)
        
        # Формируем сообщение о выигрыше
        text = (
            f"🎉 <b>Поздравляем!</b>\n\n"
            f"Вы выиграли:\n"
            f"<b>{prize['prize_name']}</b>\n"
        )
        
        if prize.get('prize_description'):
            text += f"\n{prize['prize_description']}\n"
        
        if prize['donate_amount'] > 0:
            balance = await db.get_user_balance(user_id)
            text += (
                f"\n💰 Вам начислено: <b>{prize['donate_amount']} доната</b>\n"
                f"💵 Ваш баланс: <b>{balance} доната</b>"
            )
        
        if remaining_spins > 0:
            text += f"\n\n🎁 Осталось бесплатных прокруток: <b>{remaining_spins}</b>"
        
        # Получаем информацию о кейсе для клавиатуры
        is_stars_case = case.get('is_stars_case', False)
        stars_price = case.get('stars_price', 0)
        
        await msg.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_case_open_keyboard(
                case_id, 
                await db.can_user_open_case(user_id, case_id), 
                remaining_spins,
                is_stars_case,
                stars_price
            )
        )
        await callback.answer("🎉 Кейс открыт за промо!")
        
        logger.info(f"Пользователь {user_id} открыл кейс {case_id} за бесплатную прокрутку и выиграл приз {prize['id']}")
    except Exception as e:
        logger.error(f"Ошибка при открытии кейса за промо: {e}", exc_info=True)
        await callback.answer("Произошла ошибка при открытии кейса", show_alert=True)


@router.callback_query(F.data.startswith("case_stars_request:"))
async def request_stars_case_payment(callback: CallbackQuery):
    """Запросить оплату Stars кейса"""
    try:
        case_id = int(callback.data.split(":")[1])
        user_id = callback.from_user.id
        
        # Получаем информацию о кейсе
        case = await db.get_case(case_id)
        if not case:
            await callback.answer("Кейс не найден", show_alert=True)
            return
        
        # Проверяем, что это Stars кейс
        if not case.get('is_stars_case'):
            await callback.answer("Этот кейс не является Stars кейсом", show_alert=True)
            return
        
        stars_price = case.get('stars_price', 0)
        if stars_price <= 0:
            await callback.answer("Цена Stars кейса не установлена", show_alert=True)
            return
        
        # Отправляем инвойс для оплаты Stars
        prices = [LabeledPrice(label=f"Открытие кейса: {case['name']}", amount=stars_price)]
        
        # Для Telegram Stars нужна клавиатура с кнопкой оплаты (pay=True)
        # или можно не передавать reply_markup вообще - Telegram добавит кнопку автоматически
        payment_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"⭐ Оплатить {stars_price} Stars", pay=True)],
            [InlineKeyboardButton(text="◀️ Назад", callback_data=f"case_open:{case_id}")]
        ])
        
        await callback.bot.send_invoice(
            chat_id=user_id,
            title=f"Открытие кейса: {case['name']}",
            description=case.get('description', '') or f"Открыть кейс {case['name']} за {stars_price} Stars",
            payload=f"case_stars:{case_id}:{user_id}",
            provider_token="",  # Пустая строка для Telegram Stars
            currency="XTR",  # XTR - валюта Telegram Stars
            prices=prices,
            reply_markup=payment_keyboard
        )
        
        await callback.answer()
        logger.info(f"Пользователь {user_id} запросил оплату Stars кейса {case_id}")
    except Exception as e:
        logger.error(f"Ошибка при запросе оплаты Stars кейса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка при запросе оплаты", show_alert=True)


@router.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    """Обработка pre-checkout запроса для Stars кейсов"""
    try:
        payload = pre_checkout_query.invoice_payload
        
        # Проверяем, что это запрос для Stars кейса
        if payload.startswith("case_stars:"):
            parts = payload.split(":")
            if len(parts) >= 3:
                case_id = int(parts[1])
                user_id = int(parts[2])
                
                # Проверяем, что пользователь совпадает
                if pre_checkout_query.from_user.id != user_id:
                    await pre_checkout_query.answer(ok=False, error_message="Ошибка авторизации")
                    return
                
                # Получаем информацию о кейсе
                case = await db.get_case(case_id)
                if not case or not case.get('is_stars_case'):
                    await pre_checkout_query.answer(ok=False, error_message="Кейс не найден или недоступен")
                    return
                
                # Подтверждаем платеж
                await pre_checkout_query.answer(ok=True)
                logger.info(f"Pre-checkout подтвержден для Stars кейса {case_id}, пользователь {user_id}")
                return
        
        # Для других типов платежей подтверждаем по умолчанию
        await pre_checkout_query.answer(ok=True)
    except Exception as e:
        logger.error(f"Ошибка при обработке pre-checkout запроса: {e}", exc_info=True)
        await pre_checkout_query.answer(ok=False, error_message="Произошла ошибка при обработке платежа")


@router.message(F.successful_payment)
async def process_stars_case_payment(message: Message):
    """Обработка успешного платежа Stars кейса"""
    try:
        payment: SuccessfulPayment = message.successful_payment
        payload = payment.invoice_payload
        user_id = message.from_user.id
        
        # Проверяем, что это платеж за Stars кейс
        if not payload.startswith("case_stars:"):
            # Это не наш платеж, игнорируем
            return
        
        parts = payload.split(":")
        if len(parts) < 3:
            logger.error(f"Неверный формат payload для Stars кейса: {payload}")
            return
        
        case_id = int(parts[1])
        expected_user_id = int(parts[2])
        
        # Проверяем, что пользователь совпадает
        if user_id != expected_user_id:
            logger.error(f"Несоответствие user_id в платеже: ожидалось {expected_user_id}, получено {user_id}")
            return
        
        # Получаем информацию о кейсе
        case = await db.get_case(case_id)
        if not case:
            await message.answer("❌ Кейс не найден. Обратитесь к администратору.")
            logger.error(f"Кейс {case_id} не найден после успешного платежа")
            return
        
        if not case.get('is_stars_case'):
            await message.answer("❌ Ошибка: кейс не является Stars кейсом.")
            logger.error(f"Кейс {case_id} не является Stars кейсом после успешного платежа")
            return
        
        # Проверяем, что сумма платежа соответствует цене кейса
        stars_price = case.get('stars_price', 0)
        if payment.total_amount != stars_price:
            logger.warning(f"Несоответствие суммы платежа: ожидалось {stars_price}, получено {payment.total_amount}")
        
        # Анимация открытия кейса
        animation_messages = [
            "🎁 Открываем кейс за Stars...",
            "✨ Ищем приз...",
            "🎰 Крутим барабан...",
            "🎯 Определяем награду...",
            "🎉 Почти готово..."
        ]
        
        # Отправляем анимацию
        msg = await message.answer(
            f"📦 <b>{case['name']}</b>\n\n{animation_messages[0]}",
            parse_mode="HTML"
        )
        
        for anim_text in animation_messages[1:]:
            await asyncio.sleep(0.5)
            await msg.edit_text(
                f"📦 <b>{case['name']}</b>\n\n{anim_text}",
                parse_mode="HTML"
            )
        
        await asyncio.sleep(0.5)
        
        # Выбираем случайный приз
        prize = await db.select_random_prize(case_id)
        if not prize:
            await msg.edit_text(
                "❌ Ошибка: в кейсе нет призов. Обратитесь к администратору.",
                parse_mode="HTML"
            )
            logger.error(f"В Stars кейсе {case_id} нет призов после успешного платежа")
            return
        
        # Записываем открытие кейса (без блокировки на 24 часа для Stars кейсов)
        await db.open_case(user_id, case_id, prize['id'])
        
        # Добавляем донат на баланс пользователя
        if prize['donate_amount'] > 0:
            await db.add_to_user_balance(
                user_id,
                prize['donate_amount'],
                source="case_prize_stars",
                description=f"Приз из Stars кейса: {prize['prize_name']}"
            )
        
        # Формируем сообщение о выигрыше
        text = (
            f"🎉 <b>Поздравляем!</b>\n\n"
            f"Вы выиграли:\n"
            f"<b>{prize['prize_name']}</b>\n"
        )
        
        if prize.get('prize_description'):
            text += f"\n{prize['prize_description']}\n"
        
        if prize['donate_amount'] > 0:
            balance = await db.get_user_balance(user_id)
            text += (
                f"\n💰 Вам начислено: <b>{prize['donate_amount']} доната</b>\n"
                f"💵 Ваш баланс: <b>{balance} доната</b>"
            )
        
        await msg.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_case_open_keyboard(case_id, True, 0, True, stars_price)
        )
        
        logger.info(f"Пользователь {user_id} успешно открыл Stars кейс {case_id} и выиграл приз {prize['id']}")
    except Exception as e:
        logger.error(f"Ошибка при обработке платежа Stars кейса: {e}", exc_info=True)
        await message.answer("❌ Произошла ошибка при открытии кейса. Обратитесь к администратору.")


@router.callback_query(F.data == "referral_system")
async def show_referral_system(callback: CallbackQuery):
    """Показать реферальную систему"""
    try:
        user_id = callback.from_user.id
        
        # Получаем статистику рефералов пользователя
        stats = await db.get_referral_statistics(user_id)
        reward_amount = await db.get_referral_reward_amount()
        
        # Получаем имя бота для создания ссылки
        bot_info = await callback.bot.get_me()
        bot_username = bot_info.username
        referral_link = f"https://t.me/{bot_username}?start={user_id}"
        
        # Получаем список рефералов
        referrals = await db.get_user_referrals(user_id)
        
        text = f"👥 <b>Реферальная система</b>\n\n"
        text += f"💰 Награда за приглашение: <b>{reward_amount} доната</b>\n\n"
        text += f"📊 Ваша статистика:\n"
        text += f"• Всего приглашено: <b>{stats['total_referrals']}</b>\n"
        text += f"• Всего заработано: <b>{stats['total_rewards']} доната</b>\n\n"
        text += f"🔗 <b>Ваша реферальная ссылка:</b>\n"
        text += f"<code>{referral_link}</code>\n\n"
        text += f"📝 <b>Как это работает:</b>\n"
        text += f"1. Поделитесь своей ссылкой с друзьями\n"
        text += f"2. Друг переходит по ссылке и подписывается на каналы\n"
        text += f"3. Вы получаете <b>{reward_amount} доната</b> на баланс!\n\n"
        text += f"💡 <b>Совет, как привести много рефералов:</b>\n"
        text += f"1. 📢 Спамьте ссылкой в комментариях всех групп связанных с Блек Рашей, так все сто процентов увидят вас\n"
        text += f"2. 💬 Спамьте ссылкой в чатах связанных с Блек Рашей\n\n"
        
        if referrals:
            text += f"<b>Ваши рефералы:</b>\n"
            for ref in referrals[:10]:  # Показываем последние 10
                ref_name = ref.get('first_name') or ref.get('username') or f"ID: {ref['referred_id']}"
                text += f"• {ref_name} - {ref['reward_amount']} доната\n"
        
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="◀️ Назад к кейсам", callback_data="back_to_cases_menu")]
            ]
        )
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=keyboard
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при показе реферальной системы: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "case_balance")
async def show_balance(callback: CallbackQuery):
    """Показать баланс пользователя"""
    try:
        user_id = callback.from_user.id
        balance = await db.get_user_balance(user_id)
        history = await db.get_balance_history(user_id, limit=10)
        
        text = f"💵 <b>Мой баланс</b>\n\n"
        text += f"💰 Текущий баланс: <b>{balance} доната</b>\n\n"
        
        if history:
            text += "<b>Последние операции:</b>\n"
            for entry in history[:10]:
                amount = entry['amount']
                source = entry['source']
                description = entry.get('description', '')
                created_at = entry['created_at']
                
                amount_text = f"+{amount}" if amount > 0 else str(amount)
                text += f"• {amount_text} доната - {description or source}\n"
        else:
            text += "История операций пуста."
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=get_balance_keyboard()
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при показе баланса: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "case_recent_wins")
async def show_recent_wins(callback: CallbackQuery):
    """Показать последние выигрыши"""
    try:
        from time_utils import moscow_strftime, moscow_from_str
        
        # Получаем топ-5 выигрышей
        top_wins = await db.get_top_case_wins(limit=5)
        
        # Получаем последние 10 выигрышей
        recent_wins = await db.get_recent_case_wins(limit=10)
        
        text = "🏆 <b>Последние выигрыши</b>\n\n"
        
        # Топ-5 выигрышей с датой
        if top_wins:
            text += "🥇 <b>Топ выигрыши:</b>\n"
            for i, win in enumerate(top_wins, 1):
                prize_name = win.get('prize_name', 'Неизвестный приз')
                donate_amount = win.get('donate_amount', 0)
                opened_at = win.get('opened_at', '')
                
                # Форматируем дату
                try:
                    if opened_at:
                        dt = moscow_from_str(opened_at)
                        date_str = moscow_strftime(dt, '%d.%m.%Y')
                    else:
                        date_str = 'Неизвестно'
                except:
                    date_str = opened_at[:10] if opened_at else 'Неизвестно'
                
                username = win.get('username')
                user_display = f"@{username}" if username else f"ID: {win.get('user_id', '?')}"
                
                text += f"{i}. <b>{prize_name}</b> - {donate_amount} доната\n"
                text += f"   👤 {user_display} | 📅 {date_str}\n\n"
        else:
            text += "🥇 <b>Топ выигрыши:</b>\n"
            text += "Пока нет выигрышей.\n\n"
        
        # Последние 10 выигрышей с временем
        if recent_wins:
            text += "📋 <b>Последние выигрыши:</b>\n"
            for win in recent_wins:
                prize_name = win.get('prize_name', 'Неизвестный приз')
                donate_amount = win.get('donate_amount', 0)
                opened_at = win.get('opened_at', '')
                
                # Форматируем время
                try:
                    if opened_at:
                        dt = moscow_from_str(opened_at)
                        time_str = moscow_strftime(dt, '%d.%m.%Y %H:%M')
                    else:
                        time_str = 'Неизвестно'
                except:
                    time_str = opened_at[:16] if opened_at else 'Неизвестно'
                
                username = win.get('username')
                user_display = f"@{username}" if username else f"ID: {win.get('user_id', '?')}"
                
                text += f"• <b>{prize_name}</b> - {donate_amount} доната\n"
                text += f"  👤 {user_display} | 🕐 {time_str}\n"
        else:
            text += "📋 <b>Последние выигрыши:</b>\n"
            text += "Пока нет выигрышей."
        
        # Кнопка назад
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_cases_menu")]
        ])
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=keyboard
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при показе последних выигрышей: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


# Обработчики для вывода доната

@router.callback_query(F.data == "withdraw_balance")
async def start_withdrawal(callback: CallbackQuery, state: FSMContext):
    """Начать процесс вывода доната"""
    try:
        user_id = callback.from_user.id
        
        # Получаем минимальную сумму вывода из настроек
        withdrawal_settings = await db.get_withdrawal_settings()
        min_withdrawal_amount = withdrawal_settings.get('min_amount', 450)
        
        # Проверяем, есть ли уже активная заявка
        has_pending = await db.has_pending_withdrawal_request(user_id)
        if has_pending:
            await callback.answer(
                "❌ У вас уже есть активная заявка на вывод.\n"
                "Дождитесь обработки текущей заявки перед созданием новой.",
                show_alert=True
            )
            return
        
        balance = await db.get_user_balance(user_id)
        
        if balance < min_withdrawal_amount:
            await callback.answer(
                f"❌ Минимальная сумма вывода: {min_withdrawal_amount} доната\n"
                f"Ваш баланс: {balance} доната",
                show_alert=True
            )
            return
        
        await state.set_state(WithdrawalStates.waiting_for_nickname)
        await state.update_data(amount=balance)
        
        await callback.message.edit_text(
            f"💸 <b>Вывод доната</b>\n\n"
            f"💰 Ваш баланс: <b>{balance} доната</b>\n"
            f"📋 Минимальная сумма вывода: {min_withdrawal_amount} доната\n\n"
            f"📝 Пожалуйста, введите ваш игровой ник на проекте BLACK RUSSIA:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_withdrawal")]
            ])
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при начале вывода: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "cancel_withdrawal")
async def cancel_withdrawal(callback: CallbackQuery, state: FSMContext):
    """Отменить процесс вывода"""
    await state.clear()
    await callback.message.edit_text(
        "❌ Вывод доната отменен.",
        reply_markup=get_balance_keyboard()
    )
    await callback.answer()


@router.message(WithdrawalStates.waiting_for_nickname)
async def process_nickname(message: Message, state: FSMContext):
    """Обработать ввод игрового ника"""
    try:
        nickname = message.text.strip()
        if len(nickname) < 2:
            await message.answer("❌ Ник слишком короткий. Пожалуйста, введите корректный ник:")
            return
        
        await state.update_data(game_nickname=nickname)
        await state.set_state(WithdrawalStates.waiting_for_server)
        
        await message.answer(
            f"✅ Ник сохранен: <b>{nickname}</b>\n\n"
            f"📝 Теперь введите название сервера, на котором вы играете:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_withdrawal")]
            ])
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке ника: {e}", exc_info=True)
        await message.answer("Произошла ошибка. Попробуйте еще раз.")


@router.message(WithdrawalStates.waiting_for_server)
async def process_server(message: Message, state: FSMContext):
    """Обработать ввод сервера"""
    try:
        server_name = message.text.strip()
        if len(server_name) < 2:
            await message.answer("❌ Название сервера слишком короткое. Пожалуйста, введите корректное название:")
            return
        
        data = await state.get_data()
        amount = data.get('amount')
        game_nickname = data.get('game_nickname')
        
        await state.update_data(server_name=server_name)
        await state.set_state(WithdrawalStates.confirming_withdrawal)
        
        text = (
            f"📋 <b>Подтверждение заявки на вывод</b>\n\n"
            f"💰 Сумма вывода: <b>{amount} доната</b>\n"
            f"👤 Игровой ник: <b>{game_nickname}</b>\n"
            f"🖥️ Сервер: <b>{server_name}</b>\n\n"
            f"Проверьте данные. Если все верно, подтвердите заявку:"
        )
        
        await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_withdrawal")],
                [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_withdrawal")]
            ])
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке сервера: {e}", exc_info=True)
        await message.answer("Произошла ошибка. Попробуйте еще раз.")


@router.callback_query(F.data == "confirm_withdrawal")
async def confirm_withdrawal(callback: CallbackQuery, state: FSMContext):
    """Подтвердить заявку на вывод"""
    try:
        data = await state.get_data()
        user_id = callback.from_user.id
        amount = data.get('amount')
        game_nickname = data.get('game_nickname')
        server_name = data.get('server_name')
        
        # Проверяем, есть ли уже активная заявка
        has_pending = await db.has_pending_withdrawal_request(user_id)
        if has_pending:
            await callback.answer(
                "❌ У вас уже есть активная заявка на вывод.\n"
                "Дождитесь обработки текущей заявки перед созданием новой.",
                show_alert=True
            )
            await state.clear()
            return
        
        # Проверяем баланс еще раз
        balance = await db.get_user_balance(user_id)
        if balance < amount:
            await callback.answer("❌ Недостаточно средств на балансе", show_alert=True)
            await state.clear()
            return
        
        # Создаем заявку
        request_id = await db.create_withdrawal_request(
            user_id=user_id,
            amount=amount,
            game_nickname=game_nickname,
            server_name=server_name
        )
        
        await state.clear()
        
        await callback.message.edit_text(
            f"✅ <b>Заявка на вывод создана!</b>\n\n"
            f"📋 Номер заявки: <b>#{request_id}</b>\n"
            f"💰 Сумма: <b>{amount} доната</b>\n"
            f"👤 Ник: <b>{game_nickname}</b>\n"
            f"🖥️ Сервер: <b>{server_name}</b>\n\n"
            f"⏳ Ваша заявка будет обработана администратором в ближайшее время.\n"
            f"Вы получите уведомление, когда выплата будет выполнена.",
            parse_mode="HTML",
            reply_markup=get_balance_keyboard()
        )
        await callback.answer("✅ Заявка создана!")
        
        logger.info(f"Создана заявка на вывод #{request_id} от пользователя {user_id}: {amount} доната")
    except Exception as e:
        logger.error(f"Ошибка при создании заявки на вывод: {e}", exc_info=True)
        await callback.answer("Произошла ошибка при создании заявки", show_alert=True)
        await state.clear()


# Обработчики для промокодов
@router.callback_query(F.data == "enter_promocode")
async def start_promocode_entry(callback: CallbackQuery, state: FSMContext):
    """Начать процесс ввода промокода"""
    try:
        await state.set_state(PromocodeStates.waiting_for_promocode)
        await callback.message.edit_text(
            "🎁 <b>Ввод промокода</b>\n\n"
            "Введите промокод для получения награды:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_promocode")]
            ])
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка при начале ввода промокода: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.callback_query(F.data == "cancel_promocode")
async def cancel_promocode(callback: CallbackQuery, state: FSMContext):
    """Отменить ввод промокода"""
    try:
        await state.clear()
        await callback.message.edit_text(
            "📦 <b>Кейсы</b>\n\n"
            "Выберите действие:",
            parse_mode="HTML",
            reply_markup=get_cases_menu_keyboard()
        )
        await callback.answer("Ввод промокода отменен")
    except Exception as e:
        logger.error(f"Ошибка при отмене ввода промокода: {e}", exc_info=True)
        await callback.answer("Произошла ошибка", show_alert=True)


@router.message(PromocodeStates.waiting_for_promocode)
async def process_promocode(message: Message, state: FSMContext):
    """Обработать введенный промокод"""
    try:
        user_id = message.from_user.id
        code = message.text.strip()
        
        # Получаем промокод бота
        promocode = await db.get_bot_promocode_by_code(code)
        
        if not promocode:
            await message.answer(
                "❌ <b>Промокод не найден</b>\n\n"
                "Проверьте правильность ввода и попробуйте еще раз.\n"
                "Или нажмите 'Отмена' для возврата в меню.",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_promocode")]
                ])
            )
            return
        
        # Проверяем, активен ли промокод
        if promocode['is_active'] != 1:
            await message.answer(
                "❌ <b>Промокод неактивен</b>\n\n"
                "Этот промокод был деактивирован администратором.",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_promocode")]
                ])
            )
            return
        
        # Проверяем, не исчерпан ли лимит использований
        if promocode['current_uses'] >= promocode['max_uses']:
            await message.answer(
                "❌ <b>Промокод исчерпан</b>\n\n"
                "Лимит использований этого промокода достигнут.",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_promocode")]
                ])
            )
            return
        
        # Проверяем, использовал ли пользователь уже этот промокод бота
        if await db.has_user_used_bot_promocode(user_id, promocode['id']):
            await message.answer(
                "❌ <b>Промокод уже использован</b>\n\n"
                "Вы уже использовали этот промокод ранее.\n"
                "Каждый промокод можно использовать только один раз.",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_promocode")]
                ])
            )
            return
        
        # Используем промокод бота
        success = await db.use_bot_promocode(user_id, promocode['id'])
        
        if not success:
            await message.answer(
                "❌ <b>Ошибка при активации промокода</b>\n\n"
                "Попробуйте позже или обратитесь в поддержку.",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_promocode")]
                ])
            )
            return
        
        # Выдаем награду
        reward_type = promocode['reward_type']
        reward_value = promocode['reward_value']
        
        reward_text = ""
        
        if reward_type == "donate":
            # Награда - донат
            await db.add_to_user_balance(
                user_id=user_id,
                amount=reward_value,
                source="promocode",
                description=f"Промокод: {code}"
            )
            reward_text = f"💰 <b>{reward_value} доната</b> добавлено на ваш баланс!"
        
        elif reward_type == "case_spins":
            # Награда - бесплатные прокрутки кейса
            case_id = promocode['case_id']
            if not case_id:
                await message.answer(
                    "❌ <b>Ошибка конфигурации промокода</b>\n\n"
                    "Промокод настроен неправильно. Обратитесь в поддержку.",
                    parse_mode="HTML",
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_promocode")]
                    ])
                )
                return
            
            # Добавляем бесплатные прокрутки пользователю
            await db.add_free_case_spins(user_id, case_id, reward_value)
            
            case = await db.get_case(case_id)
            case_name = case['name'] if case else f"кейс #{case_id}"
            reward_text = f"🎁 <b>{reward_value} бесплатная прокрутка</b> для кейса \"{case_name}\"!\n\n💡 Вы можете использовать её в любое время через кнопку \"Открыть за промо\"!"
        
        await state.clear()
        
        await message.answer(
            f"✅ <b>Промокод активирован!</b>\n\n"
            f"🎁 Промокод: <b>{code}</b>\n"
            f"{reward_text}\n\n"
            f"Спасибо за использование промокода!",
            parse_mode="HTML",
            reply_markup=get_cases_menu_keyboard()
        )
        
        logger.info(f"Пользователь {user_id} использовал промокод {code}, награда: {reward_type}={reward_value}")
        
    except Exception as e:
        logger.error(f"Ошибка при обработке промокода: {e}", exc_info=True)
        await message.answer(
            "❌ Произошла ошибка при обработке промокода.\n"
            "Попробуйте позже или обратитесь в поддержку.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_promocode")]
            ])
        )

