#!/bin/bash
# Скрипт для перезапуска бота и веб-сервера BRHelper
# Использование: ./restart.sh

# Получаем директорию скрипта
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "========================================"
echo "  Перезапуск BRHelper Bot и Web Server"
echo "========================================"
echo ""

# Определяем путь проекта
PROJECT_PATH="$SCRIPT_DIR"

echo "[1/4] Остановка существующих процессов..."

# Останавливаем процессы бота и веб-сервера
BOT_STOPPED=false
WEB_STOPPED=false

# Останавливаем бота
if pgrep -f "$PROJECT_PATH/main.py" > /dev/null 2>&1; then
    echo "  Останавливаем бота..."
    pkill -f "$PROJECT_PATH/main.py" 2>/dev/null || true
    sleep 1
    # Принудительная остановка, если процесс еще работает
    if pgrep -f "$PROJECT_PATH/main.py" > /dev/null 2>&1; then
        pkill -9 -f "$PROJECT_PATH/main.py" 2>/dev/null || true
    fi
    BOT_STOPPED=true
fi

# Останавливаем веб-сервер
if pgrep -f "$PROJECT_PATH/run_web.py" > /dev/null 2>&1 || pgrep -f "uvicorn.*web_app" > /dev/null 2>&1; then
    echo "  Останавливаем веб-сервер..."
    pkill -f "$PROJECT_PATH/run_web.py" 2>/dev/null || true
    pkill -f "uvicorn.*web_app" 2>/dev/null || true
    sleep 1
    # Принудительная остановка, если процесс еще работает
    if pgrep -f "$PROJECT_PATH/run_web.py" > /dev/null 2>&1 || pgrep -f "uvicorn.*web_app" > /dev/null 2>&1; then
        pkill -9 -f "$PROJECT_PATH/run_web.py" 2>/dev/null || true
        pkill -9 -f "uvicorn.*web_app" 2>/dev/null || true
    fi
    WEB_STOPPED=true
fi

if [ "$BOT_STOPPED" = true ] || [ "$WEB_STOPPED" = true ]; then
    echo "  Процессы остановлены. Ожидание 3 секунды..."
    sleep 3
else
    echo "  Активные процессы не найдены."
fi

echo ""
echo "[2/4] Проверка наличия файлов..."

# Проверяем наличие необходимых файлов
if [ ! -f "main.py" ]; then
    echo "  ОШИБКА: Файл main.py не найден!"
    exit 1
fi

if [ ! -f "run_web.py" ]; then
    echo "  ОШИБКА: Файл run_web.py не найден!"
    exit 1
fi

echo "  Файлы найдены."

echo ""
echo "[3/4] Запуск бота..."

# Запускаем бота
nohup python3 main.py >> bot.log 2>&1 &
BOT_PID=$!
sleep 2

# Проверяем, что процесс действительно запустился
if ps -p $BOT_PID > /dev/null 2>&1; then
    echo "  Бот запущен (PID: $BOT_PID)"
else
    echo "  ОШИБКА: Бот не запустился. Проверьте bot.log"
    exit 1
fi

echo ""
echo "[4/4] Запуск веб-сервера..."

# Запускаем веб-сервер
nohup python3 run_web.py >> web.log 2>&1 &
WEB_PID=$!
sleep 2

# Проверяем, что процесс действительно запустился
if ps -p $WEB_PID > /dev/null 2>&1; then
    echo "  Веб-сервер запущен (PID: $WEB_PID)"
else
    echo "  ОШИБКА: Веб-сервер не запустился. Проверьте web.log"
    exit 1
fi

sleep 2

echo ""
echo "========================================"
echo "  Проверка запущенных процессов..."
echo "========================================"
echo ""

# Проверяем запущенные процессы
BOT_RUNNING=false
WEB_RUNNING=false

BOT_PID=$(pgrep -f "$PROJECT_PATH/main.py" | head -1)
WEB_PID=$(pgrep -f "$PROJECT_PATH/run_web.py" | head -1)

if [ -n "$BOT_PID" ]; then
    echo "  [OK] Бот запущен (PID: $BOT_PID)"
    BOT_RUNNING=true
fi

if [ -n "$WEB_PID" ]; then
    echo "  [OK] Веб-сервер запущен (PID: $WEB_PID)"
    WEB_RUNNING=true
fi

echo ""

if [ "$BOT_RUNNING" = true ] && [ "$WEB_RUNNING" = true ]; then
    echo "========================================"
    echo "  Все сервисы успешно запущены!"
    echo "========================================"
elif [ "$BOT_RUNNING" = true ]; then
    echo "  [WARNING] Бот запущен, но веб-сервер не обнаружен"
elif [ "$WEB_RUNNING" = true ]; then
    echo "  [WARNING] Веб-сервер запущен, но бот не обнаружен"
else
    echo "  [WARNING] Процессы не обнаружены. Проверьте логи."
fi

echo ""
echo "Логи:"
echo "  - Бот: bot.log"
echo "  - Веб: web.log"
echo ""
