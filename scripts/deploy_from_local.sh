#!/bin/bash

# Скрипт для деплоя с локального компьютера на сервер
# Использование: ./scripts/deploy_from_local.sh [server_user@server_host]
# Пример: ./scripts/deploy_from_local.sh user1@192.168.1.100

set -e

SERVER=${1:-"user1@ваш_сервер"}
PROJECT_DIR="/home/user1/sites/brhelper"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[DEPLOY]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

log "=========================================="
log "ДЕПЛОЙ С ЛОКАЛЬНОГО КОМПЬЮТЕРА НА СЕРВЕР"
log "=========================================="

# Проверяем, что мы на ветке develop
CURRENT_BRANCH=$(git branch --show-current 2>/dev/null || echo "")
if [ "$CURRENT_BRANCH" != "develop" ]; then
    warning "Вы не на ветке develop. Текущая ветка: $CURRENT_BRANCH"
    read -p "Продолжить? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Проверяем наличие незакоммиченных изменений
if [ -n "$(git status --porcelain)" ]; then
    warning "Есть незакоммиченные изменения!"
    git status --short
    read -p "Закоммитить изменения? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        read -p "Введите сообщение коммита: " COMMIT_MSG
        git add .
        git commit -m "$COMMIT_MSG"
    else
        error "Отменено. Закоммитьте изменения перед деплоем."
    fi
fi

# Отправляем develop на сервер
log "Отправка ветки develop на сервер..."
git push origin develop || error "Не удалось отправить develop"

# Переключаемся на main и мержим develop
log "Переключение на ветку main..."
git checkout main || error "Не удалось переключиться на main"

log "Слияние develop в main..."
git merge develop || error "Не удалось смержить develop в main"

# Отправляем main на сервер
log "Отправка ветки main на сервер..."
git push origin main || error "Не удалось отправить main"

# Возвращаемся на develop
git checkout develop
log "Переключение обратно на ветку develop"

# Выполняем деплой на сервере
log "Выполнение деплоя на сервере..."
ssh "$SERVER" "cd $PROJECT_DIR && ./scripts/deploy_prod.sh" || error "Ошибка при деплое на сервере"

log ""
log "=========================================="
log "✓ ДЕПЛОЙ ЗАВЕРШЕН УСПЕШНО!"
log "=========================================="
log ""
log "Проверьте логи на сервере:"
log "  ssh $SERVER 'tail -f $PROJECT_DIR/bot.log'"
log "=========================================="










