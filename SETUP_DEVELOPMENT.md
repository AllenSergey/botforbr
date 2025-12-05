# Настройка среды разработки - Пошаговая инструкция

## ✅ Что уже готово

1. ✅ Обновлен `.gitignore` - исключает чувствительные данные
2. ✅ Создан `.env.example` - шаблон конфигурации
3. ✅ Обновлен `config.py` - поддержка разных окружений (local/production)
4. ✅ Созданы скрипты автоматизации:
   - `scripts/deploy.sh` - автоматический деплой
   - `scripts/sync_db.sh` - синхронизация БД с сервера
   - `scripts/restore_db.sh` - восстановление БД из бэкапа
   - `scripts/init_git.sh` - инициализация Git репозитория
5. ✅ Создана документация:
   - `DEVELOPMENT.md` - полное руководство по разработке
   - `QUICKSTART.md` - быстрый старт

## 🚀 Первоначальная настройка

### Шаг 1: На сервере - инициализация Git

```bash
cd /home/user1/sites/brhelper

# Если у вас еще нет Git репозитория, создайте его:
./scripts/init_git.sh

# Или если у вас уже есть remote репозиторий:
./scripts/init_git.sh git@github.com:yourusername/brhelper.git
```

### Шаг 2: На сервере - создайте .env файл

```bash
# Если .env еще не создан:
cp .env.example .env

# Отредактируйте .env и укажите реальные значения:
nano .env
# BOT_TOKEN=ваш_токен_бота
# WEBAPP_URL=http://ваш_сервер:8003
# ENVIRONMENT=production
```

### Шаг 3: На сервере - первый коммит

```bash
git add .
git commit -m "Initial commit: Production version"
git branch -M main  # Переименуйте ветку в main если нужно
git push -u origin main  # Если есть remote
```

### Шаг 4: На локальном компьютере - клонирование

```bash
# Клонируйте репозиторий
git clone <your_git_url> brhelper-dev
cd brhelper-dev

# Создайте ветку разработки
git checkout -b develop
git push -u origin develop
```

### Шаг 5: На локальном компьютере - настройка окружения

```bash
# Установите зависимости
pip install -r requirements.txt

# Создайте локальный .env файл
cp .env.example .env.local

# Отредактируйте .env.local:
nano .env.local
# BOT_TOKEN=токен_тестового_бота (или тот же что на сервере)
# WEBAPP_URL=http://localhost:8003
# ENVIRONMENT=local
# ADMIN_USERNAME=kvp
# ADMIN_PASSWORD=kvp123
```

### Шаг 6: На локальном компьютере - синхронизация БД

```bash
# Отредактируйте scripts/sync_db.sh:
nano scripts/sync_db.sh
# Измените строку:
# SERVER="${1:-user1@your-server:/home/user1/sites/brhelper/database.db}"
# На ваш реальный сервер, например:
# SERVER="${1:-user1@192.168.1.100:/home/user1/sites/brhelper/database.db}"

# Выполните синхронизацию:
./scripts/sync_db.sh
```

### Шаг 7: На локальном компьютере - первый запуск

```bash
# Запустите бота (в одном терминале)
python3 main.py

# Запустите веб-сервер (в другом терминале)
python3 run_web.py
```

## 📋 Ежедневный workflow

### Локальная разработка

1. **Создайте ветку для новой функции:**
```bash
git checkout develop
git pull origin develop
git checkout -b feature/название-функции
```

2. **Вносите изменения в код**

3. **Тестируйте локально:**
```bash
python3 main.py  # В одном терминале
python3 run_web.py  # В другом терминале
```

4. **Коммитьте и отправляйте:**
```bash
git add .
git commit -m "Описание изменений"
git push origin feature/название-функции
```

### Деплой на сервер

**Вариант 1: Автоматический (рекомендуется)**
```bash
# На сервере:
cd /home/user1/sites/brhelper
./scripts/deploy.sh develop
```

**Вариант 2: Вручную**
```bash
# На сервере:
cd /home/user1/sites/brhelper
git pull origin develop
pkill -f "python3.*main.py"
pkill -f "python3.*run_web.py"
nohup python3 -u main.py >> bot.log 2>&1 &
nohup python3 -u run_web.py >> web.log 2>&1 &
```

## 🔄 Синхронизация БД

**Получить актуальную БД с сервера:**
```bash
# На локальном компьютере:
./scripts/sync_db.sh
```

**Восстановить БД на сервере:**
```bash
# На сервере:
./scripts/restore_db.sh database_backup_20241129_210000.db
```

## 📁 Структура файлов

```
brhelper/
├── .gitignore              # Исключения для Git
├── .env.example            # Шаблон конфигурации
├── .env.local              # Локальная конфигурация (не коммитится)
├── config.py               # Конфигурация с поддержкой окружений
├── scripts/
│   ├── deploy.sh          # Автоматический деплой
│   ├── sync_db.sh         # Синхронизация БД
│   ├── restore_db.sh      # Восстановление БД
│   └── init_git.sh        # Инициализация Git
├── DEVELOPMENT.md         # Полное руководство
├── QUICKSTART.md          # Быстрый старт
└── SETUP_DEVELOPMENT.md   # Эта инструкция
```

## ⚠️ Важные замечания

1. **Никогда не коммитьте:**
   - `.env` файлы
   - `database.db` файлы
   - `*.log` файлы
   - Личные настройки

2. **Всегда тестируйте локально** перед деплоем на сервер

3. **Делайте бэкапы БД** перед крупными изменениями

4. **Используйте ветки** для изоляции изменений

5. **Синхронизируйте БД регулярно** для актуальных данных

## 🆘 Troubleshooting

### Бот не запускается локально
- Проверьте `.env.local` с правильным `BOT_TOKEN`
- Убедитесь что `database_test.db` существует
- Проверьте логи: `tail -f bot.log`

### Ошибки при деплое
- Проверьте логи: `tail -f bot.log` и `tail -f web.log`
- Убедитесь что зависимости установлены: `pip install -r requirements.txt`
- Проверьте права доступа к файлам

### Git конфликты
- Используйте `git status` для проверки
- Разрешайте конфликты вручную
- Или отмените merge: `git merge --abort`

## 📚 Дополнительная документация

- `DEVELOPMENT.md` - полное руководство по разработке
- `QUICKSTART.md` - быстрый старт для ежедневной работы




