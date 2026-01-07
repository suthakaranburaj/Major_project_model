@echo off
echo Starting Academic Federated Learning System...
echo.

echo [1/2] Starting Global Server...
start cmd /k "cd /d C:\path\to\global_server && python app.py"
timeout /t 5

echo [2/2] Starting Hospital Client...
start cmd /k "cd /d C:\path\to\hospital_client && python app.py"
timeout /t 3

echo.
echo ========================================
echo SYSTEM READY!
echo ========================================
echo Global Server: http://localhost:8080
echo Admin Login: admin / admin123
echo.
echo Hospital Client: http://localhost:5000
echo Hospital Login: Use credentials from admin panel
echo ========================================
pause