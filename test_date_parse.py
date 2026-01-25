from datetime import datetime

s = '2026-01-19T09:34'
formats = [
    '%Y-%m-%dT%H:%M:%S',
    '%Y-%m-%dT%H:%M',
    '%Y-%m-%d %H:%M:%S',
    '%Y-%m-%d %H:%M:%S.%f',
    '%Y-%m-%d',
]

print(f"Парсим строку: {repr(s)}")
for fmt in formats:
    try:
        d = datetime.strptime(s, fmt)
        print(f"✓ Успех с форматом {fmt}: {d}")
        break
    except ValueError as e:
        print(f"✗ Ошибка с форматом {fmt}: {e}")
