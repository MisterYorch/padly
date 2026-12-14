@echo off
:: Remote Trackpad - console mode, opens the server to your Wi-Fi (asks for confirmation).
:: The desktop app is "Remote Trackpad.pyw" (or run crear-acceso-directo.bat once).
cd /d "%~dp0"
py -u server.py --lan %*
pause
