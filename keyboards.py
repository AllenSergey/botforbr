from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Dict


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню бота"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🏢 Бизнесы")],
            [KeyboardButton(text="🚗 Характеристики автомобилей"), KeyboardButton(text="👕 Скины")],
            [KeyboardButton(text="⚙️ Крафты")],
            [KeyboardButton(text="🎁 Промокоды"), KeyboardButton(text="🖥️ Онлайн серверов")],
            [KeyboardButton(text="🎫 BLACK PASS"), KeyboardButton(text="🔧 Разное")],
            [KeyboardButton(text="📦 Кейсы")],
            [KeyboardButton(text="🎁 Розыгрыши")],
        ],
        resize_keyboard=True
    )
    return keyboard


def get_business_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура меню бизнесов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💼 Узнать финку бизнеса", callback_data="business_info_start")],
            [InlineKeyboardButton(text="📍 Расположение бизнесов", callback_data="business_locations_show")],
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ]
    )
    return keyboard


def get_business_type_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора типа бизнеса"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Уникальный", callback_data="business_type:unique")],
            [InlineKeyboardButton(text="Номерной", callback_data="business_type:numbered")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_business_menu")]
        ]
    )
    return keyboard


def get_numbered_types_keyboard(types: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура выбора типа номерного бизнеса"""
    buttons = []
    for business_type in types:
        buttons.append([InlineKeyboardButton(
            text=business_type['name'],
            callback_data=f"numbered_type:{business_type['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_business_type")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_unique_businesses_keyboard(businesses: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура выбора уникального бизнеса"""
    buttons = []
    for business in businesses:
        buttons.append([InlineKeyboardButton(
            text=business['name'],
            callback_data=f"business:{business['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_business_type")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_numbered_businesses_keyboard(businesses: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура выбора номерного бизнеса"""
    buttons = []
    for business in businesses:
        display_name = f"{business['name']} #{business['number']}"
        buttons.append([InlineKeyboardButton(
            text=display_name,
            callback_data=f"business:{business['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_numbered_types")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_back_to_business_type_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой назад к выбору типа бизнеса"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад к выбору типа", callback_data="back_to_business_type")]
        ]
    )
    return keyboard


def get_back_to_business_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой назад в меню бизнесов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад в меню бизнесов", callback_data="back_to_business_menu")]
        ]
    )
    return keyboard


def get_vehicle_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора автомобиля из результатов поиска"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🆕 Новое", callback_data="vehicles_new")],
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ]
    )
    return keyboard


def get_craft_materials_keyboard(materials: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура выбора материала для крафта"""
    buttons = []
    for material in materials:
        buttons.append([InlineKeyboardButton(
            text=material['name'],
            callback_data=f"craft_material:{material['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_back_to_craft_materials_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой назад к списку материалов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад к материалам", callback_data="back_to_craft_materials")]
        ]
    )
    return keyboard


def get_back_to_crafts_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой назад в меню крафтов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад в меню крафтов", callback_data="back_to_crafts_menu")]
        ]
    )
    return keyboard


def get_skins_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для поиска скинов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🆕 Новое", callback_data="skins_new")],
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ]
    )
    return keyboard


def get_crafts_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура меню крафтов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⚙️ Крафты", callback_data="crafts_search_start")],
            [InlineKeyboardButton(text="🔨 Материалы для крафта", callback_data="craft_materials_show")],
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ]
    )
    return keyboard


def get_crafts_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для поиска крафтов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_crafts_menu")]
        ]
    )
    return keyboard


def get_servers_online_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора действия с онлайн серверов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Поиск сервера", callback_data="server_search_start")],
            [InlineKeyboardButton(text="📊 График онлайна", callback_data="server_chart_period")],
            [InlineKeyboardButton(text="🏆 Топ 10 лучших серверов", callback_data="servers_top10")],
            [InlineKeyboardButton(text="📉 Топ 10 худших серверов", callback_data="servers_bottom10")],
            [InlineKeyboardButton(text="📋 Онлайн всех серверов", callback_data="servers_all")],
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ]
    )
    return keyboard


