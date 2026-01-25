# 🚀 Быстрый старт

## На сервере (первоначальная настройка)

```bash
cd /home/user1/sites/brhelper

# 1. Инициализируйте Git workflow
./scripts/init_workflow.sh

# 2. Если еще не добавлен remote, добавьте его:
git remote add origin <url_вашего_репозитория>
git push -u origin main
git push -u origin develop

# 3. Запустите бота (продакшн)
./START_BOT.sh
```

## На локальном компьютере

```bash
# 1. Клонируйте репозиторий
git clone <url_репозитория> brhelper
cd brhelper

# 2. Переключитесь на ветку develop
git checkout develop

# 3. Создайте .env.local
cp .env.example .env.local
# Отредактируйте .env.local и укажите тестовый токен бота

# 4. Запустите тестовую версию
export ENVIRONMENT=local
python3 main.py
```

## Ежедневная работа

### На локальном компьютере:

```bash
# 1. Получите обновления
git pull origin develop

# 2. Внесите изменения и протестируйте
export ENVIRONMENT=local
python3 main.py

# 3. Закоммитьте и отправьте
git add .
git commit -m "Описание изменений"
git push origin develop

# 4. Деплой на сервер
./scripts/deploy_from_local.sh user1@ваш_сервер
```

### На сервере (если деплой вручную):

```bash
cd /home/user1/sites/brhelper
./scripts/deploy_prod.sh
```

## 📚 Подробная документация

- `WORKFLOW.md` - Полное описание рабочего процесса
- `LOCAL_SETUP.md` - Детальная настройка локальной разработки










