@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo ====================================================
echo   HANARO POOMSAE SEMINAR -- Build MSIX
echo   Output:   build\HANARO_POOMSAE_SEMINAR.msix
echo ====================================================
echo.

if not exist "dist\HANARO_POOMSAE_SEMINAR\HANARO_POOMSAE_SEMINAR.exe" (
    echo [!] EXE not found. Running BUILD_EXE.bat first...
    echo.
    call BUILD_EXE.bat
    if %errorlevel% neq 0 ( echo [ERROR] EXE build failed & pause & exit /b 1 )
)

echo [1/3] Assembling MSIX layout...
set MSIX_DIR=build\msix_layout

if exist "%MSIX_DIR%" rmdir /s /q "%MSIX_DIR%"
mkdir "%MSIX_DIR%"

xcopy /E /I /Y "dist\HANARO_POOMSAE_SEMINAR" "%MSIX_DIR%\HANARO_POOMSAE_SEMINAR\" >nul
copy /Y Package.appxmanifest "%MSIX_DIR%\AppxManifest.xml" >nul
xcopy /E /I /Y assets "%MSIX_DIR%\assets\" >nul
echo   Layout ready: %MSIX_DIR%
echo.

echo [2/3] Locating MakeAppx...
set MAKEAPPX=
for %%V in (10.0.26100.0 10.0.22621.0 10.0.19041.0 10.0.17763.0) do (
    if exist "C:\Program Files (x86)\Windows Kits\10\bin\%%V\x64\makeappx.exe" (
        set "MAKEAPPX=C:\Program Files (x86)\Windows Kits\10\bin\%%V\x64\makeappx.exe"
    )
)
if "%MAKEAPPX%"=="" (
    echo [ERROR] MakeAppx not found.
    echo Install Windows SDK: https://developer.microsoft.com/windows/downloads/windows-sdk/
    pause & exit /b 1
)
echo   Found: %MAKEAPPX%
echo.

echo [3/3] Creating MSIX package...
if exist "build\HANARO_POOMSAE_SEMINAR.msix" del /f "build\HANARO_POOMSAE_SEMINAR.msix"

"%MAKEAPPX%" pack /d "%MSIX_DIR%" /p "build\HANARO_POOMSAE_SEMINAR.msix" /nv /o
if %errorlevel% neq 0 ( echo [ERROR] MakeAppx failed & pause & exit /b 1 )

echo.
echo ====================================================
echo   MSIX BUILD COMPLETE
echo   File: build\HANARO_POOMSAE_SEMINAR.msix
echo.
echo   Next: Upload to Partner Center
echo   NOTE: Microsoft signs automatically. Do NOT sign manually.
echo ====================================================
echo.
pause