def get_server_chart_period_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора периода графика"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📅 День", callback_data="chart_period:day")],
            [InlineKeyboardButton(text="📆 Неделя", callback_data="chart_period:week")],
            [InlineKeyboardButton(text="📊 Месяц", callback_data="chart_period:month")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_servers_menu")]
        ]
    )
    return keyboard


def get_server_search_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для поиска конкретного сервера"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_servers_menu")]
        ]
    )
    return keyboard


def get_black_pass_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для BLACK PASS"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Информация о сезоне", callback_data="bp_season_info")],
            [InlineKeyboardButton(text="⭐ Делюкс награды", callback_data="bp_deluxe_rewards")],
            [InlineKeyboardButton(text="💎 Премиум уровни", callback_data="bp_premium_levels")],
            [InlineKeyboardButton(text="📋 Стандартные уровни", callback_data="bp_standard_levels")],
            [InlineKeyboardButton(text="✅ Задачи", callback_data="bp_tasks")],
            [InlineKeyboardButton(text="🔍 Поиск награды", callback_data="bp_search_level")],
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ]
    )
    return keyboard


def get_black_pass_tasks_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора типа задач"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📅 Ежедневные задачи", callback_data="bp_tasks_daily")],
            [InlineKeyboardButton(text="📆 Еженедельные задачи", callback_data="bp_tasks_weekly")],
            [InlineKeyboardButton(text="📋 Все задачи", callback_data="bp_tasks_all")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_black_pass")]
        ]
    )
    return keyboard


def get_back_to_black_pass_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой назад к BLACK PASS"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад к BLACK PASS", callback_data="back_to_black_pass")]
        ]
    )
    return keyboard


def get_misc_menu_keyboard(is_admin: bool = False) -> InlineKeyboardMarkup:
    """Клавиатура для меню Разное"""
    buttons = [
        [InlineKeyboardButton(text="📝 Команды", callback_data="misc_commands")],
        [InlineKeyboardButton(text="📊 Таблица опыта", callback_data="misc_exp_table")],
        [InlineKeyboardButton(text="🧮 Подсчет опыта", callback_data="misc_exp_calc")],
        [InlineKeyboardButton(text="📖 РП-Термины", callback_data="misc_rp_terms")],
    ]
    
    # Добавляем кнопки для админов
    if is_admin:
        buttons.insert(0, [InlineKeyboardButton(text="📢 Рассылка", callback_data="misc_broadcast")])
        buttons.insert(1, [InlineKeyboardButton(text="🔄 Ротация", callback_data="misc_rotation")])
    
    buttons.append([InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    return keyboard


def get_commands_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для меню Команды"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Поиск команды", callback_data="command_search_start")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_misc_menu")]
        ]
    )
    return keyboard


def get_back_to_commands_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой назад в меню Разное"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_misc_menu")]
        ]
    )
    return keyboard


def get_vip_status_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора VIP статуса"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Без VIP", callback_data="vip_status:none")],
            [InlineKeyboardButton(text="🥇 VIP GOLD", callback_data="vip_status:gold")],
            [InlineKeyboardButton(text="💎 VIP PLATINUM", callback_data="vip_status:platinum")],
            [InlineKeyboardButton(text="◀️ Отмена", callback_data="cancel_exp_calc")]
        ]
    )
    return keyboard


def get_cancel_exp_calc_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой отмены подсчета опыта"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Отмена", callback_data="cancel_exp_calc")]
        ]
    )
    return keyboard


def get_broadcast_type_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для выбора типа рассылки"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✍️ Создать сообщение", callback_data="broadcast_type:create")],
            [InlineKeyboardButton(text="📤 Переслать сообщение", callback_data="broadcast_type:forward")],
            [InlineKeyboardButton(text="◀️ Отмена", callback_data="cancel_broadcast")]
        ]
    )
    return keyboard


def get_broadcast_confirm_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для подтверждения рассылки"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Отправить рассылку", callback_data="broadcast_confirm:yes")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_broadcast")]
        ]
    )
    return keyboard


def get_broadcast_cancel_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой отмены рассылки"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Отмена", callback_data="cancel_broadcast")]
        ]
    )
    return keyboard


def get_rotation_cancel_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой отмены добавления ссылки ротации"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Отмена", callback_data="cancel_rotation")]
        ]
    )
    return keyboard


