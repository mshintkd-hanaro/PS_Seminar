@echo off
cd /d "%~dp0"
echo Cleaning up old files...
if exist "operator_bracket.html" del /f "operator_bracket.html" && echo   Deleted: operator_bracket.html
if exist "server_bracket.py" del /f "server_bracket.py" && echo   Deleted: server_bracket.py
if exist "report_judge.html" del /f "report_judge.html" && echo   Deleted: report_judge.html
if exist "setup_judge.html" del /f "setup_judge.html" && echo   Deleted: setup_judge.html
if exist "judge_training.html" del /f "judge_training.html" && echo   Deleted: judge_training.html
if exist "MANUAL.html" del /f "MANUAL.html" && echo   Deleted: MANUAL.html
if exist "HanaroInstal.pdf" del /f "HanaroInstal.pdf" && echo   Deleted: HanaroInstal.pdf
if exist "qrcode.js" del /f "qrcode.js" && echo   Deleted: qrcode.js
echo Done. Old files removed.
pause
