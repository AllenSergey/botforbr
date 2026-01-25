#!/bin/bash
# Безопасный перезапуск бота и веб-сервера только из текущей папки
# Не затрагивает процессы из других папок

cd /home/user1/sites/brhelper

PROJECT_PATH="/home/user1/sites/brhelper"

echo "=========================================="
echo "Безопасный перезапуск сервисов"
echo "=========================================="

# Останавливаем только процессы из этой папки
echo ""
echo "1. Останавливаем процессы из $PROJECT_PATH..."

# Используем полный путь для точного поиска
pkill -f "$PROJECT_PATH/main.py" 2>/dev/null && echo "   ✓ Бот остановлен" || echo "   ℹ Бот не был запущен"
pkill -f "$PROJECT_PATH/run_web.py" 2>/dev/null && echo "   ✓ Веб-сервер остановлен" || echo "   ℹ Веб-сервер не был запущен"

sleep 2

# Проверяем, что процессы действительно остановлены
REMAINING=$(ps aux | grep -E "$PROJECT_PATH/(main.py|run_web.py)" | grep -v grep | wc -l)
if [ "$REMAINING" -gt 0 ]; then
    echo "   ⚠ Принудительная остановка..."
    pkill -9 -f "$PROJECT_PATH/main.py" 2>/dev/null
    pkill -9 -f "$PROJECT_PATH/run_web.py" 2>/dev/null
    sleep 1
fi

# Запускаем бота
echo ""
echo "2. Запускаем бота..."
nohup python3 main.py >> bot.log 2>&1 &
sleep 2

# Запускаем веб-сервер
echo "3. Запускаем веб-сервер..."
nohup python3 run_web.py >> web.log 2>&1 &
sleep 2

# Проверяем статус
echo ""
echo "4. Проверяем статус..."
BOT_PID=$(pgrep -f "$PROJECT_PATH/main.py" | head -1)
WEB_PID=$(pgrep -f "$PROJECT_PATH/run_web.py" | head -1)

if [ -n "$BOT_PID" ]; then
    echo "   ✓ БОТ ЗАПУЩЕН (PID: $BOT_PID)"
else
    echo "   ✗ БОТ НЕ ЗАПУЩЕН!"
fi

if [ -n "$WEB_PID" ]; then
    echo "   ✓ ВЕБ-СЕРВЕР ЗАПУЩЕН (PID: $WEB_PID)"
else
    echo "   ✗ ВЕБ-СЕРВЕР НЕ ЗАПУЩЕН!"
fi

echo ""
echo "=========================================="
echo "Перезапуск завершен"
echo "=========================================="








