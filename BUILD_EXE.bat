@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo ====================================================
echo   HANARO POOMSAE SEMINAR -- Build EXE
echo   Output: dist\HANARO_POOMSAE_SEMINAR\
echo ====================================================
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Install from https://python.org
    pause & exit /b 1
)

echo [1/3] Installing dependencies...
python -m pip install pyinstaller pillow waitress --quiet
python -m pip install winrt-Windows.Services.Store winrt-Windows.Foundation --quiet 2>nul
echo.

echo [2/3] Generating icons...
if not exist "generate_icons.py" (
    echo [ERROR] generate_icons.py not found.
    pause & exit /b 1
)
python generate_icons.py
if %errorlevel% neq 0 ( echo [ERROR] Icon generation failed & pause & exit /b 1 )
echo.

echo [3/3] Building with PyInstaller...
python -m PyInstaller hanaro.spec --clean --noconfirm
if %errorlevel% neq 0 ( echo [ERROR] PyInstaller failed & pause & exit /b 1 )

echo.
echo ====================================================
echo   EXE BUILD COMPLETE
echo   Location: dist\HANARO_POOMSAE_SEMINAR\HANARO_POOMSAE_SEMINAR.exe
echo.
echo   Distribute: copy the entire dist\HANARO_POOMSAE_SEMINAR\ folder
echo ====================================================
echo.
pause
