@echo off
chcp 65001 >nul

:: Always run from the directory where build.bat lives
cd /d "%~dp0"

echo.
echo ====================================================
echo   HANARO JUDGE DOJANG -- MSIX Build
echo   Store ID: 9PJGQV55377D
echo   Build dir: %~dp0
echo ====================================================
echo.

:: Check Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Install from https://python.org
    pause
    exit /b 1
)

:: Install dependencies
echo [SETUP] Installing dependencies...
python -m pip install pyinstaller pillow waitress --quiet
python -m pip install winrt-Windows.Services.Store winrt-Windows.Foundation --quiet 2>nul
echo.

:: Step 1: Generate icons
echo [1/5] Generating icons...
if not exist "generate_icons.py" (
    echo [ERROR] generate_icons.py not found in %cd%
    echo.
    echo Please make sure these files are all in the same folder:
    echo   build.bat, generate_icons.py, launcher.py,
    echo   hanaro.spec, Package.appxmanifest, store_license.py
    pause
    exit /b 1
)
python generate_icons.py
if %errorlevel% neq 0 (
    echo [ERROR] Icon generation failed
    pause
    exit /b 1
)
echo.

:: Step 2: Copy app files
echo [2/5] Copying app files...
for %%F in (server.py store_license.py setup.html display_scoring.html operator_scoring.html judge.html mobile_input.html report.html lang.js) do (
    if exist "..\%%F" (
        copy /Y "..\%%F" . >nul
    ) else (
        if exist "%%F" echo   [OK] %%F already here
    )
)
echo.

:: Step 3: PyInstaller
echo [3/5] Building executable with PyInstaller...
python -m PyInstaller hanaro.spec --clean --noconfirm
if %errorlevel% neq 0 (
    echo [ERROR] PyInstaller build failed
    pause
    exit /b 1
)
echo.

:: Step 4: Assemble MSIX layout
echo [4/5] Assembling MSIX layout...
set MSIX_DIR=build\msix_layout

if exist "%MSIX_DIR%" rmdir /s /q "%MSIX_DIR%"
mkdir "%MSIX_DIR%"

xcopy /E /I /Y "dist\HANARO_JUDGE_DOJANG" "%MSIX_DIR%\HANARO_JUDGE_DOJANG\" >nul
copy /Y Package.appxmanifest "%MSIX_DIR%\" >nul
xcopy /E /I /Y assets "%MSIX_DIR%\assets\" >nul
echo.

:: Step 5: Create MSIX with MakeAppx if available
echo [5/5] Creating MSIX package...

set MAKEAPPX=
if exist "C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\makeappx.exe" (
    set MAKEAPPX=C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\makeappx.exe
)
if exist "C:\Program Files (x86)\Windows Kits\10\bin\10.0.19041.0\x64\makeappx.exe" (
    set MAKEAPPX=C:\Program Files (x86)\Windows Kits\10\bin\10.0.19041.0\x64\makeappx.exe
)
if exist "C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\makeappx.exe" (
    set MAKEAPPX=C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\makeappx.exe
)

if not "%MAKEAPPX%"=="" (
    "%MAKEAPPX%" pack /d "%MSIX_DIR%" /p "build\HANARO_JUDGE_DOJANG.msix" /nv /o
    echo.
    echo   MSIX created: build\HANARO_JUDGE_DOJANG.msix
) else (
    echo   [INFO] MakeAppx not found.
    echo   Install Windows SDK or use MSIX Packaging Tool.
    echo   Layout is ready at: %MSIX_DIR%
)

echo.
echo ====================================================
echo   Build complete!
echo.
echo   Next steps:
echo   1. Go to Partner Center
echo   2. Upload: build\HANARO_JUDGE_DOJANG.msix
echo      (or the msix_layout folder via Packaging Tool)
echo   3. Microsoft signs automatically - no cert needed
echo ====================================================
echo.
pause
