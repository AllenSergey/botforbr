#!/usr/bin/env python3
import subprocess
import time
import os

os.chdir('/home/user1/sites/brhelper')

# Останавливаем процессы
print("Останавливаем процессы...")
subprocess.run(['pkill', '-f', 'python.*main.py'], check=False)
subprocess.run(['pkill', '-f', 'python.*run_web.py'], check=False)
subprocess.run(['pkill', '-f', 'uvicorn.*web_app'], check=False)

time.sleep(2)

# Запускаем бота
print("Запускаем бота...")
with open('bot.log', 'a') as f:
    subprocess.Popen(['python3', 'main.py'], stdout=f, stderr=subprocess.STDOUT)

# Запускаем веб-сервер
print("Запускаем веб-сервер...")
with open('web.log', 'a') as f:
    subprocess.Popen(['python3', 'run_web.py'], stdout=f, stderr=subprocess.STDOUT)

time.sleep(3)

print("Проверяем процессы...")
result = subprocess.run(['pgrep', '-f', 'python.*main.py'], capture_output=True, text=True)
if result.stdout.strip():
    print(f"Бот запущен (PID: {result.stdout.strip()})")
else:
    print("Бот не запущен!")

result = subprocess.run(['pgrep', '-f', 'python.*run_web.py'], capture_output=True, text=True)
if result.stdout.strip():
    print(f"Веб-сервер запущен (PID: {result.stdout.strip()})")
else:
    print("Веб-сервер не запущен!")

print("Готово!")

