"""
Утилиты для работы с московским временем
"""
from datetime import datetime, timedelta
import pytz

# Московский часовой пояс (UTC+3)
MOSCOW_TZ = pytz.timezone('Europe/Moscow')


def moscow_now() -> datetime:
    """Получить текущее московское время"""
    return datetime.now(MOSCOW_TZ)


def moscow_datetime(dt: datetime = None) -> datetime:
    """Преобразовать datetime в московское время"""
    if dt is None:
        return moscow_now()
    
    # Если datetime уже имеет timezone, конвертируем в московское
    if dt.tzinfo is not None:
        return dt.astimezone(MOSCOW_TZ)
    
    # Если datetime без timezone, считаем что это UTC и конвертируем
    utc_dt = pytz.utc.localize(dt)
    return utc_dt.astimezone(MOSCOW_TZ)


def moscow_strftime(dt: datetime = None, fmt: str = '%Y-%m-%d %H:%M:%S') -> str:
    """Форматировать московское время в строку"""
    if dt is None:
        dt = moscow_now()
    elif dt.tzinfo is None:
        # Если без timezone, считаем что это UTC
        dt = pytz.utc.localize(dt).astimezone(MOSCOW_TZ)
    else:
        dt = dt.astimezone(MOSCOW_TZ)
    
    return dt.strftime(fmt)


def moscow_from_str(timestamp_str: str) -> datetime:
    """Парсить строку timestamp как московское время"""
    # Пробуем разные форматы
    formats = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d %H:%M:%S.%f',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%S.%f',
        '%Y-%m-%dT%H:%M:%S%z',
        '%Y-%m-%dT%H:%M:%S.%f%z',
    ]
    
    for fmt in formats:
        try:
            dt = datetime.strptime(timestamp_str, fmt)
            if dt.tzinfo is None:
                # Если без timezone, считаем что это уже московское время
                return MOSCOW_TZ.localize(dt)
            return dt.astimezone(MOSCOW_TZ)
        except ValueError:
            continue
    
    # Если ничего не подошло, пробуем fromisoformat
    try:
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        return dt.astimezone(MOSCOW_TZ)
    except:
        pass
    
    raise ValueError(f"Не удалось распарсить timestamp: {timestamp_str}")

