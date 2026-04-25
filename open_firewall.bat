@echo off
echo Adding firewall rule for Flask on port 5000...
netsh advfirewall firewall add rule name="Flask Dev Server" dir=in action=allow protocol=tcp localport=5000
echo Done! Press any key to close.
pause >nul

