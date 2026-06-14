@echo off
chcp 65001 >nul
echo ================================================
echo  HanaRo Fest — Firewall Fix
echo  Run as Administrator
echo ================================================
echo.

netsh advfirewall firewall delete rule name="HanaRo HTTP" >nul 2>&1
netsh advfirewall firewall delete rule name="HanaRo WS"   >nul 2>&1

netsh advfirewall firewall add rule name="HanaRo HTTP" dir=in action=allow protocol=TCP localport=80
netsh advfirewall firewall add rule name="HanaRo WS"   dir=in action=allow protocol=TCP localport=8765

echo  Firewall rules updated!
echo.
echo  Server IP : 192.168.0.100
echo.
echo  Home      : http://192.168.0.100
echo  Vote App  : http://192.168.0.100/judge_vote.html
echo  Display   : http://192.168.0.100/display_bracket.html
echo  Report    : http://192.168.0.100/report.html
echo.
pause
