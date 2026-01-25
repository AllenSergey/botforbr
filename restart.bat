@echo off
chcp 65001 >nul
echo ========================================
echo   Перезапуск BRHelper Bot и Web Server
echo ========================================
echo.

powershell.exe -ExecutionPolicy Bypass -File "%~dp0restart.ps1"

pause
