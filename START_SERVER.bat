@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ====================================================
echo  HANARO JUDGE v2
echo ====================================================
echo.

set DEV_MODE=1

:: Get local IP
set SERVER_IP=127.0.0.1
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4" ^| findstr /v "169.254"') do (
    set SERVER_IP=%%a
    goto :ip_done
)
:ip_done
set SERVER_IP=%SERVER_IP: =%

echo  IP: %SERVER_IP%
echo.

:: Find Python
set PYTHON=
where python >nul 2>&1 && set PYTHON=python
if "%PYTHON%"=="" where py >nul 2>&1 && set PYTHON=py
if "%PYTHON%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set PYTHON=%LOCALAPPDATA%\Programs\Python\Python313\python.exe
if "%PYTHON%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PYTHON=%LOCALAPPDATA%\Programs\Python\Python312\python.exe
if "%PYTHON%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set PYTHON=%LOCALAPPDATA%\Programs\Python\Python311\python.exe
if "%PYTHON%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" set PYTHON=%LOCALAPPDATA%\Programs\Python\Python310\python.exe

if "%PYTHON%"=="" (
    echo [ERROR] Python not found. Install from https://python.org
    pause
    exit /b 1
)

echo  Python: %PYTHON%
echo.

:: Install waitress if needed
"%PYTHON%" -c "import waitress" >nul 2>&1
if errorlevel 1 (
    echo  Installing waitress...
    "%PYTHON%" -m pip install waitress
)

echo  Setup    : http://%SERVER_IP%/setup.html
echo  Operator : http://%SERVER_IP%/operator_scoring.html
echo  Judge    : http://%SERVER_IP%/judge.html
echo  Display  : http://%SERVER_IP%/display_scoring.html
echo.

:: Open browser after short delay (server needs ~2s to start)
:: Uses PowerShell to open browser in background without second window
echo  Starting server...
echo  Press Ctrl+C to stop.
echo.

:: Start browser after 2.5 seconds using PowerShell (no extra window)
powershell -Command "Start-Sleep 2.5; Start-Process 'http://%SERVER_IP%/setup.html'" >nul 2>&1 &

:: Run server in THIS window (single window, Ctrl+C to stop)
"%PYTHON%" "%~dp0server.py"

echo.
echo  Server stopped.
pause
