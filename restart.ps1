# Скрипт для перезапуска бота и веб-сервера BRHelper
# Использование: .\restart.ps1

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Перезапуск BRHelper Bot и Web Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Получаем текущую директорию
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

Write-Host "[1/4] Остановка существующих процессов..." -ForegroundColor Yellow

# Останавливаем процессы бота и веб-сервера
$processesStopped = $false

# Ищем процессы Python, которые запускают main.py или run_web.py
Get-Process python, pythonw -ErrorAction SilentlyContinue | ForEach-Object {
    try {
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $($_.Id)" -ErrorAction SilentlyContinue
        if ($proc) {
            $cmdLine = $proc.CommandLine
            if ($cmdLine -like "*main.py*" -or $cmdLine -like "*run_web.py*" -or $cmdLine -like "*uvicorn*web_app*") {
                $shortCmd = if ($cmdLine.Length -gt 80) { $cmdLine.Substring(0, 80) } else { $cmdLine }
                Write-Host "  Останавливаем процесс PID $($_.Id): $shortCmd..." -ForegroundColor Gray
                Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
                $processesStopped = $true
            }
        }
    } catch {
        # Игнорируем ошибки при получении информации о процессе
    }
}

if ($processesStopped) {
    Write-Host "  Процессы остановлены. Ожидание 3 секунды..." -ForegroundColor Green
    Start-Sleep -Seconds 3
} else {
    Write-Host "  Активные процессы не найдены." -ForegroundColor Gray
}

Write-Host ""
Write-Host "[2/4] Проверка наличия файлов..." -ForegroundColor Yellow

# Проверяем наличие необходимых файлов
if (-not (Test-Path "main.py")) {
    Write-Host "  ОШИБКА: Файл main.py не найден!" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path "run_web.py")) {
    Write-Host "  ОШИБКА: Файл run_web.py не найден!" -ForegroundColor Red
    exit 1
}

Write-Host "  Файлы найдены." -ForegroundColor Green

Write-Host ""
Write-Host "[3/4] Запуск бота..." -ForegroundColor Yellow

# Запускаем бота
try {
    $botProcess = Start-Process python -ArgumentList "main.py" -WorkingDirectory $scriptPath -WindowStyle Minimized -PassThru -ErrorAction Stop
    Write-Host "  Бот запущен (PID: $($botProcess.Id))" -ForegroundColor Green
} catch {
    Write-Host "  ОШИБКА при запуске бота: $_" -ForegroundColor Red
    exit 1
}

Start-Sleep -Seconds 2

Write-Host ""
Write-Host "[4/4] Запуск веб-сервера..." -ForegroundColor Yellow

# Запускаем веб-сервер
try {
    $webProcess = Start-Process python -ArgumentList "run_web.py" -WorkingDirectory $scriptPath -WindowStyle Minimized -PassThru -ErrorAction Stop
    Write-Host "  Веб-сервер запущен (PID: $($webProcess.Id))" -ForegroundColor Green
} catch {
    Write-Host "  ОШИБКА при запуске веб-сервера: $_" -ForegroundColor Red
    exit 1
}

Start-Sleep -Seconds 3

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Проверка запущенных процессов..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Проверяем запущенные процессы
$botRunning = $false
$webRunning = $false

Get-Process python, pythonw -ErrorAction SilentlyContinue | ForEach-Object {
    try {
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $($_.Id)" -ErrorAction SilentlyContinue
        if ($proc) {
            $cmdLine = $proc.CommandLine
            if ($cmdLine -like "*main.py*") {
                Write-Host "  [OK] Бот запущен (PID: $($_.Id))" -ForegroundColor Green
                $botRunning = $true
            } elseif ($cmdLine -like "*run_web.py*" -or $cmdLine -like "*uvicorn*web_app*") {
                Write-Host "  [OK] Веб-сервер запущен (PID: $($_.Id))" -ForegroundColor Green
                $webRunning = $true
            }
        }
    } catch {
        # Игнорируем ошибки
    }
}

Write-Host ""

if ($botRunning -and $webRunning) {
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "  Все сервисы успешно запущены!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
} elseif ($botRunning) {
    Write-Host "  [WARNING] Бот запущен, но веб-сервер не обнаружен" -ForegroundColor Yellow
} elseif ($webRunning) {
    Write-Host "  [WARNING] Веб-сервер запущен, но бот не обнаружен" -ForegroundColor Yellow
} else {
    Write-Host "  [WARNING] Процессы не обнаружены. Проверьте логи." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Логи:" -ForegroundColor Cyan
Write-Host "  - Бот: bot.log" -ForegroundColor Gray
Write-Host "  - Веб: web.log" -ForegroundColor Gray
Write-Host ""
