from aiogram.fsm.state import State, StatesGroup


class BusinessStates(StatesGroup):
    """Состояния для работы с бизнесами"""
    choosing_business_type = State()  # Выбор типа бизнеса (уникальный/номерной)
    choosing_numbered_type = State()  # Выбор типа номерного бизнеса
    choosing_unique_business = State()  # Выбор уникального бизнеса
    choosing_numbered_business = State()  # Выбор номерного бизнеса


class VehicleStates(StatesGroup):
    """Состояния для работы с автомобилями"""
    waiting_for_vehicle_name = State()  # Ожидание ввода названия автомобиля


class SkinStates(StatesGroup):
    """Состояния для работы со скинами"""
    waiting_for_skin_name = State()  # Ожидание ввода названия скина


class CraftStates(StatesGroup):
    """Состояния для работы с крафтами"""
    waiting_for_craft_name = State()  # Ожидание ввода названия крафта


class ServerStates(StatesGroup):
    """Состояния для работы с онлайн серверов"""
    waiting_for_server_search = State()  # Ожидание ввода номера или названия сервера


class BlackPassStates(StatesGroup):
    """Состояния для работы с BLACK PASS"""
    waiting_for_level_search = State()  # Ожидание ввода названия награды для поиска


class CommandStates(StatesGroup):
    """Состояния для работы с командами"""
    waiting_for_command_search = State()  # Ожидание ввода ключевых слов для поиска команды


class ExpCalcStates(StatesGroup):
    """Состояния для подсчета опыта"""
    waiting_for_current_level = State()  # Ожидание ввода текущего уровня
    waiting_for_current_exp = State()  # Ожидание ввода текущего опыта
    waiting_for_target_level = State()  # Ожидание ввода целевого уровня
    waiting_for_vip_status = State()  # Ожидание выбора VIP статуса


class BroadcastStates(StatesGroup):
    """Состояния для работы с рассылками"""
    choosing_broadcast_type = State()  # Выбор типа рассылки (создать или переслать)
    waiting_for_message_text = State()  # Ожидание ввода текста сообщения
    waiting_for_message_image = State()  # Ожидание загрузки изображения
    waiting_for_forward_message = State()  # Ожидание пересылки сообщения
    confirming_broadcast = State()  # Подтверждение рассылки


class CaseStates(StatesGroup):
    """Состояния для работы с кейсами"""
    viewing_cases = State()  # Просмотр списка кейсов
    opening_case = State()  # Процесс открытия кейса


class WithdrawalStates(StatesGroup):
    """Состояния для работы с выводом доната"""
    waiting_for_nickname = State()  # Ожидание ввода игрового ника
    waiting_for_server = State()  # Ожидание ввода сервера
    confirming_withdrawal = State()  # Подтверждение заявки на вывод


class PromocodeStates(StatesGroup):
    """Состояния для работы с промокодами"""
    waiting_for_promocode = State()  # Ожидание ввода промокода


class RotationStates(StatesGroup):
    """Состояния для работы с ротацией ссылок"""
    waiting_for_url = State()  # Ожидание ввода URL ссылки
    waiting_for_order = State()  # Ожидание ввода порядка отображения
    waiting_for_post_date = State()  # Ожидание ввода даты поста (опционально)