def get_rotation_skip_date_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой пропуска даты поста"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⏭️ Пропустить дату поста", callback_data="rotation_skip_date")],
            [InlineKeyboardButton(text="◀️ Отмена", callback_data="cancel_rotation")]
        ]
    )
    return keyboard


def get_subscription_keyboard(channels: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура для подписки на каналы"""
    buttons = []
    
    # Добавляем кнопки для каждого канала
    for channel in channels:
        channel_id = channel.get('channel_id')
        channel_username = channel.get('channel_username')
        channel_title = channel.get('channel_title') or channel_username or channel_id
        
        # Формируем URL канала в формате t.me/username
        if channel_username:
            # Если есть username, используем его
            username_clean = channel_username.lstrip('@')
            url = f"https://t.me/{username_clean}"
        elif channel_id.startswith('@'):
            # Если channel_id начинается с @
            username_clean = channel_id.lstrip('@')
            url = f"https://t.me/{username_clean}"
        else:
            # Если нет username, используем channel_id напрямую
            # Для числовых ID используем формат https://t.me/c/...
            if channel_id.startswith('-100'):
                # Убираем -100 и используем оставшиеся цифры
                channel_num = channel_id.replace('-100', '')
                url = f"https://t.me/c/{channel_num}"
            elif channel_id.startswith('-'):
                # Для других отрицательных ID
                channel_num = channel_id.lstrip('-')
                url = f"https://t.me/c/{channel_num}"
            else:
                # Если это просто число или строка
                url = f"https://t.me/{channel_id}"
        
        buttons.append([InlineKeyboardButton(
            text=f"📢 Подписаться: {channel_title}",
            url=url
        )])
    
    # Кнопка проверки подписки
    buttons.append([InlineKeyboardButton(
        text="✅ Проверить подписки",
        callback_data="check_subscription"
    )])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_cases_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура меню кейсов"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📦 Открыть кейс", callback_data="show_cases_list")],
            [InlineKeyboardButton(text="💵 Мой баланс", callback_data="case_balance")],
            [InlineKeyboardButton(text="🏆 Последние выигрыши", callback_data="case_recent_wins")],
            [InlineKeyboardButton(text="🎁 Ввести промокод", callback_data="enter_promocode")],
            [InlineKeyboardButton(text="👥 Реферальная система", callback_data="referral_system")],
            [InlineKeyboardButton(text="◀️ Назад в главное меню", callback_data="back_to_main")]
        ]
    )
    return keyboard


def get_cases_list_keyboard(cases: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура списка кейсов"""
    buttons = []
    for case in cases:
        buttons.append([InlineKeyboardButton(
            text=case['name'],
            callback_data=f"case_open:{case['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="✨ Повысить шансы", callback_data="case_boost_chances:0")])
    buttons.append([InlineKeyboardButton(text="💵 Мой баланс", callback_data="case_balance")])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_cases_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_case_open_keyboard(case_id: int, can_open: bool, free_spins: int = 0, 
                          is_stars_case: bool = False, stars_price: int = 0) -> InlineKeyboardMarkup:
    """Клавиатура для открытия кейса"""
    buttons = []
    
    if is_stars_case:
        # Для Stars кейса показываем кнопку для запроса инвойса
        buttons.append([InlineKeyboardButton(
            text=f"⭐ Открыть за {stars_price} Stars",
            callback_data=f"case_stars_request:{case_id}"
        )])
    else:
        # Для обычного кейса показываем стандартные кнопки
        if can_open:
            buttons.append([InlineKeyboardButton(
                text="🎁 Открыть кейс",
                callback_data=f"case_open_confirm:{case_id}"
            )])
        if free_spins > 0:
            buttons.append([InlineKeyboardButton(
                text=f"🎁 Открыть за промо ({free_spins})",
                callback_data=f"case_open_free:{case_id}"
            )])
    
    buttons.append([InlineKeyboardButton(text="◀️ Назад к кейсам", callback_data="back_to_cases_list")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_balance_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для баланса"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💸 Вывести донат", callback_data="withdraw_balance")],
            [InlineKeyboardButton(text="◀️ Назад к кейсам", callback_data="back_to_cases_menu")]
        ]
    )
    return keyboard

