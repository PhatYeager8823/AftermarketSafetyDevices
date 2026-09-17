@echo off
title Aftermarket Safety AI - Reset Alert Logs
color 0C

echo ===================================================
echo     DONG DEP VA KHOI TAO LAI ID CANH BAO (RESET ID)
echo ===================================================
echo.

:: Chạy script đặt lại ID bằng môi trường ảo python
.\drowsy_env\Scripts\python.exe src\reset_alerts.py

echo.
pause
