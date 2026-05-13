@echo off
chcp 65001 >nul
title fakephoto spanner Launcher
setlocal enabledelayedexpansion

echo ========================================
echo   fakephoto spanner - One-Click Start
echo ========================================
echo.

REM === Step 1: Check Python ===
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.8+
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set pyver=%%i
echo [OK] Python %pyver%

REM === Step 2: Check/Install base dependencies ===
echo.
echo [CHECK] Base dependencies...
python -c "import numpy, PIL, piexif, tifffile" >nul 2>&1
if errorlevel 1 (
    echo [INSTALL] Installing base dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install base dependencies
        pause
        exit /b 1
    )
    echo [OK] Base dependencies installed
) else (
    echo [OK] Base dependencies ready
)

REM === Step 3: Check/Install GUI dependencies ===
echo.
echo [CHECK] GUI dependencies...
python -c "import customtkinter" >nul 2>&1
if errorlevel 1 (
    echo [INSTALL] Installing GUI dependencies...
    pip install -r requirements_gui.txt
    if errorlevel 1 (
        echo [WARN] GUI dependencies failed - will use CLI mode
        set gui_ok=0
    ) else (
        echo [OK] GUI dependencies installed
        set gui_ok=1
    )
) else (
    echo [OK] GUI dependencies ready
    set gui_ok=1
)

REM === Step 4: Ensure output directory ===
if not exist output mkdir output

REM === Step 5: Launch ===
echo.
echo ========================================
echo   Launching...
echo ========================================
echo.

if "!gui_ok!"=="1" (
    echo [LAUNCH] Launching GUI...
    python gui.py
) else (
    echo [LAUNCH] GUI dependencies missing, starting CLI...
    echo.
    echo Available commands:
    echo   python -m src.cli.main list-cameras
    echo   python -m src.cli.main normal input.jpg -o output.dng
    echo   python -m src.cli.main pro input.jpg --camera sony_a7iv
    echo.
    python -m src.cli.main list-cameras
    echo.
    cmd
)

REM === Step 6: Cleanup after exit ===
echo.
echo [CLEANUP] Removing temporary files...

for /d /r . %%d in (__pycache__) do (
    if exist "%%d" (
        rmdir /s /q "%%d" 2>nul
    )
)

if exist demo_output (
    rmdir /s /q demo_output 2>nul
)

if exist .pytest_cache (
    rmdir /s /q .pytest_cache 2>nul
)

for /r . %%f in (*.pyc) do (
    if exist "%%f" (
        del /f /q "%%f" 2>nul
    )
)

echo [CLEANUP] Done.
echo.
echo ========================================
echo   All cleaned up. Press any key to exit.
echo ========================================
pause
exit /b 0