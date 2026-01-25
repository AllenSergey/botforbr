#!/bin/bash
cd /home/user1/sites/brhelper

# Останавливаем процессы только из этой папки
pkill -f "/home/user1/sites/brhelper/main.py"
pkill -f "/home/user1/sites/brhelper/run_web.py"
pkill -f "uvicorn.*web_app.*brhelper"

sleep 2

# Запускаем бота
nohup python3 main.py >> bot.log 2>&1 &

# Запускаем веб-сервер
nohup python3 run_web.py >> web.log 2>&1 &

sleep 3

echo "Сервисы перезапущены"
ps aux | grep -E "/home/user1/sites/brhelper/(main.py|run_web.py)" | grep -v grep

