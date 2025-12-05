# Быстрый старт для разработки

## Настройка на сервере (первый раз)

1. **Инициализируйте Git репозиторий:**
```bash
cd /home/user1/sites/brhelper
./scripts/init_git.sh [your_git_remote_url]
```

2. **Создайте .env файл (если еще не создан):**
```bash
cp .env.example .env
# Отредактируйте .env и укажите production значения
```

3. **Сделайте первый коммит:**
```bash
git add .
git commit -m "Initial commit: Production version"
git push -u origin main
```

## Настройка на локальном компьютере

1. **Клонируйте репозиторий:**
```bash
git clone <your_git_remote_url> brhelper-dev
cd brhelper-dev
```

2. **Создайте ветку разработки:**
```bash
git checkout -b develop
```

3. **Настройте локальное окружение:**
```bash
# Установите зависимости
pip install -r requirements.txt

# Создайте локальный .env файл
cp .env.example .env.local

# Отредактируйте .env.local:
# - BOT_TOKEN: токен вашего тестового бота
# - WEBAPP_URL: http://localhost:8003
# - ENVIRONMENT=local
```

4. **Скопируйте БД с сервера:**
```bash
# Отредактируйте scripts/sync_db.sh и укажите ваш сервер
# Затем выполните:
./scripts/sync_db.sh
```

5. **Запустите локально:**
```bash
# В одном терминале - бот
python3 main.py

# В другом терминале - веб-сервер
python3 run_web.py
```

## Ежедневная работа

### Локальная разработка

1. **Создайте ветку для новой функции:**
```bash
git checkout develop
git pull origin develop
git checkout -b feature/название-функции
```

2. **Вносите изменения и тестируйте локально**

3. **Коммитьте и отправляйте:**
```bash
git add .
git commit -m "Описание изменений"
git push origin feature/название-функции
```

### Деплой на сервер

**На сервере:**
```bash
cd /home/user1/sites/brhelper
./scripts/deploy.sh develop
```

Или вручную:
```bash
cd /home/user1/sites/brhelper
git pull origin develop
pkill -f "python3.*main.py"
pkill -f "python3.*run_web.py"
nohup python3 -u main.py >> bot.log 2>&1 &
nohup python3 -u run_web.py >> web.log 2>&1 &
```

## Синхронизация БД

**Для получения актуальной БД с сервера:**
```bash
# На локальном компьютере
./scripts/sync_db.sh
```

**Для восстановления БД на сервере:**
```bash
# На сервере
./scripts/restore_db.sh database_backup_YYYYMMDD_HHMMSS.db
```

## Полезные команды

```bash
# Просмотр логов бота
tail -f bot.log

# Просмотр логов веб-сервера
tail -f web.log

# Проверка статуса процессов
ps aux | grep -E "python3.*(main.py|run_web.py)"

# Остановка всех сервисов
pkill -f "python3.*main.py"
pkill -f "python3.*run_web.py"
```




