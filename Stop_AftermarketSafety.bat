@echo off
title Aftermarket Safety AI - System Stopper
color 0C

echo ===================================================
echo      DANG DUNG HE THONG GIAM SAT TAI XE...
echo ===================================================
echo.

echo [1/2] Dang dong cac dich vu AI (Python/Uvicorn)...
taskkill /F /IM python.exe /T > NUL 2>&1
taskkill /F /IM uvicorn.exe /T > NUL 2>&1

echo.
echo [2/2] Dang dung cac Container Database (Docker)...
docker-compose down

echo.
echo ===================================================
echo DA DUNG TOAN BO HE THONG. HET CA LAM VIEC!
echo ===================================================
timeout /t 5
exit
