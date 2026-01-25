#!/bin/bash

# Скрипт настройки системы разработки с двумя окружениями
# Использование: ./scripts/setup_dev_prod.sh

set -e

PROJECT_DIR="/home/user1/sites/brhelper"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

log "Настройка системы разработки с двумя окружениями..."

cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

# 1. Инициализация Git (если еще не инициализирован)
if [ ! -d ".git" ]; then
    log "Инициализация Git репозитория..."
    git init
    
    # Создаем начальный коммит
    git add .
    git commit -m "Initial commit: Production version" || warning "Не удалось создать коммит"
    
    # Создаем ветку develop
    git checkout -b develop
    log "✓ Git репозиторий инициализирован"
else
    log "✓ Git репозиторий уже существует"
fi

# 2. Проверяем наличие веток
CURRENT_BRANCH=$(git branch --show-current 2>/dev/null || echo "")
if [ -z "$CURRENT_BRANCH" ]; then
    # Если нет веток, создаем main и develop
    git checkout -b main
    git checkout -b develop
    CURRENT_BRANCH="develop"
fi

# 3. Создаем файлы конфигурации для разных окружений
log "Создание конфигурационных файлов..."

# .env.local для локальной разработки
if [ ! -f ".env.local" ]; then
    log "Создание .env.local..."
    cat > .env.local << EOF
# Локальная разработка
ENVIRONMENT=local
BOT_TOKEN=ваш_тестовый_токен_бота
DATABASE_PATH=database_test.db
WEBAPP_URL=http://localhost:8003
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
EOF
    warning "⚠️  Отредактируйте .env.local и укажите тестовый токен бота!"
else
    log "✓ .env.local уже существует"
fi

# .env.prod для продакшна (если нужно)
if [ ! -f ".env.prod" ]; then
    log "Создание .env.prod..."
    cat > .env.prod << EOF
# Production окружение
ENVIRONMENT=production
BOT_TOKEN=ваш_продакшн_токен_бота
DATABASE_PATH=database.db
WEBAPP_URL=https://ваш_домен.ru
ADMIN_USERNAME=kvp
ADMIN_PASSWORD=kvp123
EOF
    warning "⚠️  Отредактируйте .env.prod и укажите продакшн токен бота!"
else
    log "✓ .env.prod уже существует"
fi

# 4. Создаем README для разработки
if [ ! -f "DEVELOPMENT.md" ]; then
    log "Создание DEVELOPMENT.md..."
    cat > DEVELOPMENT.md << 'EOF'
# Руководство по разработке

## Структура окружений

### Production (продакшн)
- **Ветка**: `main`
- **База данных**: `database.db`
- **Конфигурация**: `.env` или `.env.prod`
- **Назначение**: Стабильная версия, которая работает на сервере

### Development (разработка)
- **Ветка**: `develop`
- **База данных**: `database_test.db`
- **Конфигурация**: `.env.local`
- **Назначение**: Тестовая версия для разработки и экспериментов

## Рабочий процесс

### Локальная разработка

1. **Переключитесь на ветку develop:**
   ```bash
   git checkout develop
   ```

2. **Установите переменную окружения для локальной разработки:**
   ```bash
   export ENVIRONMENT=local
   ```

3. **Запустите бота локально:**
   ```bash
   ./scripts/start_local.sh
   ```

4. **Внесите изменения и протестируйте**

5. **Закоммитьте изменения:**
   ```bash
   git add .
   git commit -m "Описание изменений"
   git push origin develop
   ```

### Деплой на продакшн

1. **Убедитесь, что все изменения протестированы в develop**

2. **Смержите develop в main:**
   ```bash
   git checkout main
   git merge develop
   git push origin main
   ```

3. **На сервере выполните деплой:**
   ```bash
   ./scripts/deploy_prod.sh
   ```

## Полезные команды

- `./scripts/start_local.sh` - Запуск локальной версии
- `./scripts/stop_local.sh` - Остановка локальной версии
- `./scripts/deploy_prod.sh` - Деплой на продакшн
- `./scripts/backup_db.sh` - Бэкап базы данных
EOF
    log "✓ DEVELOPMENT.md создан"
fi

log ""
log "✓ Настройка завершена!"
log ""
log "Следующие шаги:"
log "1. Отредактируйте .env.local и укажите тестовый токен бота"
log "2. Прочитайте DEVELOPMENT.md для понимания рабочего процесса"
log "3. Используйте ./scripts/start_local.sh для локальной разработки"
log ""










