# Настройка локальной разработки

Этот файл содержит инструкции для настройки тестовой версии бота на вашем локальном компьютере.

## 📋 Требования

- Python 3.8+
- Git
- Доступ к серверу по SSH (для деплоя)

## 🚀 Первоначальная настройка

### 1. Клонирование репозитория

```bash
# Клонируйте репозиторий
git clone <url_репозитория> brhelper
cd brhelper

# Переключитесь на ветку develop (для разработки)
git checkout develop
```

### 2. Создание виртуального окружения (рекомендуется)

```bash
# Создайте виртуальное окружение
python3 -m venv venv

# Активируйте его
# На Linux/Mac:
source venv/bin/activate
# На Windows:
# venv\Scripts\activate

# Установите зависимости
pip install -r requirements.txt
```

### 3. Настройка конфигурации

```bash
# Создайте файл .env.local на основе .env.example
cp .env.example .env.local

# Отредактируйте .env.local:
nano .env.local  # или используйте любой редактор
```

**Важно:** В `.env.local` укажите:

```env
# Локальная разработка
ENVIRONMENT=local
BOT_TOKEN=ваш_тестовый_токен_бота
DATABASE_PATH=database_test.db
WEBAPP_URL=http://localhost:8003
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
```

**Как получить тестовый токен бота:**
1. Откройте Telegram и найдите @BotFather
2. Отправьте команду `/newbot`
3. Следуйте инструкциям для создания тестового бота
4. Скопируйте токен в `.env.local`

### 4. Создание тестовой базы данных

При первом запуске база данных создастся автоматически. Или вы можете скопировать структуру с сервера:

```bash
# На сервере создайте дамп структуры БД (без данных)
ssh user1@ваш_сервер "cd /home/user1/sites/brhelper && sqlite3 database.db .schema > schema.sql"

# Скопируйте на локальный компьютер
scp user1@ваш_сервер:/home/user1/sites/brhelper/schema.sql .

# Создайте тестовую БД
sqlite3 database_test.db < schema.sql
```

## 🧪 Запуск тестовой версии

### Простой запуск

```bash
# Установите переменную окружения
export ENVIRONMENT=local

# Запустите бота
python3 main.py
```

### Запуск в фоне

```bash
# Установите переменную окружения
export ENVIRONMENT=local

# Запустите бота в фоне
nohup python3 main.py >> bot_local.log 2>&1 &

# Запустите веб-сервер в фоне
nohup python3 run_web.py >> web_local.log 2>&1 &
```

### Остановка

```bash
# Найдите процесс
ps aux | grep "python.*main.py"

# Остановите
pkill -f "python.*main.py"
pkill -f "python.*run_web.py"
```

## 🔄 Рабочий процесс

### Ежедневная работа:

```bash
# 1. Получите последние изменения с сервера
git pull origin develop

# 2. Внесите изменения в код

# 3. Протестируйте локально
export ENVIRONMENT=local
python3 main.py

# 4. Если все работает, закоммитьте
git add .
git commit -m "Описание изменений"
git push origin develop

# 5. Когда готово к деплою, используйте скрипт деплоя
./scripts/deploy_from_local.sh user1@ваш_сервер
```

## 📤 Деплой на сервер

### Вариант 1: Автоматический деплой (рекомендуется)

```bash
# Отредактируйте скрипт deploy_from_local.sh и укажите ваш сервер
nano scripts/deploy_from_local.sh

# Выполните деплой
./scripts/deploy_from_local.sh
```

### Вариант 2: Ручной деплой

```bash
# 1. Отправьте изменения в develop
git push origin develop

# 2. Переключитесь на main и смержите develop
git checkout main
git merge develop
git push origin main

# 3. Подключитесь к серверу
ssh user1@ваш_сервер

# 4. На сервере выполните деплой
cd /home/user1/sites/brhelper
./scripts/deploy_prod.sh
```

## 🛠️ Полезные команды

### Git

```bash
# Проверить статус
git status

# Посмотреть изменения
git diff

# Отменить локальные изменения
git checkout -- .

# Посмотреть историю
git log --oneline -10

# Создать новую ветку для фичи
git checkout -b feature/название_фичи
```

### Тестирование

```bash
# Запустить бота с выводом в консоль
export ENVIRONMENT=local
python3 main.py

# Запустить только веб-сервер
export ENVIRONMENT=local
python3 run_web.py

# Проверить логи
tail -f bot_local.log
tail -f web_local.log
```

## ⚠️ Важные замечания

1. **Никогда не коммитьте `.env.local`** - он уже в `.gitignore`
2. **Всегда тестируйте локально** перед деплоем на сервер
3. **Используйте тестового бота** для локальной разработки
4. **Работайте в ветке develop**, в main только стабильный код
5. **Делайте осмысленные коммиты** с описанием изменений

## 🐛 Решение проблем

### Бот не запускается

```bash
# Проверьте токен в .env.local
cat .env.local | grep BOT_TOKEN

# Проверьте логи
tail -20 bot_local.log

# Проверьте, что переменная окружения установлена
echo $ENVIRONMENT
```

### Ошибки с базой данных

```bash
# Удалите тестовую БД и создайте заново
rm database_test.db
export ENVIRONMENT=local
python3 main.py  # БД создастся автоматически
```

### Конфликты в Git

```bash
# Если есть конфликты при git pull
git stash  # Сохранить локальные изменения
git pull origin develop
git stash pop  # Вернуть изменения
# Разрешите конфликты вручную
```

## 📞 Дополнительная помощь

См. также:
- `WORKFLOW.md` - общий рабочий процесс
- `README.md` - общая информация о проекте










