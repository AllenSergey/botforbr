#!/bin/bash
cd /home/user1/sites/brhelper

echo "=== Перезапуск бота и веб-сервера ==="

# Удаляем старые .pyc файлы
echo "1. Очищаем кэш Python..."
find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null
find . -name "*.pyc" -delete 2>/dev/null

# Перезапускаем сервисы через systemd
echo "2. Перезапускаем сервисы через systemd..."
systemctl restart brhelper-bot.service brhelper-web.service
sleep 3

# Проверяем статус
echo ""
echo "3. Проверяем статус..."
BOT_STATUS=$(systemctl is-active brhelper-bot.service)
WEB_STATUS=$(systemctl is-active brhelper-web.service)

if [ "$BOT_STATUS" = "active" ]; then
    BOT_PID=$(systemctl show brhelper-bot.service -p MainPID --value)
    echo "✓ Бот запущен (PID: $BOT_PID)"
else
    echo "✗ Бот НЕ запущен! Статус: $BOT_STATUS"
    echo "Последние строки лога:"
    tail -10 bot.log
fi

if [ "$WEB_STATUS" = "active" ]; then
    WEB_PID=$(systemctl show brhelper-web.service -p MainPID --value)
    echo "✓ Веб-сервер запущен (PID: $WEB_PID)"
else
    echo "✗ Веб-сервер НЕ запущен! Статус: $WEB_STATUS"
    echo "Последние строки лога:"
    tail -10 web.log
fi

echo ""
echo "=== Готово ==="
echo "Для просмотра логов:"
echo "  tail -f bot.log"
echo "  tail -f web.log"
echo "  journalctl -u brhelper-bot.service -f"
echo "  journalctl -u brhelper-web.service -f"

