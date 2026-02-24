@echo off
chcp 65001 >nul 2>&1
title BIST Quant Trader

cd /d "%~dp0"

echo.
echo ========================================
echo   BIST Quant Trader Baslatiliyor...
echo ========================================
echo.

REM Check if Python is available
where python >nul 2>&1
if %errorlevel% neq 0 (
    where python3 >nul 2>&1
    if %errorlevel% neq 0 (
        echo [HATA] Python bulunamadi!
        echo Lutfen Python 3.8+ yukleyin: https://www.python.org/downloads/
        echo.
        pause
        exit /b 1
    )
    set PYTHON=python3
) else (
    set PYTHON=python
)

set VENV_DIR=.venv

REM Create virtual environment if it doesn't exist
if not exist "%VENV_DIR%\Scripts\activate.bat" (
    echo Sanal ortam olusturuluyor...
    %PYTHON% -m venv %VENV_DIR%
    if %errorlevel% neq 0 (
        echo [HATA] Sanal ortam olusturulamadi!
        pause
        exit /b 1
    )
    echo Sanal ortam olusturuldu.
    del /f .deps_installed >nul 2>&1
)

REM Activate virtual environment
call "%VENV_DIR%\Scripts\activate.bat"

REM Install dependencies if needed
if not exist ".deps_installed" (
    echo Gerekli paketler yukleniyor...
    pip install --upgrade pip --quiet
    pip install -r requirements.txt --quiet
    if %errorlevel% equ 0 (
        echo. > .deps_installed
        echo Paketler basariyla yuklendi.
    ) else (
        echo [HATA] Paketler yuklenemedi!
        pause
        exit /b 1
    )
    echo.
)

REM Run the application
python run.py

if %errorlevel% neq 0 (
    echo.
    echo [HATA] Program beklenmedik sekilde kapandi.
    pause
)
