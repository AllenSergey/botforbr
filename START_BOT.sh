#!/bin/bash
# Скрипт для запуска бота и веб-сервера (ПРОДАКШН)
# Используется только на сервере для запуска стабильной версии

cd /home/user1/sites/brhelper

echo "=========================================="
echo "Запуск бота и веб-сервера (ПРОДАКШН)"
echo "=========================================="

# Убеждаемся, что используем продакшн окружение
unset ENVIRONMENT
export ENVIRONMENT=production

# Останавливаем старые процессы
echo ""
echo "1. Останавливаем старые процессы..."
pkill -9 -f "python.*main.py" 2>/dev/null
pkill -9 -f "python.*run_web.py" 2>/dev/null
pkill -9 -f "uvicorn.*web_app" 2>/dev/null
sleep 1

# Удаляем кэш Python
echo ""
echo "2. Очищаем кэш Python..."
find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true
find . -name "*.pyo" -delete 2>/dev/null || true

# Запускаем бота
echo ""
echo "3. Запускаем бота (продакшн)..."
nohup env ENVIRONMENT=production python3 main.py >> bot.log 2>&1 &
sleep 2

# Запускаем веб-сервер  
echo ""
echo "4. Запускаем веб-сервер (продакшн)..."
nohup env ENVIRONMENT=production python3 run_web.py >> web.log 2>&1 &
sleep 2

# Проверяем статус
echo ""
echo "5. Проверяем статус..."
echo ""

BOT_PID=$(pgrep -f "python.*main.py" | head -1)
if [ -n "$BOT_PID" ]; then
    echo "✓ БОТ ЗАПУЩЕН (PID: $BOT_PID)"
else
    echo "✗ БОТ НЕ ЗАПУЩЕН!"
    echo ""
    echo "Последние 15 строк лога бота:"
    echo "----------------------------------------"
    tail -15 bot.log
    echo "----------------------------------------"
fi

echo ""

WEB_PID=$(pgrep -f "python.*run_web.py" | head -1)
if [ -n "$WEB_PID" ]; then
    echo "✓ ВЕБ-СЕРВЕР ЗАПУЩЕН (PID: $WEB_PID)"
else
    echo "✗ ВЕБ-СЕРВЕР НЕ ЗАПУЩЕН!"
    echo ""
    echo "Последние 15 строк лога веб-сервера:"
    echo "----------------------------------------"
    tail -15 web.log
    echo "----------------------------------------"
fi

echo ""
echo "=========================================="
echo "Для просмотра логов в реальном времени:"
echo "  tail -f bot.log"
echo "  tail -f web.log"
echo "=========================================="

