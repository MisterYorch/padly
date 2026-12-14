@echo off
:: Run once as Administrator: allows phones on your Wi-Fi to reach port 8765 (private networks only)
netsh advfirewall firewall delete rule name="Remote Trackpad" >nul 2>&1
netsh advfirewall firewall add rule name="Remote Trackpad" dir=in action=allow protocol=TCP localport=8765 profile=private
pause
