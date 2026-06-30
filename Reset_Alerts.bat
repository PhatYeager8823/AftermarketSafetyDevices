@echo off
title Aftermarket Safety AI - Reset Alert Logs
color 0C

echo ===================================================
echo     DONG DEP VA KHOI TAO LAI ID CANH BAO (RESET ID)
echo ===================================================
echo.

:: Run the reset script using the project's virtualenv interpreter
.\drowsy_env\Scripts\python.exe src\reset_alerts.py

echo.
pause
