#!/bin/bash
cd /home/user1/sites/brhelper

echo "Останавливаем старые процессы..."
pkill -f "python.*main.py" 2>/dev/null
pkill -f "python.*run_web.py" 2>/dev/null
pkill -f "uvicorn.*web_app" 2>/dev/null
sleep 2

echo "Запускаем бота..."
nohup python3 main.py >> bot.log 2>&1 &
BOT_PID=$!

echo "Запускаем веб-сервер..."
nohup python3 run_web.py >> web.log 2>&1 &
WEB_PID=$!

sleep 3

echo "Проверяем статус..."
if ps -p $BOT_PID > /dev/null 2>&1; then
    echo "✓ Бот запущен (PID: $BOT_PID)"
else
    echo "✗ Бот не запустился! Проверьте bot.log"
    tail -20 bot.log
fi

if ps -p $WEB_PID > /dev/null 2>&1; then
    echo "✓ Веб-сервер запущен (PID: $WEB_PID)"
else
    echo "✗ Веб-сервер не запустился! Проверьте web.log"
    tail -20 web.log
fi

echo ""
echo "Готово! Логи:"
echo "  Бот: tail -f bot.log"
echo "  Веб: tail -f web.log"

